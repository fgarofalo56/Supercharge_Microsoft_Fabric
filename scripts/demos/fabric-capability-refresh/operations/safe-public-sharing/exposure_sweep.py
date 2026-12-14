"""Estate sweep for operations group 09 (Safe public sharing).

Joins the list of Publish to web embed codes to the semantic model schemas that
the metadata scanning API returns, and scores each published model with the same
patterns as ``exposure_scanner.py``. Each embed code ends in exactly one of three
outcomes:

``exposed``             the model schema has blocking findings (sensitive names or
                        person-level keys). Hidden columns are listed but cannot be
                        judged structural, because the scanner API returns no
                        relationships, so they never block here.
``clean``               a schema came back and nothing blocks. Clean means "no
                        sensitive column name was found", not "safe": names are a
                        heuristic and a column can hold sensitive data under a
                        bland name.
``schema unavailable``  no schema came back, so nothing could be scored. This is
                        NEVER clean. Causes: the model was never refreshed or
                        republished (the scanner API returns table and column names
                        only for models that were), the model uses object-level
                        security (no table or column metadata is returned), or the
                        report is not present in the scan.

A schema counts as complete only when every table came back with columns. A table with
no ``columns`` (missing or empty), a table with measures but no columns (the API does not
say whether columns were withheld), a ``schemaRetrievalError`` or a
``schemaMayNotBeUpToDate`` flag all stop a dataset from being ``clean``: it is
``exposed`` if the visible tables already show exposure, else ``schema unavailable``,
with the reason in the notes. As with the scanner, a ``clean`` is name-based only (no
data, DAX or M is read) and is not proof of safety.

Exit code: 1 if any model is exposed; else 3 if any schema is unavailable; else 0.
2 means unusable input or options, or a live listing that could not be read in full
(embed-code paging hit its bound or a page failed). In live mode the workspace list
includes personal workspaces (Publish to web also works from My Workspace); if the
``--max-workspaces`` cap truncates it, that is reported loudly and any embed code whose
report was not scanned is ``schema unavailable`` (exit 3 at best). Offline by default over fixture JSON (no
network). Live mode is read-only and needs BOTH ``--assess`` and ``--admin``; it
needs a Fabric administrator (or a service principal allowed by the admin API
tenant setting) and no extra licence.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py
    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py --json
    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py --assess --admin
"""

import argparse
import importlib.util
import json
import re
import sys
import time
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_EMBED_CODES = HERE / "fixtures" / "sweep" / "embed_codes.json"
DEFAULT_SCAN = HERE / "fixtures" / "sweep" / "scan_result.json"
EXPOSED = "exposed"
CLEAN = "clean"
UNAVAILABLE = "schema unavailable"
BATCH_SIZE = 100  # workspaces per metadata scan request (API limit)
MAX_EMBED_PAGES = (
    50  # embed-code listing pages; the admin API allows 200 requests an hour
)
NUMERIC_DATA_TYPE = re.compile(r"[A-Za-z0-9]{1,32}")
MAX_POLLS = 30
POLL_SECONDS = 5
SCAN_LIMITS = (
    "Limits: the scanner API returns table and column names only for models that were refreshed or "
    "republished, and returns no schema for a model with object-level security. Those models are "
    "reported as 'schema unavailable', never as clean."
)


def _load_sibling(name: str) -> Any:
    """Load a sibling script by file path (no sys.path assumptions, no scripts.demo_deploy import)."""
    unique = f"_safe_public_sharing_{name}"
    if unique in sys.modules:
        return sys.modules[unique]
    spec = importlib.util.spec_from_file_location(unique, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[unique] = module
    spec.loader.exec_module(module)
    return module


scanner = _load_sibling("exposure_scanner")


@dataclass
class SweepRow:
    """One embed code and its outcome."""

    artifact_id: str
    name: str
    dataset: str | None
    status: str
    blocking: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _quote(name: str) -> str:
    return "'" + str(name).replace("'", "''") + "'"


def render_dataset(dataset: dict[str, Any]) -> tuple[dict[str, str] | None, list[str]]:
    """Render a scanner-API dataset schema as TMDL text plus the tables that came back incomplete.

    Returns ``(files, incomplete)``. ``files`` is None when no schema came back at all (no
    ``tables`` list, or no table with columns). ``incomplete`` names every table that is not
    fully visible: no ``columns`` key, an empty list, or measures without columns (the API
    does not say whether columns were withheld). A dataset with any incomplete table must
    never be reported as clean.
    """
    tables = dataset.get("tables")
    if not isinstance(tables, list):
        return None, []
    files: dict[str, str] = {}
    incomplete: list[str] = []
    for index, table in enumerate(tables):
        if not isinstance(table, dict):
            incomplete.append(f"table{index} (unreadable)")
            continue
        name = str(table.get("name", f"table{index}"))
        columns = table.get("columns")
        if not isinstance(columns, list) or not columns:
            measures = table.get("measures")
            if isinstance(measures, list) and measures:
                incomplete.append(f"{name} (measures only: columns may be withheld)")
            else:
                incomplete.append(f"{name} (no columns returned)")
            continue
        lines = [f"table {_quote(name)}"]
        for col in columns:
            if not isinstance(col, dict):
                continue
            lines.append(f"\tcolumn {_quote(col.get('name', ''))}")
            data_type = col.get("dataType")
            if isinstance(data_type, str) and NUMERIC_DATA_TYPE.fullmatch(data_type):
                lines.append(f"\t\tdataType: {data_type}")
            if col.get("isHidden"):
                lines.append("\t\tisHidden")
        files[f"table{index}.tmdl"] = "\n".join(lines) + "\n"
    return files or None, incomplete


def dataset_to_tmdl(dataset: dict[str, Any]) -> dict[str, str] | None:
    """The renderable part of a dataset schema, or None when no schema came back.

    Skips incomplete tables: use ``render_dataset`` to learn which ones, because a
    partial schema must never score as clean.
    """
    return render_dataset(dataset)[0]


def schema_flags(dataset: dict[str, Any]) -> list[str]:
    """Reasons the API itself gives for distrusting a schema (``schemaRetrievalError``, stale schema)."""
    flags: list[str] = []
    if dataset.get("schemaRetrievalError"):
        flags.append(
            "the scanner API reported a schema retrieval error (text not shown)"
        )
    if dataset.get("schemaMayNotBeUpToDate"):
        flags.append("the scanner API says the schema may not be up to date")
    return flags


def _brief(names: list[str], limit: int = 5) -> str:
    shown = ", ".join(names[:limit])
    return shown + (f" and {len(names) - limit} more" if len(names) > limit else "")


def index_scan(
    scan_result: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Return (reports by id, datasets by id) across every workspace in the scan result."""
    reports: dict[str, dict[str, Any]] = {}
    datasets: dict[str, dict[str, Any]] = {}
    for ws in scan_result.get("workspaces", []):
        for rep in ws.get("reports", []):
            reports[str(rep.get("id")).lower()] = rep
        for ds in ws.get("datasets", []):
            datasets[str(ds.get("id")).lower()] = ds
    return reports, datasets


def sweep(
    embed_codes: list[dict[str, Any]],
    scan_result: dict[str, Any],
    patterns: Any = None,
    *,
    truncated: bool = False,
) -> list[SweepRow]:
    """Score every embed code. A missing or partial schema is ``schema unavailable``, never clean.

    ``truncated`` says the workspace list was cut short, which is added to the reason when a
    report is not found.
    """
    reports, datasets = index_scan(scan_result)
    rows: list[SweepRow] = []
    for code in embed_codes:
        art_id = str(code.get("artifactId", ""))
        name = str(code.get("displayName", art_id))
        art_type = str(code.get("artifactType") or "Report")
        if art_type.lower() != "report":
            rows.append(
                SweepRow(
                    art_id,
                    name,
                    None,
                    UNAVAILABLE,
                    notes=[
                        f"embed code is for a {art_type[:30]}, not a report: its model cannot be resolved here; review it by hand"
                    ],
                )
            )
            continue
        report = reports.get(art_id.lower())
        if report is None:
            reason = "report not present in the scan result"
            if truncated:
                reason += " (the workspace list was truncated: its workspace may not have been scanned)"
            rows.append(SweepRow(art_id, name, None, UNAVAILABLE, notes=[reason]))
            continue
        ds_id = str(report.get("datasetId", ""))
        dataset = datasets.get(ds_id.lower())
        if dataset is None:
            rows.append(
                SweepRow(
                    art_id,
                    name,
                    ds_id or None,
                    UNAVAILABLE,
                    notes=["model not present in the scan result"],
                )
            )
            continue
        files, incomplete = render_dataset(dataset)
        gaps = schema_flags(dataset)
        if incomplete:
            gaps.append(
                f"incomplete schema, tables not fully visible: {_brief(incomplete)}"
            )
        if files is None:
            reason = "no table or column metadata returned (never refreshed, or the model uses object-level security)"
            rows.append(
                SweepRow(art_id, name, ds_id, UNAVAILABLE, notes=[reason, *gaps])
            )
            continue
        result = scanner.score_model(
            scanner.parse_model(files), patterns, hidden_blocks=False
        )
        blocking = [
            f"{f.table}.{f.column}: {f.kind}: {f.detail}" for f in result.blocking
        ]
        notes = []
        for f in result.findings:
            if f in result.blocking:
                continue
            where = f.table if f.column is None else f"{f.table}.{f.column}"
            if f.kind == scanner.HIDDEN:
                notes.append(f"hidden column (still queryable): {where}")
            else:
                notes.append(f"{f.kind}: {where}: {f.detail}")
        notes += gaps
        if blocking:
            status = EXPOSED
        elif gaps:
            status = UNAVAILABLE
        else:
            status = CLEAN
        rows.append(SweepRow(art_id, name, ds_id, status, blocking, notes))
    return rows


def summarize(rows: list[SweepRow]) -> dict[str, int]:
    """Counts per outcome."""
    return {
        "total": len(rows),
        EXPOSED: sum(r.status == EXPOSED for r in rows),
        CLEAN: sum(r.status == CLEAN for r in rows),
        UNAVAILABLE: sum(r.status == UNAVAILABLE for r in rows),
    }


def exit_code(rows: list[SweepRow]) -> int:
    """1 if anything is exposed, else 3 if any schema is unavailable, else 0."""
    counts = summarize(rows)
    if counts[EXPOSED]:
        return 1
    if counts[UNAVAILABLE]:
        return 3
    return 0


def render(rows: list[SweepRow]) -> str:
    """Human-readable report with the summary and the limits."""
    out = []
    for r in rows:
        out.append(f"{r.status.upper():<18} {r.name} [{r.artifact_id}]")
        out += [f"    BLOCK {b}" for b in r.blocking]
        out += [f"    note  {n}" for n in r.notes]
    c = summarize(rows)
    out.append(
        f"SUMMARY: {c['total']} embed code(s): {c[EXPOSED]} exposed, {c[CLEAN]} clean, {c[UNAVAILABLE]} schema unavailable"
    )
    if c[UNAVAILABLE]:
        out.append(
            f"WARNING: {c[UNAVAILABLE]} model(s) could not be scored; do not read them as clean."
        )
    out.append(SCAN_LIMITS)
    return "\n".join(out)


# ----------------------------------------------------------------------------- live mode


class SweepError(RuntimeError):
    """A live listing could not be read in full. The sweep must not report on a partial list."""


def _entities(body: dict[str, Any]) -> list[dict[str, Any]]:
    found = body.get("artifactAccessEntities", body.get("ArtifactAccessEntities", []))
    return [e for e in found if isinstance(e, dict)]


def fetch_embed_codes(
    call: Any, base: str, token: str, max_pages: int = MAX_EMBED_PAGES
) -> list[dict[str, Any]]:
    """Read every page of the embed-code listing, bounded.

    The listing returns ``artifactAccessEntities`` plus a ``continuationToken``; the next
    page is ``?continuationToken={token}`` on the same fixed host (``continuationUri`` is
    not followed). The token arrives already percent-encoded, so it is passed on as it is
    (only a stray raw ``+``, ``=`` or space is escaped, and existing ``%XX`` is kept): it
    is not encoded twice. Hitting ``max_pages`` or a failed page raises ``SweepError``,
    because a partial list could hide an embed code. The API allows 200 requests an hour.
    """
    url = f"{base}/widelySharedArtifacts/publishedToWeb"
    codes: list[dict[str, Any]] = []
    seen: set[str] = set()
    for page in range(1, max_pages + 1):
        status, body = call("GET", url, token)
        if status in (401, 403):
            raise SweepError(
                f"needs admin: the caller cannot list embed codes (HTTP {status})"
            )
        if status != 200:
            raise SweepError(
                f"embed code listing failed on page {page} (HTTP {status}); the list is incomplete, so no result is given"
            )
        codes += _entities(body)
        next_token = body.get("continuationToken", body.get("ContinuationToken"))
        if not next_token:
            return codes
        next_token = str(next_token)
        if next_token in seen:
            raise SweepError(
                "embed code paging returned the same continuation token twice; the list is incomplete"
            )
        seen.add(next_token)
        url = (
            f"{base}/widelySharedArtifacts/publishedToWeb"
            f"?continuationToken={urllib.parse.quote(next_token, safe='%')}"
        )
    raise SweepError(
        f"embed code listing still had more pages after {max_pages} requests; the list is incomplete, so no result is given (raise MAX_EMBED_PAGES with care: 200 requests an hour)"
    )


def live_inputs(max_workspaces: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Read embed codes and metadata scan results. Read-only; bounded.

    The workspace list includes personal workspaces (Publish to web also works from My
    Workspace). When ``max_workspaces`` truncates it the returned scan result carries
    ``truncated: True`` and the sweep says so.
    """
    smoke = _load_sibling("cloud_smoke")
    host = smoke.POWERBI_HOST
    base = f"https://{host}/v1.0/myorg/admin"
    token = smoke.get_token(host)
    codes = fetch_embed_codes(smoke.call, base, token)
    status, body = smoke.call(
        "GET", f"{base}/workspaces/modified?excludePersonalWorkspaces=False", token
    )
    if status != 200:
        raise SystemExit(f"workspace listing failed (HTTP {status})")
    raw = body.get("value", [])
    all_ids = [str(w.get("id", w.get("Id", ""))) for w in raw if isinstance(w, dict)]
    truncated = len(all_ids) > max_workspaces
    ids = all_ids[:max_workspaces]
    workspaces: list[dict[str, Any]] = []
    for start in range(0, len(ids), BATCH_SIZE):
        chunk = ids[start : start + BATCH_SIZE]
        # workspaces/getInfo starts a metadata scan with a POST. It is a READ operation (it
        # returns metadata and changes nothing), and it only runs behind --assess --admin.
        status, started = smoke.call(
            "POST",
            f"{base}/workspaces/getInfo?datasetSchema=True",
            token,
            {"workspaces": chunk},
        )
        scan_id = started.get("id")
        if status >= 400 or not scan_id:
            raise SystemExit(f"metadata scan did not start (HTTP {status})")
        for _ in range(MAX_POLLS):
            status, state = smoke.call(
                "GET", f"{base}/workspaces/scanStatus/{scan_id}", token
            )
            if state.get("status") == "Succeeded":
                break
            time.sleep(POLL_SECONDS)
        else:
            raise SystemExit("metadata scan did not finish within the poll limit")
        status, result = smoke.call(
            "GET", f"{base}/workspaces/scanResult/{scan_id}", token
        )
        if status != 200:
            raise SystemExit(f"metadata scan result failed (HTTP {status})")
        workspaces += [w for w in result.get("workspaces", []) if isinstance(w, dict)]
    return codes, {
        "workspaces": workspaces,
        "truncated": truncated,
        "workspaces_total": len(all_ids),
        "workspaces_scanned": len(ids),
    }


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"ERROR: cannot read {path}: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Score Publish to web models (offline by default)."
    )
    parser.add_argument("--embed-codes", type=Path, default=DEFAULT_EMBED_CODES)
    parser.add_argument("--scan", type=Path, default=DEFAULT_SCAN)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument(
        "--assess", action="store_true", help="live read-only mode (needs --admin)"
    )
    parser.add_argument(
        "--admin", action="store_true", help="confirm a Fabric administrator identity"
    )
    parser.add_argument("--max-workspaces", type=int, default=200)
    args = parser.parse_args(argv)
    if args.assess != args.admin:
        sys.stderr.write(
            "ERROR: live mode needs BOTH --assess and --admin; offline mode needs neither.\n"
        )
        return 2
    if args.assess:
        try:
            codes, scan_result = live_inputs(max(1, args.max_workspaces))
        except SweepError as exc:
            sys.stderr.write(f"ERROR: {exc}\n")
            return 2
    else:
        codes = _read_json(args.embed_codes).get("embed_codes", [])
        scan_result = _read_json(args.scan)
    try:
        truncated = bool(scan_result.get("truncated"))
        rows = sweep(codes, scan_result, truncated=truncated)
    except scanner.TmdlParseError as exc:
        sys.stderr.write(f"ERROR: cannot score (this is NOT a clean result): {exc}\n")
        return 2
    if args.json:
        print(
            json.dumps(
                {
                    "summary": summarize(rows),
                    "limits": SCAN_LIMITS,
                    "rows": [vars(r) for r in rows],
                },
                indent=2,
            )
        )
    else:
        print(render(rows))
    if truncated:
        sys.stderr.write(
            f"WARNING: the workspace list was TRUNCATED ({scan_result.get('workspaces_scanned')} of "
            f"{scan_result.get('workspaces_total')} workspaces scanned, --max-workspaces {args.max_workspaces}). "
            "Embed codes whose report was not scanned are 'schema unavailable'. Raise --max-workspaces.\n"
        )
    return exit_code(rows)


if __name__ == "__main__":
    raise SystemExit(main())
