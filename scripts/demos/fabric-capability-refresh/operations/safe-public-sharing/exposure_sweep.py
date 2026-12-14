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

Exit code: 1 if any model is exposed; else 3 if any schema is unavailable; else 0.
2 means unusable input or options. Offline by default over fixture JSON (no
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
import sys
import time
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


def dataset_to_tmdl(dataset: dict[str, Any]) -> dict[str, str] | None:
    """Render a scanner-API dataset schema as TMDL text, or None when no schema came back."""
    tables = dataset.get("tables")
    if not isinstance(tables, list):
        return None
    files: dict[str, str] = {}
    for index, table in enumerate(tables):
        columns = table.get("columns") or []
        if not columns:
            continue
        lines = [f"table {_quote(table.get('name', f'table{index}'))}"]
        for col in columns:
            lines.append(f"\tcolumn {_quote(col.get('name', ''))}")
            if col.get("isHidden"):
                lines.append("\t\tisHidden")
        files[f"table{index}.tmdl"] = "\n".join(lines) + "\n"
    return files or None


def index_scan(
    scan_result: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Return (reports by id, datasets by id) across every workspace in the scan result."""
    reports: dict[str, dict[str, Any]] = {}
    datasets: dict[str, dict[str, Any]] = {}
    for ws in scan_result.get("workspaces", []):
        for rep in ws.get("reports", []):
            reports[str(rep.get("id"))] = rep
        for ds in ws.get("datasets", []):
            datasets[str(ds.get("id"))] = ds
    return reports, datasets


def sweep(
    embed_codes: list[dict[str, Any]],
    scan_result: dict[str, Any],
    patterns: Any = None,
) -> list[SweepRow]:
    """Score every embed code. A missing schema is ``schema unavailable``, never clean."""
    reports, datasets = index_scan(scan_result)
    rows: list[SweepRow] = []
    for code in embed_codes:
        art_id = str(code.get("artifactId", ""))
        name = str(code.get("displayName", art_id))
        report = reports.get(art_id)
        if report is None:
            rows.append(
                SweepRow(
                    art_id,
                    name,
                    None,
                    UNAVAILABLE,
                    notes=["report not present in the scan result"],
                )
            )
            continue
        ds_id = str(report.get("datasetId", ""))
        dataset = datasets.get(ds_id)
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
        files = dataset_to_tmdl(dataset)
        if files is None:
            reason = "no table or column metadata returned (never refreshed, or the model uses object-level security)"
            rows.append(SweepRow(art_id, name, ds_id, UNAVAILABLE, notes=[reason]))
            continue
        result = scanner.score_model(
            scanner.parse_model(files), patterns, hidden_blocks=False
        )
        blocking = [
            f"{f.table}.{f.column}: {f.kind}: {f.detail}" for f in result.blocking
        ]
        hidden = [
            f"{f.table}.{f.column}" for f in result.findings if f.kind == scanner.HIDDEN
        ]
        notes = [f"hidden column (still queryable): {h}" for h in hidden]
        rows.append(
            SweepRow(
                art_id, name, ds_id, CLEAN if result.ok else EXPOSED, blocking, notes
            )
        )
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


def _entities(body: dict[str, Any]) -> list[dict[str, Any]]:
    found = body.get("artifactAccessEntities", body.get("ArtifactAccessEntities", []))
    return [e for e in found if isinstance(e, dict)]


def live_inputs(max_workspaces: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Read embed codes and metadata scan results. Read-only; bounded."""
    smoke = _load_sibling("cloud_smoke")
    host = smoke.POWERBI_HOST
    base = f"https://{host}/v1.0/myorg/admin"
    token = smoke.get_token(host)
    status, body = smoke.call(
        "GET", f"{base}/widelySharedArtifacts/publishedToWeb", token
    )
    if status in (401, 403):
        raise SystemExit(
            f"needs admin: the caller cannot list embed codes (HTTP {status})"
        )
    if status != 200:
        raise SystemExit(f"embed code listing failed (HTTP {status})")
    codes = _entities(body)
    status, body = smoke.call(
        "GET", f"{base}/workspaces/modified?excludePersonalWorkspaces=True", token
    )
    if status != 200:
        raise SystemExit(f"workspace listing failed (HTTP {status})")
    raw = body.get("value", [])
    ids = [str(w.get("id", w.get("Id", ""))) for w in raw if isinstance(w, dict)][
        :max_workspaces
    ]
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
    return codes, {"workspaces": workspaces}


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
        codes, scan_result = live_inputs(max(1, args.max_workspaces))
    else:
        codes = _read_json(args.embed_codes).get("embed_codes", [])
        scan_result = _read_json(args.scan)
    try:
        rows = sweep(codes, scan_result)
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
    return exit_code(rows)


if __name__ == "__main__":
    raise SystemExit(main())
