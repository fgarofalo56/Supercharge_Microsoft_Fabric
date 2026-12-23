"""Compare SSRS and Fabric PDF renders of paginated reports (Tutorial 45, Step 8.3).

For each report, renders a PDF on SSRS (URL access) and in Fabric (Power BI
export API), turns every page into pixels and counts the pixels that differ. A
report fails when its worst page differs in more than 1% of pixels, and the
script then exits 3. PDF pages are rasterised with pypdfium2 (BSD-3-Clause or
Apache-2.0), imported only for a live run.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import quote, urlsplit

if TYPE_CHECKING:
    import argparse
    from collections.abc import Callable, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs

FAIL_ABOVE_PERCENT = 1.0
RENDER_DPI = 96
POWER_BI_API = "https://api.powerbi.com/v1.0/myorg"
POWER_BI_SCOPE = "https://analysis.windows.net/powerbi/api/.default"
EXPORT_TIMEOUT_SECONDS = 600


def _sibling(filename: str, name: str) -> Any:
    """Load another script in this folder (its name starts with a digit)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Path(__file__).with_name(filename)
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


ssrs = _sibling("04_export_ssrs_subscriptions.py", "tutorial45_ssrs")


@dataclass(frozen=True)
class Page:
    """Pixels row by row, ``channels`` bytes each, with no padding."""

    width: int
    height: int
    channels: int
    pixels: bytes


def page_difference(source: Page | None, target: Page | None) -> float:
    """Percent of pixels that differ. A missing page differs completely."""
    if source is None or target is None:
        return 100.0
    if source == target:
        return 0.0
    if source.channels != target.channels:
        return 100.0
    size = source.channels
    width, height = min(source.width, target.width), min(source.height, target.height)
    total = max(source.width, target.width) * max(source.height, target.height)
    different = total - width * height  # area only one page covers
    for row in range(height):
        first = source.pixels[row * source.width * size :][: width * size]
        second = target.pixels[row * target.width * size :][: width * size]
        if first != second:
            different += sum(
                first[i : i + size] != second[i : i + size]
                for i in range(0, width * size, size)
            )
    return 100.0 * different / total if total else 0.0


def compare_reports(source: list[Page], target: list[Page]) -> tuple[float, str]:
    """Return the worst page difference and a short description."""
    count = max(len(source), len(target))
    if not count:
        raise cli.CliError("Neither render has a page.")
    scores = [
        page_difference(
            source[i] if i < len(source) else None,
            target[i] if i < len(target) else None,
        )
        for i in range(count)
    ]
    worst = max(scores)
    detail = f"pages {len(source)}/{len(target)}, worst page {scores.index(worst) + 1}"
    return worst, detail


def passes(percent: float) -> bool:
    return percent <= FAIL_ABOVE_PERCENT


def rasterise(pdf: bytes) -> list[Page]:
    pdfium = cli.require_module("pypdfium2", "pypdfium2")
    try:
        document = pdfium.PdfDocument(pdf)
        pages = []
        for index in range(len(document)):
            bitmap = document[index].render(scale=RENDER_DPI / 72)
            data = bytes(bitmap.buffer)
            row = bitmap.width * bitmap.n_channels
            pixels = b"".join(
                data[y * bitmap.stride : y * bitmap.stride + row]
                for y in range(bitmap.height)
            )
            pages.append(Page(bitmap.width, bitmap.height, bitmap.n_channels, pixels))
        return pages
    except Exception as exc:
        raise cli.CliError(f"Could not rasterise a PDF: {exc}") from exc


def ssrs_pdf(session: Any, report_server: str, report_path: str) -> bytes:
    """Render a report through SSRS URL access."""
    parts = urlsplit(report_server)
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or parts.username
        or parts.query
    ):
        raise cli.CliError("--source-ssrs must look like http://server/reportserver.")
    if not report_path.startswith("/"):
        raise cli.CliError(f"Report path must start with '/': {report_path}")
    url = (
        f"{report_server.rstrip('/')}?{quote(report_path)}"
        "&rs:Command=Render&rs:Format=PDF"
    )
    reply = session.get(url, timeout=300, allow_redirects=False)
    if reply.status_code != 200 or not reply.content.startswith(b"%PDF"):
        raise cli.CliError(f"SSRS did not return a PDF ({reply.status_code}).")
    return reply.content


def _checked(reply: Any, *expected: int) -> Any:
    if reply.status_code not in expected:
        raise cli.CliError(f"Power BI export returned {reply.status_code}.")
    return reply


def fabric_pdf(
    session: Any,
    workspace_id: str,
    report_id: str,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    """Export a paginated report to PDF with the Power BI export-to-file API."""
    fabric.require_guid(workspace_id, "Workspace ID")
    fabric.require_guid(report_id, "target_report_id")
    base = f"{POWER_BI_API}/groups/{workspace_id}/reports/{report_id}"
    started = session.post(f"{base}/ExportTo", json={"format": "PDF"}, timeout=60)
    job = _checked(started, 200, 202).json()
    export = f"{base}/exports/{quote(str(job.get('id', '')), safe='')}"
    waited = 0.0
    while waited <= EXPORT_TIMEOUT_SECONDS:
        reply = _checked(session.get(export, timeout=60), 200, 202)
        status = reply.json().get("status")
        if status == "Succeeded":
            return _checked(session.get(f"{export}/file", timeout=300), 200).content
        if status == "Failed":
            raise cli.CliError("Power BI could not export the report.")
        try:
            delay = max(1.0, float(reply.headers.get("Retry-After", 5)))
        except ValueError:
            delay = 5.0
        sleep(delay)
        waited += delay
    raise cli.CliError("The Power BI export did not finish in time.")


def mock_renders() -> list[tuple[str, list[Page], list[Page]]]:
    """Two reports: one identical, one with 0.5% of its pixels changed."""
    blank = Page(20, 10, 3, b"\xff" * 600)
    changed = Page(20, 10, 3, b"\x00" * 3 + b"\xff" * 597)
    return [
        ("/Finance/Monthly PnL", [blank, blank], [blank, blank]),
        ("/Sales/Regional Summary", [blank], [changed]),
    ]


def write_report(path: str, rows: list[list[str]]) -> None:
    table = outputs.HtmlTable(
        ["Report", "Result", "Different pixels (worst page)", "Detail"], rows
    )
    failed = sum(row[1] != "Pass" for row in rows)
    summary = (
        f"{len(rows)} reports, {failed} not passing. A report fails above "
        f"{FAIL_ABOVE_PERCENT:g}% different pixels. {outputs.generated_line()}"
    )
    outputs.write_html(
        path, "RDL pixel comparison", [("Summary", summary), ("Reports", table)]
    )


def _live_renders(args: argparse.Namespace) -> Iterator[tuple[str, Any, Any]]:
    """Yield ``(path, source pages, target pages)``, or ``(path, error, None)``."""
    workspace = fabric.require_guid(
        args.target_fabric_workspace, "--target-fabric-workspace"
    )
    reports = outputs.read_csv(args.report_list)
    if not reports or not {"report_path", "target_report_id"} <= set(reports[0]):
        raise cli.CliError("--report-list needs report_path and target_report_id.")
    source = ssrs.ntlm_session(args.ssrs_user, args.ssrs_password_env)
    requests = cli.require_module("requests", "requests")
    target = requests.Session()
    target.headers["Authorization"] = f"Bearer {fabric.get_token(POWER_BI_SCOPE)}"
    for report in reports:
        path = report["report_path"]
        try:
            first = rasterise(ssrs_pdf(source, args.source_ssrs, path))
            second = rasterise(
                fabric_pdf(target, workspace, report["target_report_id"])
            )
        except (cli.CliError, OSError, ValueError) as exc:  # requests raises OSError
            yield path, str(exc), None
        else:
            yield path, first, second


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Compare SSRS and Fabric renders of paginated reports.")
    parser.add_argument("--source-ssrs", help="http://server/reportserver")
    parser.add_argument("--ssrs-user", help="DOMAIN\\user")
    parser.add_argument(
        "--ssrs-password-env",
        default="SSRS_PASSWORD",
        help="Name of the environment variable holding the password.",
    )
    parser.add_argument("--target-fabric-workspace", help="Workspace ID")
    parser.add_argument("--report-list", help="CSV: report_path,target_report_id")
    parser.add_argument("--output", default="./pixel-diff-report.html")
    return parser


def _run(args: argparse.Namespace) -> int:
    cli.require_args(
        args, "source_ssrs", "ssrs_user", "target_fabric_workspace", "report_list"
    )
    renders = mock_renders() if args.mock_mode else _live_renders(args)
    rows, failed, errors = [], 0, 0
    for name, source, target in renders:
        if target is None:
            errors += 1
            rows.append([name, "Not compared", "", source])
            continue
        percent, detail = compare_reports(source, target)
        failed += not passes(percent)
        result = "Pass" if passes(percent) else "Fail"
        rows.append([name, result, f"{percent:.3f}%", detail])
    write_report(args.output, rows)
    print(f"{len(rows)} reports, {failed} failed, {errors} not compared: {args.output}")
    if failed:
        return cli.EXIT_VALIDATION_FAILED
    return cli.EXIT_ERROR if errors else cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
