# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Claims Document Intelligence Extraction
# MAGIC
# MAGIC Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.
# MAGIC
# MAGIC Reads the SYNTHETIC claim-form PDFs from OneLake, sends each one to Azure AI Document Intelligence
# MAGIC (`prebuilt-layout` with key-value pairs) and writes the extracted fields beside the ground truth.
# MAGIC The next notebook, `62_va_claimsdi`, ingests both into Bronze Delta tables; silver and gold score every field.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** PDF files (two pages each, stamped "SAMPLE - synthetic")
# MAGIC - **Location:** `Files/input/va_claimsdi/pdfs/` in the attached lakehouse
# MAGIC - **Synthetic:** every form, veteran name and file number is invented
# MAGIC
# MAGIC ## Target
# MAGIC - `Files/output/va_claimsdi/bronze_va_claimsdi_extracted.parquet` (long shape: doc_id, field_name, value, confidence, page)
# MAGIC
# MAGIC ## Configuration (no secrets in code)
# MAGIC - `Files/config/va_claimsdi.json` holds `endpoint`, `key_vault_uri` and `secret_name`. Nothing in it is secret.
# MAGIC - The Document Intelligence key is read at run time with `notebookutils.credentials.getSecret`, as the identity
# MAGIC   running the notebook. It is never printed or written.
# MAGIC - If the config or the secret is missing, the notebook reports why and leaves the existing extraction in place,
# MAGIC   so the rest of the pipeline still runs. Set the `require_live` parameter to `true` to fail instead.
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/use-cases/va/claims-document-intelligence.md`
# MAGIC - `scripts/va_ai/doc_intel_extract.py` (the same extraction, run from a workstation)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import pandas as pd
import requests


def _get_arg(name: str, default=None):
    """Read a notebook parameter from the Fabric runtime, an env var, or the default."""
    try:
        import notebookutils

        return notebookutils.notebook.getArgument(name, default)
    except Exception:
        return os.environ.get(name.upper(), default)


LAKEHOUSE_ROOT = "/lakehouse/default"
PDF_DIR = _get_arg("pdf_dir", "Files/input/va_claimsdi/pdfs")
OUTPUT_PATH = _get_arg("output_path", "Files/output/va_claimsdi/bronze_va_claimsdi_extracted.parquet")
CONFIG_PATH = "Files/config/va_claimsdi.json"  # fixed: never taken from a parameter
REQUIRE_LIVE = str(_get_arg("require_live", "false")).lower() == "true"

API_VERSION = "2024-11-30"
MAX_WORKERS = 4
MAX_RETRIES = 6
POLL_SECONDS = 1.5
POLL_TIMEOUT = 180
COLUMNS = ["doc_id", "field_name", "value", "confidence", "page"]

# Field name -> (label printed on the form, page). Mirrors data_generation/generators/va/claims_forms.py.
FIELDS = {
    "claim_id": ("Claim ID", 1),
    "veteran_name": ("Veteran Name", 1),
    "file_number": ("File Number", 1),
    "claim_type": ("Claim Type", 1),
    "date_received": ("Date Received", 1),
    "service_branch": ("Service Branch", 1),
    "service_era": ("Service Era", 1),
    "processing_center": ("Processing Center", 1),
    "conditions_claimed": ("Conditions Claimed", 2),
    "signature_date": ("Signature Date", 2),
}
LABEL_TO_FIELD = {label.lower(): name for name, (label, _) in FIELDS.items()}

print(f"PDF dir: {PDF_DIR}")
print(f"Output: {OUTPUT_PATH}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Resolve the endpoint and the key
# MAGIC
# MAGIC The endpoint must be an `*.cognitiveservices.azure.com` HTTPS host (guards against sending documents elsewhere).

# COMMAND ----------


class ExtractionSkippedError(Exception):
    """Raised when live extraction cannot run; the existing extraction stays in place."""


def lakehouse_path(relative: str) -> str:
    """Resolve a notebook parameter under the lakehouse root; refuse anything outside it."""
    root = os.path.realpath(LAKEHOUSE_ROOT)
    resolved = os.path.realpath(os.path.join(root, relative.lstrip("/\\")))
    if os.path.commonpath([root, resolved]) != root:
        raise ValueError(f"path escapes the lakehouse: {relative}")
    return resolved


def load_settings() -> tuple[str, str]:
    path = lakehouse_path(CONFIG_PATH)
    if not os.path.exists(path):
        raise ExtractionSkippedError(f"no config at {CONFIG_PATH}")
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    endpoint = str(cfg.get("endpoint", "")).rstrip("/")
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" or not (parsed.hostname or "").endswith(".cognitiveservices.azure.com"):
        raise ExtractionSkippedError("endpoint must be an https *.cognitiveservices.azure.com host")
    try:
        import notebookutils

        key = notebookutils.credentials.getSecret(cfg["key_vault_uri"], cfg.get("secret_name", "docintel-key"))
    except Exception as exc:  # the message never contains the secret
        raise ExtractionSkippedError(f"could not read the key from Key Vault ({type(exc).__name__})") from None
    if not key:
        raise ExtractionSkippedError("the Key Vault secret is empty")
    return endpoint, key


# COMMAND ----------

# MAGIC %md
# MAGIC ## Extract
# MAGIC
# MAGIC One analyze call per PDF, four at a time, retrying HTTP 429 with `Retry-After`. For each form field the
# MAGIC highest-confidence key-value pair wins.

# COMMAND ----------


def normalize_key(key: str) -> str:
    return " ".join(key.strip().rstrip(":").strip().casefold().split())


def normalise_result(doc_id: str, body: dict) -> list[dict]:
    pairs = (body.get("analyzeResult") or body).get("keyValuePairs") or []
    best: dict = {}
    for kv in pairs:
        field = LABEL_TO_FIELD.get(normalize_key((kv.get("key") or {}).get("content") or ""))
        value = (kv.get("value") or {}).get("content")
        if field is None or value is None:
            continue
        regions = (kv.get("value") or {}).get("boundingRegions") or (kv.get("key") or {}).get("boundingRegions") or [{}]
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


def _request(method: str, url: str, key: str, **kwargs) -> requests.Response:
    headers = {"Ocp-Apim-Subscription-Key": key, **kwargs.pop("headers", {})}
    resp = requests.request(method, url, headers=headers, timeout=60, **kwargs)
    for attempt in range(MAX_RETRIES):
        if resp.status_code != 429:
            break
        time.sleep(min(float(resp.headers.get("Retry-After", 2**attempt)), 30))
        resp = requests.request(method, url, headers=headers, timeout=60, **kwargs)
    return resp


def analyze(path: str, endpoint: str, key: str) -> list[dict]:
    doc_id = os.path.splitext(os.path.basename(path))[0]
    url = f"{endpoint}/documentintelligence/documentModels/prebuilt-layout:analyze?api-version={API_VERSION}&features=keyValuePairs"
    with open(path, "rb") as fh:
        resp = _request("POST", url, key, data=fh.read(), headers={"Content-Type": "application/pdf"})
    if resp.status_code != 202:
        raise RuntimeError(f"{doc_id}: analyze returned HTTP {resp.status_code}")
    op_url = resp.headers["Operation-Location"]
    if not (urlparse(op_url).hostname or "").endswith(".cognitiveservices.azure.com"):
        raise RuntimeError(f"{doc_id}: unexpected operation host")
    deadline = time.monotonic() + POLL_TIMEOUT
    while time.monotonic() < deadline:
        poll = _request("GET", op_url, key)
        poll.raise_for_status()
        body = poll.json()
        status = str(body.get("status", "")).lower()
        if status == "succeeded":
            return normalise_result(doc_id, body)
        if status in ("failed", "canceled"):
            raise RuntimeError(f"{doc_id}: analysis {status}")
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"{doc_id}: analysis did not finish in {POLL_TIMEOUT}s")


def run() -> str:
    endpoint, key = load_settings()
    folder = lakehouse_path(PDF_DIR)
    pdfs = sorted(os.path.join(folder, n) for n in os.listdir(folder) if n.lower().endswith(".pdf")) if os.path.isdir(folder) else []
    if not pdfs:
        raise ExtractionSkippedError(f"no PDFs in {PDF_DIR}")
    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        results = list(pool.map(lambda p: analyze(p, endpoint, key), pdfs))
    df = pd.DataFrame([r for doc in results for r in doc], columns=COLUMNS)
    df["confidence"] = df["confidence"].astype("float64")
    df["page"] = df["page"].astype("int64")
    out = lakehouse_path(OUTPUT_PATH)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    df.to_parquet(out, index=False)
    secs = time.monotonic() - started
    return f"live: {len(pdfs)} PDFs, {len(df)} fields extracted in {secs:.0f}s, avg confidence {df['confidence'].mean():.3f}"


try:
    RESULT = run()
except ExtractionSkippedError as exc:
    if REQUIRE_LIVE:
        raise
    RESULT = f"skipped: {exc}; keeping the existing extraction at {OUTPUT_PATH}"
print(RESULT)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exit value
# MAGIC
# MAGIC The pipeline run shows whether this run extracted live or kept the previous extraction.

# COMMAND ----------

try:
    import notebookutils

    notebookutils.notebook.exit(RESULT)
except ImportError:
    pass
