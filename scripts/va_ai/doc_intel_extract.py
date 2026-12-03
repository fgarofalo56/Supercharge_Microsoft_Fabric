"""Extract key-value fields from synthetic claim-form PDFs with Azure AI Document Intelligence.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Pipeline (each step is optional and driven by flags)::

    PDFs (--pdf-dir) -> extract (prebuilt-layout + keyValuePairs)
                     -> --score   field accuracy vs ground truth + markdown report
                     -> --upload  OneLake Files/output/va_claimsdi/

Authentication is Entra only (``DefaultAzureCredential``; no keys). The
Document Intelligence endpoint must use a custom subdomain for Entra auth, and
the signed-in principal needs "Cognitive Services User". Upload needs
Contributor on the Fabric workspace.

Examples::

    python scripts/va_ai/doc_intel_extract.py --pdf-dir temp/va-mission-showcase/pdfs \
        --endpoint https://<name>.cognitiveservices.azure.com \
        --score --ground-truth temp/va-mission-showcase/gt/bronze_va_claimsdi_ground_truth.parquet
    python scripts/va_ai/doc_intel_extract.py --pdf-dir ... --dry-run   # no network
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd
import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from data_generation.generators.va.claims_forms import (
    FIELDS,
    LABEL_TO_FIELD,
    normalize,
)

API_VERSION = "2024-11-30"
COGNITIVE_RESOURCE = "https://cognitiveservices.azure.com"
STORAGE_RESOURCE = "https://storage.azure.com"
ONELAKE_URL = "https://onelake.dfs.fabric.microsoft.com"
ONELAKE_FOLDER = "Files/output/va_claimsdi"
EXTRACTED_FILE = "bronze_va_claimsdi_extracted.parquet"
ALLOWED_HOST_SUFFIXES = (".cognitiveservices.azure.com", "onelake.dfs.fabric.microsoft.com")
MAX_CONCURRENCY = 4
MAX_RETRIES = 6
POLL_SECONDS = 1.5
POLL_TIMEOUT = 180
COLUMNS = ["doc_id", "field_name", "value", "confidence", "page"]

TokenProvider = Callable[[str], str]


def _default_token(resource: str) -> str:
    from scripts.va_ai._auth import get_token

    return get_token(resource)


def normalize_key(key: str) -> str:
    return " ".join(key.strip().rstrip(":").strip().casefold().split())


def normalise_result(doc_id: str, result: dict[str, Any]) -> list[dict[str, Any]]:
    """Map an analyze result's keyValuePairs to long-shape rows (best pair per field)."""
    pairs = (result.get("analyzeResult") or result).get("keyValuePairs") or []
    best: dict[str, dict[str, Any]] = {}
    for kv in pairs:
        key = (kv.get("key") or {}).get("content") or ""
        field = LABEL_TO_FIELD.get(normalize_key(key))
        value = (kv.get("value") or {}).get("content")
        if field is None or value is None:
            continue
        regions = (
            (kv.get("value") or {}).get("boundingRegions")
            or (kv.get("key") or {}).get("boundingRegions")
            or [{}]
        )
        row = {
            "doc_id": doc_id,
            "field_name": field,
            "value": " ".join(str(value).split()),
            "confidence": float(kv.get("confidence", 0.0)),
            "page": int(regions[0].get("pageNumber", FIELDS[field][1])),
        }
        if field not in best or row["confidence"] > best[field]["confidence"]:
            best[field] = row
    return [best[f] for f in FIELDS if f in best]


def _checked_url(url: str) -> str:
    """Only HTTPS calls to Document Intelligence or OneLake hosts are allowed (SSRF guard)."""
    from urllib.parse import urlparse

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host.endswith(ALLOWED_HOST_SUFFIXES):
        raise SystemExit(f"refusing non-Azure endpoint: {parsed.scheme}://{host}")
    return url


def _safe_path(raw: str) -> Path:
    """CLI paths must stay under the working directory (no traversal)."""
    base = Path.cwd().resolve()
    path = (base / raw).resolve()
    if path != base and base not in path.parents:
        raise SystemExit(f"path must stay under {base}: {raw}")
    return path


def _request(
    method: str, url: str, token: str, retries: int = MAX_RETRIES, **kwargs: Any
) -> requests.Response:
    """HTTP call with bearer auth, retrying 429 (honouring Retry-After)."""
    url = _checked_url(url)
    headers = {"Authorization": f"Bearer {token}", **kwargs.pop("headers", {})}
    resp = requests.request(method, url, headers=headers, timeout=60, **kwargs)
    for attempt in range(retries):
        if resp.status_code != 429:
            break
        wait = float(resp.headers.get("Retry-After", 2**attempt))
        time.sleep(min(wait, 30))
        resp = requests.request(method, url, headers=headers, timeout=60, **kwargs)
    return resp


def analyze_pdf(
    pdf: Path, endpoint: str, token_provider: TokenProvider = _default_token
) -> list[dict[str, Any]]:
    """Submit one PDF to prebuilt-layout (+keyValuePairs), poll, normalise."""
    base = endpoint.rstrip("/")
    url = (
        f"{base}/documentintelligence/documentModels/prebuilt-layout:analyze"
        f"?api-version={API_VERSION}&features=keyValuePairs"
    )
    resp = _request(
        "POST",
        url,
        token_provider(COGNITIVE_RESOURCE),
        data=pdf.read_bytes(),
        headers={"Content-Type": "application/pdf"},
    )
    if resp.status_code != 202:
        raise RuntimeError(f"{pdf.name}: analyze failed with HTTP {resp.status_code}")
    op_url = resp.headers["Operation-Location"]
    deadline = time.monotonic() + POLL_TIMEOUT
    while time.monotonic() < deadline:
        poll = _request("GET", op_url, token_provider(COGNITIVE_RESOURCE))
        poll.raise_for_status()
        body = poll.json()
        status = str(body.get("status", "")).lower()
        if status == "succeeded":
            return normalise_result(pdf.stem, body)
        if status in ("failed", "canceled"):
            raise RuntimeError(f"{pdf.name}: analysis {status}")
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"{pdf.name}: analysis did not finish in {POLL_TIMEOUT}s")


def extract_all(
    pdfs: list[Path],
    endpoint: str,
    concurrency: int = MAX_CONCURRENCY,
    token_provider: TokenProvider = _default_token,
) -> pd.DataFrame:
    workers = max(1, min(int(concurrency), MAX_CONCURRENCY))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(
            pool.map(lambda p: analyze_pdf(p, endpoint, token_provider), pdfs)
        )
    rows = [r for doc in results for r in doc]
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["confidence"] = df["confidence"].astype("float64")
    df["page"] = df["page"].astype("int64")
    return df


def score(extracted: pd.DataFrame, truth: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Normalised exact-match accuracy per field and overall (missing = wrong)."""
    got = {
        (r.doc_id, r.field_name): (normalize(r.value), float(r.confidence))
        for r in extracted.itertuples()
    }
    out = []
    total_correct = total = 0
    for field in FIELDS:
        correct = 0
        confs = []
        for rec in truth.to_dict("records"):
            hit = got.get((rec["doc_id"], field))
            if hit is not None:
                confs.append(hit[1])
                correct += int(hit[0] == normalize(rec[field]))
        n = len(truth)
        out.append(
            {
                "field_name": field,
                "forms": n,
                "correct": correct,
                "accuracy": correct / n if n else 0.0,
                "avg_confidence": sum(confs) / len(confs) if confs else 0.0,
            }
        )
        total_correct += correct
        total += n
    return pd.DataFrame(out), (total_correct / total if total else 0.0)


def report_markdown(per_field: pd.DataFrame, overall: float, forms: int) -> str:
    lines = [
        "# Extraction quality report",
        "",
        "Demo built with synthetic data. Not an official U.S. Department of Veterans "
        "Affairs system and not endorsed by VA. All data is synthetic.",
        "",
        f"Forms scored: {forms}. Overall field accuracy (normalised exact match): "
        f"**{overall:.1%}**.",
        "",
        "| Field | Forms | Correct | Accuracy | Avg confidence |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in per_field.itertuples():
        lines.append(
            f"| {r.field_name} | {r.forms} | {r.correct} | {r.accuracy:.1%} "
            f"| {r.avg_confidence:.3f} |"
        )
    return "\n".join(lines) + "\n"


def upload_onelake(
    workspace_id: str,
    lakehouse_id: str,
    name: str,
    data: bytes,
    token_provider: TokenProvider = _default_token,
) -> str:
    """Create ``name`` under Files/output/va_claimsdi/ via the ADLS Gen2 DFS API."""
    url = f"{ONELAKE_URL}/{workspace_id}/{lakehouse_id}/{ONELAKE_FOLDER}/{name}"
    token = token_provider(STORAGE_RESOURCE)
    _request("PUT", f"{url}?resource=file", token).raise_for_status()
    _request(
        "PATCH",
        f"{url}?action=append&position=0",
        token,
        data=data,
        headers={"Content-Type": "application/octet-stream"},
    ).raise_for_status()
    _request(
        "PATCH", f"{url}?action=flush&position={len(data)}", token
    ).raise_for_status()
    return f"{ONELAKE_FOLDER}/{name}"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=(__doc__ or "").split("\n", maxsplit=1)[0])
    p.add_argument("--pdf-dir", help="folder of PDFs to extract")
    p.add_argument("--endpoint", default=os.environ.get("DOCINTEL_ENDPOINT"))
    p.add_argument("--out-dir", default="temp/va-mission-showcase/extract")
    p.add_argument("--extracted", help="existing extracted parquet (skip extraction)")
    p.add_argument("--concurrency", type=int, default=MAX_CONCURRENCY)
    p.add_argument("--score", action="store_true")
    p.add_argument("--ground-truth", help="ground-truth parquet (for --score)")
    p.add_argument("--upload", action="store_true")
    p.add_argument("--workspace-id", default=os.environ.get("FABRIC_WORKSPACE_ID"))
    p.add_argument("--lakehouse-id", default=os.environ.get("FABRIC_LAKEHOUSE_ID"))
    p.add_argument("--dry-run", action="store_true", help="plan only; no network calls")
    return p


def main(argv: list[str] | None = None) -> int:
    p = build_parser()
    a = p.parse_args(argv)
    out_dir = _safe_path(a.out_dir)
    pdfs = sorted(_safe_path(a.pdf_dir).glob("*.pdf")) if a.pdf_dir else []
    if a.score and not a.ground_truth:
        p.error("--score requires --ground-truth")
    if not (pdfs or a.extracted):
        p.error("provide --pdf-dir (with PDFs) or --extracted")

    if a.dry_run:
        print(f"[dry-run] {len(pdfs)} PDFs; endpoint={a.endpoint or '<unset>'}")
        print(
            "[dry-run] POST <endpoint>/documentintelligence/documentModels/"
            f"prebuilt-layout:analyze?api-version={API_VERSION}&features=keyValuePairs"
        )
        if a.upload:
            print(f"[dry-run] upload -> {ONELAKE_FOLDER}/{EXTRACTED_FILE}")
        return 0

    if a.extracted:
        extracted_path = _safe_path(a.extracted)
        df = pd.read_parquet(extracted_path)
    else:
        if not a.endpoint:
            p.error("--endpoint or DOCINTEL_ENDPOINT is required")
        df = extract_all(pdfs, a.endpoint, a.concurrency)
        out_dir.mkdir(parents=True, exist_ok=True)
        extracted_path = out_dir / EXTRACTED_FILE
        df.to_parquet(extracted_path, index=False)
        print(f"Extracted {len(df)} fields from {len(pdfs)} PDFs -> {extracted_path}")

    if a.score:
        truth = pd.read_parquet(_safe_path(a.ground_truth))
        per_field, overall = score(df, truth)
        print(per_field.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
        print(f"Overall accuracy: {overall:.1%}")
        out_dir.mkdir(parents=True, exist_ok=True)
        report = out_dir / "extraction_quality_report.md"
        report.write_text(
            report_markdown(per_field, overall, len(truth)), encoding="utf-8"
        )
        print(f"Report: {report}")

    if a.upload:
        if not (a.workspace_id and a.lakehouse_id):
            p.error("--upload needs --workspace-id and --lakehouse-id")
        dest = upload_onelake(
            a.workspace_id, a.lakehouse_id, EXTRACTED_FILE, extracted_path.read_bytes()
        )
        print(f"Uploaded to {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
