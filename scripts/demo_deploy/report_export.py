"""Export a deployed use-case report to PNG (one file per page) or PDF.

``python -m scripts.demo_deploy.report_export <id> [--prefix P] [--format png|pdf]
[--out DIR] [--apply]``. A dry run (the default) prints the plan and makes no calls.
"""

from __future__ import annotations

import argparse
import io
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from . import fabric as f
from . import report
from .manifest import REPO_ROOT, ManifestError, load_by_id, with_prefix

POLL_SECONDS = 3.0
TIMEOUT_SECONDS = 600.0
DOWNLOAD_TIMEOUT = 300
IMAGE_SUFFIXES = (".png", ".pdf")
SETTING_HINT = (
    "PNG export needs the tenant setting 'Export reports as image files' "
    "(off by default). Use --format pdf as the fallback."
)


def default_out(use_case: str) -> Path:
    return REPO_ROOT / "temp" / "report-review" / use_case


def plan_lines(use_case: str, fmt: str, out: Path) -> list[str]:
    return [
        f"find workspace and report for {use_case}",
        f"POST ExportTo format={fmt.upper()} and poll until Succeeded",
        "download the file (PNG: a zip with one file per page)",
        f"write to {out}",
    ]


def download(ws: str, rid: str, export_id: str) -> bytes:
    """Fetch the export file as raw bytes (f.pbi would decode it as text)."""
    url = f"{f.PBI_API}groups/{ws}/reports/{rid}/exports/{export_id}/file"
    req = urllib.request.Request(url, method="GET")
    req.add_header("Authorization", "Bearer " + f.token(f.RES_PBI))
    with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT) as resp:
        data: bytes = resp.read()
    return data


def _safe_name(member: str) -> str:
    """Basename only, so a zip entry cannot escape the output directory."""
    name = PurePosixPath(PureWindowsPath(member).as_posix()).name
    return name if name not in ("", ".", "..") else ""


def write_export(data: bytes, fmt: str, use_case: str, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    if data[:2] == b"PK":  # content, not extension
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for info in zf.infolist():
                name = _safe_name(info.filename)
                if info.is_dir() or not name:
                    continue
                target = out / name
                target.write_bytes(zf.read(info))
                written.append(target)
    else:
        target = out / (f"{use_case}.pdf" if fmt == "pdf" else f"{use_case}.png")
        target.write_bytes(data)
        written.append(target)
    return written


def _clear_stale(out: Path) -> None:
    """Remove earlier exported images/PDFs (direct children only) before writing."""
    if not out.is_dir():
        return
    for p in out.iterdir():
        if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES:
            p.unlink()


def run_export(
    use_case: str,
    prefix: str,
    fmt: str,
    out: Path,
    apply: bool,
    poll_seconds: float = POLL_SECONDS,
    timeout_seconds: float = TIMEOUT_SECONDS,
) -> int:
    uc = with_prefix(load_by_id(use_case), prefix)
    if not apply:
        print("DRY RUN - no Azure or Power BI calls will be made (use --apply)")
        for i, step in enumerate(plan_lines(uc.id, fmt, out), 1):
            print(f"{i:2d}. {step}")
        return 0

    ws = f.find_workspace(uc.workspace_name)
    if not ws:
        print(f"error: workspace '{uc.workspace_name}' not found", file=sys.stderr)
        return 1
    rid = f.find(ws, report.report_name(uc), "Report")
    if not rid:
        print(f"error: report '{report.report_name(uc)}' not found", file=sys.stderr)
        return 1

    base = f"groups/{ws}/reports/{rid}"
    status, doc = f.pbi("POST", f"{base}/ExportTo", {"format": fmt.upper()})
    if status not in (200, 202) or not isinstance(doc, dict) or not doc.get("id"):
        print(f"error: export refused: HTTP {status} {doc}", file=sys.stderr)
        if status in (400, 403):
            print(SETTING_HINT, file=sys.stderr)
        return 1
    export_id = str(doc["id"])

    deadline = time.monotonic() + timeout_seconds
    while True:
        status, doc = f.pbi("GET", f"{base}/exports/{export_id}")
        state: Any = doc.get("status") if isinstance(doc, dict) else None
        if status == 200 and state == "Succeeded":
            break
        if state == "Failed" or status >= 400:
            err = doc.get("error") if isinstance(doc, dict) else doc
            print(f"error: export failed: HTTP {status} {err or doc}", file=sys.stderr)
            return 1
        if time.monotonic() >= deadline:
            print("error: export timed out", file=sys.stderr)
            return 1
        time.sleep(poll_seconds)

    try:
        data = download(ws, rid, export_id)
    except urllib.error.HTTPError as err:
        print(f"error: download failed: HTTP {err.code}", file=sys.stderr)
        return 1
    if out.resolve() == default_out(uc.id).resolve():  # never a caller-chosen folder
        _clear_stale(out)
    for p in write_export(data, fmt, uc.id, out):
        print(f"wrote {p}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m scripts.demo_deploy.report_export")
    p.add_argument("use_case")
    p.add_argument("--prefix", default="", help="workspace-name prefix used at deploy")
    p.add_argument("--format", choices=["png", "pdf"], default="png")
    p.add_argument("--out", help="output directory (default temp/report-review/<id>/)")
    p.add_argument(
        "--apply", action="store_true", help="run the export (default: dry run)"
    )
    args = p.parse_args(argv)
    out = Path(args.out) if args.out else default_out(args.use_case)
    try:
        return run_export(args.use_case, args.prefix, args.format, out, args.apply)
    except ManifestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
