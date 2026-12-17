"""CLI: ``python -m scripts.demo_deploy deploy|validate|list``."""

from __future__ import annotations

import argparse
import contextlib
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from . import agent as agent_mod
from . import fabric as f
from . import governance as gov
from . import model as model_mod
from . import onelake, pipeline, report
from .convert import Lakehouse, notebook_definition
from .manifest import (
    REPO_ROOT,
    ManifestError,
    UseCase,
    check_workspace_collisions,
    list_ids,
    load_all,
    load_by_id,
    with_prefix,
)
from .state import DeployState, default_path

if TYPE_CHECKING:
    from collections.abc import Iterator

LAYERS = ("bronze", "silver", "gold")
ENV_LOCK = "DEMO_DEPLOY_LOCK"
DEFAULT_LOCK = REPO_ROOT / "temp" / "va-showcase" / "deploy.lock"
SCRATCH = REPO_ROOT / "temp" / "demo-deploy"
ENV_TENANT = "DEMO_TENANT_ID"
ENV_CAPACITY = "DEMO_CAPACITY_ID"
ENV_SALT = "FABRIC_POC_HASH_SALT"
HEADERS = [
    "use case",
    "pipeline",
    "gold rows",
    "model refresh",
    "DAX",
    "report",
    "agent",
]


def _out(path_dir: Path) -> Path:
    return path_dir / "output"


def generate_commands(uc: UseCase) -> list[list[str]]:
    """Local generator invocations (one per manifest generator)."""
    out = str(_out(SCRATCH / uc.id))
    cmds = []
    for g in uc.generators:
        base = [sys.executable, "data_generation/generate.py", "--output", out]
        days = g.history_days or uc.history_days
        tail = ["--days", str(days)] if days else []
        if g.flag:
            cmds.append([*base, g.flag, str(g.records), *tail])
        else:
            cmds.append([*base, "--dataset", g.key, "--records", str(g.records), *tail])
    return cmds


def notebook_name(layer: str, path: str) -> str:
    """Notebook display name: the file stem (repo stems already carry the layer)."""
    stem = Path(path).stem
    return stem if layer in stem else f"{layer}_{stem}"


def plan(uc: UseCase) -> list[str]:
    steps = [f"use case: {uc.id} ({uc.title})", f"workspace: {uc.workspace_name}"]
    steps += ["generate: python " + " ".join(c[1:]) for c in generate_commands(uc)]
    steps.append("ensure lakehouses: lh_bronze, lh_silver, lh_gold")
    steps += [f"upload {u.source} -> lh_bronze/{u.target}" for u in uc.uploads]
    for layer in LAYERS:
        steps += [f"notebook [{layer}]: {p}" for p in uc.notebooks[layer]]
    steps.append(f"pipeline: {uc.id}_pipeline (bronze -> silver -> gold), run and wait")
    steps.append("refresh SQL endpoint metadata (lh_gold)")
    steps.append(f"model: {model_mod.model_name(uc)} tables={uc.gold_tables}")
    steps.append("model refresh + DAX smoke query")
    steps.append(f"report: {report.report_name(uc)}")
    steps.append(f"agent: {agent_mod.agent_name(uc)} (published)")
    steps.append(gov.summary_line(uc))
    return steps


def _require_env(*names: str) -> dict[str, str]:
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise SystemExit(f"error: set environment variable(s): {', '.join(missing)}")
    return {n: os.environ[n] for n in names}


def _generate_env() -> dict[str, str]:
    """Environment for generate subprocesses: repo root first on PYTHONPATH."""
    env = dict(os.environ)
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(REPO_ROOT) + (os.pathsep + existing if existing else "")
    return env


def _generate(uc: UseCase) -> Path:
    out = _out(SCRATCH / uc.id)
    out.mkdir(parents=True, exist_ok=True)
    for cmd in generate_commands(uc):
        subprocess.run(cmd, check=True, cwd=REPO_ROOT, env=_generate_env())
    return out


def deploy(
    uc: UseCase,
    dry_run: bool = False,
    state: DeployState | None = None,
    governance_mode: str = "plan",
) -> int:
    """Deploy one use case; every workspace/item ensured is recorded into ``state``."""
    if dry_run:
        print("DRY RUN - no Azure or subprocess calls will be made")
        for i, step in enumerate(plan(uc), 1):
            print(f"{i:2d}. {step}")
        return 0

    env = _require_env(ENV_SALT, ENV_CAPACITY)
    out_dir = _generate(uc)

    ws = f.ensure_workspace(uc.workspace_name, env[ENV_CAPACITY])
    if state is None:
        state = DeployState(default_path())
    kind = "va" if uc.id.startswith("va-") else "usecase"
    state.record_workspace(
        uc.workspace_name, ws, kind, f"usecase:{uc.id}", description=uc.description
    )
    try:
        return _deploy_items(uc, ws, out_dir, state, governance_mode)
    finally:
        _record_live_items(state, uc.workspace_name, ws)
        state.save()


def _record_live_items(state: DeployState, ws_name: str, ws: str) -> None:
    """Record every item now in the workspace (covers model/report/agent helpers)."""
    try:
        live = f.items(ws)
    except Exception as exc:  # recording must never mask the deploy result
        print(f"warning: could not list items for state: {type(exc).__name__}")
        return
    for it in live:
        if it.get("type") != "SQLEndpoint":
            state.record_item(ws_name, it["type"], it["displayName"], it["id"])


def _deploy_items(
    uc: UseCase,
    ws: str,
    out_dir: Path,
    state: DeployState,
    governance_mode: str = "plan",
) -> int:
    lh = {layer: f.ensure_lakehouse(ws, f"lh_{layer}") for layer in LAYERS}
    for layer in LAYERS:
        state.record_item(uc.workspace_name, "Lakehouse", f"lh_{layer}", lh[layer])
    for u in uc.uploads:
        n = onelake.upload_file(ws, lh["bronze"], out_dir / u.source, u.target)
        print(f"  uploaded {u.source} ({n:,} bytes)")

    lakehouses = {layer: Lakehouse(lh[layer], f"lh_{layer}", ws) for layer in LAYERS}
    known = {
        "bronze": [lakehouses["bronze"]],
        "silver": [lakehouses["bronze"], lakehouses["silver"]],
        "gold": [lakehouses[x] for x in LAYERS],
    }
    ordered: list[tuple[str, str, str]] = []
    for layer in LAYERS:
        for rel in uc.notebooks[layer]:
            name = notebook_name(layer, rel)
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            definition = notebook_definition(text, lakehouses[layer], known[layer])
            nb_id = f.ensure_item(ws, name, "Notebook", definition)
            ordered.append((layer, name, nb_id))
            state.record_item(uc.workspace_name, "Notebook", name, nb_id)

    content = pipeline.build_pipeline(ws, ordered)
    pl_name = f"{uc.id}_pipeline"
    pl_id = f.ensure_item(
        ws, pl_name, "DataPipeline", pipeline.pipeline_definition(content)
    )
    state.record_item(uc.workspace_name, "DataPipeline", pl_name, pl_id)
    job = f.run_job(ws, pl_id, "Pipeline")
    doc = f.wait_job(ws, pl_id, job)
    print(f"  pipeline: {doc.get('status')}")
    if doc.get("status") != "Completed":
        for act in f.pipeline_activity_runs(ws, job):
            print(f"    {act.get('activityName')}: {act.get('status')}")
        return 1

    sql = f.lakehouse_sql_endpoint(ws, lh["gold"])
    f.refresh_sql_metadata(ws, sql["id"])
    fetch = lambda: model_mod.fetch_columns_sql(  # noqa: E731
        sql["connectionString"], "lh_gold", uc.gold_tables
    )
    columns = fetch()
    model_id = model_mod.deploy_model(ws, uc, sql, lambda: columns)
    print(f"  model refresh: {model_mod.refresh_model(ws, model_id)}")
    print(f"  DAX smoke {model_mod.smoke_dax(ws, model_id, uc.dax_smoke)}")
    report.deploy_report(ws, uc, model_id)
    agent_mod.deploy_agent(ws, uc, lh["gold"], "lh_gold", columns)
    print(f"deployed {uc.id}")
    return _governance_step(uc, ws, governance_mode)


def report_only_plan(uc: UseCase) -> list[str]:
    """Steps of ``deploy --report-only``: model and report only, no data work."""
    return [
        f"use case: {uc.id} ({uc.title})",
        f"workspace: {uc.workspace_name} (must already exist)",
        "find lakehouse lh_gold (must already exist)",
        "refresh SQL endpoint metadata (lh_gold)",
        f"check gold tables exist and are non-empty: {uc.gold_tables}",
        f"model: {model_mod.model_name(uc)} tables={uc.gold_tables}",
        "model refresh + DAX smoke query",
        f"report: {report.report_name(uc)}",
        gov.summary_line(uc),
    ]


def deploy_report_only(
    uc: UseCase,
    dry_run: bool = False,
    state: DeployState | None = None,
    governance_mode: str = "plan",
) -> int:
    """Update the model and report of an already-deployed use case.

    Never creates a workspace or lakehouse, generates data, uploads, runs a
    notebook or pipeline, or touches the data agent.
    """
    if dry_run:
        print("DRY RUN - no Azure or subprocess calls will be made")
        for i, step in enumerate(report_only_plan(uc), 1):
            print(f"{i:2d}. {step}")
        return 0

    hint = "run a full deploy first (python -m scripts.demo_deploy deploy <id>)"
    ws = f.find_workspace(uc.workspace_name)
    if not ws:
        print(
            f"error: workspace '{uc.workspace_name}' not found; {hint}", file=sys.stderr
        )
        return 1
    gold = f.find(ws, "lh_gold", "Lakehouse")
    if not gold:
        print(f"error: lakehouse lh_gold not found; {hint}", file=sys.stderr)
        return 1

    if state is None:
        state = DeployState(default_path())
    kind = "va" if uc.id.startswith("va-") else "usecase"
    state.record_workspace(
        uc.workspace_name, ws, kind, f"usecase:{uc.id}", description=uc.description
    )
    try:
        sql = f.lakehouse_sql_endpoint(ws, gold)
        f.refresh_sql_metadata(ws, sql["id"])
        try:
            counts = model_mod.count_rows_sql(
                sql["connectionString"], "lh_gold", uc.gold_tables
            )
        except Exception as exc:  # a missing table raises
            print(
                f"error: could not count gold tables ({type(exc).__name__}: "
                f"{str(exc)[:120]}); {hint}",
                file=sys.stderr,
            )
            return 1
        bad = [t for t in uc.gold_tables if counts.get(t, 0) <= 0]
        if bad:
            print(
                f"error: gold tables missing or empty: {bad}; {hint}", file=sys.stderr
            )
            return 1
        columns = model_mod.fetch_columns_sql(
            sql["connectionString"], "lh_gold", uc.gold_tables
        )
        model_id = model_mod.deploy_model(ws, uc, sql, lambda: columns)
        status = model_mod.refresh_model(ws, model_id)
        print(f"  model refresh: {status}")
        if status != "Completed":
            print(
                "error: model refresh did not complete; report not pushed",
                file=sys.stderr,
            )
            return 1
        print(f"  DAX smoke {model_mod.smoke_dax(ws, model_id, uc.dax_smoke)}")
        report.deploy_report(ws, uc, model_id)
        print(f"report updated {uc.id}")
        return _governance_step(uc, ws, governance_mode)
    finally:
        _record_live_items(state, uc.workspace_name, ws)
        state.save()


def _governance_step(uc: UseCase, ws: str, mode: str) -> int:
    """Governance after the deploy: print the plan, or apply it with ``apply``."""
    try:
        if mode == "apply":
            return gov.apply(uc, ws=ws)
        return gov.plan(uc)
    except gov.GovernanceError as exc:
        print(f"error: governance: {exc}", file=sys.stderr)
        return 1


def validate_one(uc: UseCase) -> list[str]:
    """One result row; every cell is 'OK ...' or a failure description."""
    row = [uc.id] + ["-"] * (len(HEADERS) - 1)
    ws = f.find_workspace(uc.workspace_name)
    if not ws:
        row[1] = "no workspace"
        return row

    def attempt(idx: int, fn) -> None:  # type: ignore[no-untyped-def]
        try:
            row[idx] = fn()
        except Exception as exc:
            row[idx] = f"FAIL {type(exc).__name__}: {str(exc)[:60]}"

    def pipeline_cell() -> str:
        pl = f.find(ws, f"{uc.id}_pipeline", "DataPipeline")
        if not pl:
            return "FAIL missing"
        _, _, res = f.call("GET", f"workspaces/{ws}/items/{pl}/jobs/instances")
        runs = res.get("value", []) if isinstance(res, dict) else []
        status = runs[0]["status"] if runs else "never run"
        return "OK Completed" if status == "Completed" else f"FAIL {status}"

    def rows_cell() -> str:
        gold = f.find(ws, "lh_gold", "Lakehouse")
        if not gold:
            return "FAIL no lh_gold"
        sql = f.lakehouse_sql_endpoint(ws, gold)
        counts = model_mod.count_rows_sql(
            sql["connectionString"], "lh_gold", uc.gold_tables
        )
        empty = [t for t, n in counts.items() if n <= 0]
        return f"FAIL empty: {empty}" if empty else f"OK {sum(counts.values()):,}"

    model_id = f.find(ws, model_mod.model_name(uc), "SemanticModel")

    def refresh_cell() -> str:
        if not model_id:
            return "FAIL no model"
        _, hist = f.pbi("GET", f"groups/{ws}/datasets/{model_id}/refreshes?$top=1")
        values = hist.get("value", []) if isinstance(hist, dict) else []
        status = values[0]["status"] if values else "never refreshed"
        return "OK Completed" if status == "Completed" else f"FAIL {status}"

    def dax_cell() -> str:
        if not model_id:
            return "FAIL no model"
        n = len(model_mod.execute_dax(ws, model_id, uc.dax_smoke))
        return f"OK {n} rows" if n >= 1 else "FAIL 0 rows"

    def report_cell() -> str:
        rid = f.find(ws, report.report_name(uc), "Report")
        if not rid:
            return "FAIL missing"
        status, doc = f.pbi("GET", f"groups/{ws}/reports/{rid}")
        if status != 200:
            return f"FAIL HTTP {status}"
        if model_id and doc.get("datasetId") != model_id:
            return "FAIL dataset mismatch"
        return "OK"

    def agent_cell() -> str:
        aid = f.find(ws, agent_mod.agent_name(uc), "DataAgent")
        if not aid:
            return "FAIL missing"
        selected = set(agent_mod.get_selected_tables(ws, aid))
        missing = set(uc.gold_tables) - selected
        return f"FAIL unselected: {sorted(missing)}" if missing else "OK"

    attempt(1, pipeline_cell)
    attempt(2, rows_cell)
    attempt(3, refresh_cell)
    attempt(4, dax_cell)
    attempt(5, report_cell)
    attempt(6, agent_cell)
    return row


def format_table(rows: list[list[str]]) -> str:
    widths = [max(len(r[i]) for r in [HEADERS, *rows]) for i in range(len(HEADERS))]

    def line(cells: list[str]) -> str:
        return (
            "| "
            + " | ".join(c.ljust(w) for c, w in zip(cells, widths, strict=True))
            + " |"
        )

    sep = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    return "\n".join([line(HEADERS), sep, *[line(r) for r in rows]])


def _report_collisions(prefix: str = "") -> bool:
    """Check ALL manifests for shared-workspace collisions; print and return True if any."""
    manifests = load_all()
    problems = (
        check_workspace_collisions(manifests, prefix)
        if prefix
        else check_workspace_collisions(manifests)
    )
    for msg in problems:
        print(f"error: collision: {msg}", file=sys.stderr)
    return bool(problems)


def lock_path() -> Path:
    return Path(os.environ.get(ENV_LOCK) or DEFAULT_LOCK)


def pid_alive(pid: int) -> bool:
    """Process liveness that works on Windows (os.kill(pid, 0) does not)."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.OpenProcess(
            0x1000, False, pid
        )  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return bool(kernel32.GetLastError() == 5)  # access denied: process exists
        try:
            code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@contextlib.contextmanager
def deploy_lock(uc_id: str) -> Iterator[None]:
    """One deploy at a time: refuse if a live other pid holds the lock; replace stale."""
    path = lock_path()
    if path.exists():
        try:
            held = int(path.read_text(encoding="utf-8").split()[0])
        except (ValueError, IndexError, OSError):
            held = 0
        if held and held != os.getpid() and pid_alive(held):
            raise SystemExit(
                f"error: another deploy is running (pid {held}, lock {path}); "
                "one deploy at a time"
            )
        print(f"notice: replacing stale deploy lock {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path.write_text(f"{os.getpid()} {uc_id} {started}\n", encoding="utf-8")
    try:
        yield
    finally:
        path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    p = argparse.ArgumentParser(prog="python -m scripts.demo_deploy")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("deploy", help="deploy a use case as a Fabric demo")
    d.add_argument("use_case")
    d.add_argument("--dry-run", action="store_true", help="print the plan only")
    d.add_argument(
        "--prefix", default="", help="prepend to workspace names (in memory)"
    )
    d.add_argument("--state", help="deployed-state JSON path (default per prefix)")
    d.add_argument(
        "--governance",
        choices=["plan", "apply"],
        default="plan",
        help="governance after the deploy: print the plan (default) or apply it",
    )
    d.add_argument(
        "--report-only",
        action="store_true",
        help="update only the semantic model and report of a deployed use case",
    )
    g = sub.add_parser(
        "governance", help="tags, descriptions, OneLake roles, label (plan by default)"
    )
    gsub = g.add_subparsers(dest="gov_cmd", required=True)
    for gname, ghelp in (
        ("plan", "print every intended call; makes none"),
        ("apply", "apply to the deployed workspace (writes a snapshot first)"),
        ("scan", "run the model exposure scanner offline"),
        ("restore", "put tags, descriptions and our roles back to a snapshot"),
    ):
        gp = gsub.add_parser(gname, help=ghelp)
        gp.add_argument("use_case")
        gp.add_argument("--prefix", default="", help="workspace-name prefix")
        if gname == "scan":
            gp.add_argument(
                "--tmdl-dir", help="scan this directory of TMDL files instead"
            )
        if gname == "restore":
            gp.add_argument(
                "--snapshot", required=True, help="snapshot JSON to restore"
            )
            gp.add_argument(
                "--dry-run", action="store_true", help="print the plan only"
            )
    v = sub.add_parser("validate", help="print the validation table")
    v.add_argument("use_case", nargs="?")
    v.add_argument("--all", action="store_true")
    v.add_argument("--prefix", default="", help="workspace-name prefix used at deploy")
    v.add_argument(
        "--workspace", help="validate every use case deployed to this workspace"
    )
    sub.add_parser("list", help="list known use cases")
    c = sub.add_parser("catalog", help="generate the demo-hub catalog from state")
    c.add_argument("--prefix", default="", help="selects the default state file")
    c.add_argument("--state", help="deployed-state JSON path (default per prefix)")
    c.add_argument(
        "--out", help="output path (default demo-hub/src/data/demo-catalog.json)"
    )
    hub = sub.add_parser("hub", help="push-button demo hub: up, down, status")
    hsub = hub.add_subparsers(dest="hub_cmd", required=True)
    hu = hsub.add_parser(
        "up", help="deploy a profile, build the catalog, publish the hub"
    )
    hu.add_argument(
        "--capacity-id", required=True, help="Fabric capacity id (never scaled)"
    )
    hu.add_argument(
        "--prefix", default="", help='workspace-name prefix, e.g. "Demo - "'
    )
    hu.add_argument("--profile", choices=["smoke", "default"], default="default")
    hu.add_argument(
        "--with", dest="with_", choices=["openfda"], help="opt in to openFDA"
    )
    hu.add_argument("--yes", action="store_true", help="skip typed confirmations")
    hu.add_argument(
        "--non-interactive",
        action="store_true",
        help="CI mode: RAYFIN_TOKEN publish, never prompt",
    )
    hu.add_argument("--state", help="deployed-state JSON path (default per prefix)")
    hu.add_argument("--dry-run", action="store_true", help="print the plan only")
    hu.add_argument("--no-publish", action="store_true", help="skip the Rayfin publish")
    hu.add_argument(
        "--hub-workspace", help="hub workspace name (default '<prefix>Hub')"
    )
    hd = hsub.add_parser(
        "down", help="delete the state-recorded workspaces of a prefix"
    )
    hd.add_argument("--prefix", required=True)
    hd.add_argument("--yes", action="store_true")
    hd.add_argument("--state", help="deployed-state JSON path (default per prefix)")
    hs = hsub.add_parser("status", help="state plus live presence per workspace")
    hs.add_argument("--prefix", default="")
    hs.add_argument("--state", help="deployed-state JSON path (default per prefix)")
    hs.add_argument(
        "--hub-id", action="store_true", help="print only the hub workspace id"
    )
    lr = sub.add_parser(
        "local-run", help="run the notebooks locally in Docker Spark+Delta"
    )
    lr.add_argument("use_case")
    lr.add_argument("--count", type=int, default=2000, help="records per generator key")
    lr.add_argument("--keep", action="store_true", help="keep the scratch lakehouses")
    lr.add_argument(
        "--only", choices=LAYERS, help="run one layer (builds on a --keep run)"
    )
    lr.add_argument(
        "--rerun",
        action="store_true",
        help="run the chain, fake a stale prior table layout, run it again (idempotency)",
    )
    args = p.parse_args(argv)

    try:
        if args.cmd == "list":
            print("\n".join(list_ids()))
            return 0
        if args.cmd == "local-run":
            from .local_run import run_local

            return run_local(
                load_by_id(args.use_case),
                args.count,
                args.keep,
                args.only,
                rerun=args.rerun,
            )
        if args.cmd == "hub":
            from . import hub as hub_mod

            if args.hub_cmd == "up":
                return hub_mod.run_up(
                    args,
                    deploy_fn=deploy,
                    lock_fn=deploy_lock,
                    collisions_fn=_report_collisions,
                )
            if args.hub_cmd == "down":
                return hub_mod.run_down(args)
            return hub_mod.run_status(args)
        if args.cmd == "catalog":
            from .hub_catalog import DEFAULT_OUT, write_catalog

            st = DeployState.load(args.state or default_path(args.prefix))
            return write_catalog(st, Path(args.out) if args.out else DEFAULT_OUT)
        if args.cmd == "governance":
            return gov.run_cli(args)
        if args.cmd == "deploy":
            uc = with_prefix(load_by_id(args.use_case), args.prefix)
            if _report_collisions(args.prefix):
                return 2
            run = deploy_report_only if args.report_only else deploy
            if args.dry_run:
                return run(uc, True)
            st = DeployState.load(args.state or default_path(args.prefix))
            st.prefix = args.prefix
            with deploy_lock(uc.id):
                return run(uc, False, st, args.governance)
        if args.workspace:
            ids = [
                m.id
                for m in load_all()
                if args.prefix + m.workspace_name == args.workspace
            ]
            if not ids:
                p.error(f"no use case has workspace '{args.workspace}'")
        else:
            ids = list_ids() if args.all else ([args.use_case] if args.use_case else [])
        if not ids:
            p.error("validate needs a use case id, --all or --workspace")
        if _report_collisions(args.prefix):
            return 2
        rows = [validate_one(with_prefix(load_by_id(i), args.prefix)) for i in ids]
        print(format_table(rows))
        return 0 if all(c.startswith("OK") for r in rows for c in r[1:]) else 1
    except ManifestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
