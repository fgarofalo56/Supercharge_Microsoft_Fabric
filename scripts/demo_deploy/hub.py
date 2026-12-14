"""``hub up|down|status``: push-button Fabric demo hub (deploy, catalog, publish).

Never prints tenant, workspace or item IDs; the only identifier-like output is the
hosting URL Rayfin returns. Never scales, resumes or suspends the capacity.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from . import fabric as f
from .hub_catalog import write_catalog
from .manifest import REPO_ROOT, ManifestError, list_ids, load_by_id, with_prefix
from .state import DeployState, ci_mask, default_path

if TYPE_CHECKING:
    from collections.abc import Callable

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_KNOWN_LIMITATION = 3

PROFILES_PATH = Path(__file__).with_name("hub_profiles.yaml")
HUB_DIR = REPO_ROOT / "demo-hub"
RAYFIN_DIR = HUB_DIR / "rayfin"
RAYFIN_TEMPLATE = RAYFIN_DIR / "rayfin.template.yml"
RAYFIN_YML = RAYFIN_DIR / "rayfin.yml"
RAYFIN_ENV = RAYFIN_DIR / ".env"

CMS_WORKSPACE = "CMS Medicare Part D Demo"
CMS_MODEL = "cms_semantic_model"
OPENFDA_WORKSPACE = "openFDA Drug Adverse Events"
VA_USECASE = "va-disability-claims-backlog"
DEFAULT_HUB_NAME = "Fabric Demo Hub"
SP_SETTING = (
    "Service principals can create workspaces, connections, and deployment pipelines"
)
AUTH_REFUSAL = re.compile(
    r"\b401\b|\b403\b|unauthori[sz]ed|forbidden|service principal", re.IGNORECASE
)
# connector name -> (env var for workspace id, env var for model id)
CONNECTOR_VARS = {
    "cms": ("CMS_WORKSPACE_ID", "CMS_MODEL_ID"),
    "va": ("VA_WORKSPACE_ID", "VA_MODEL_ID"),
}


class PreflightError(RuntimeError):
    """A preflight check failed; the message is safe to print."""


# ------------------------------------------------------------------ profiles
def _in_hub(uc_id: str) -> bool:
    """False only for a manifest that says ``hub: false`` (unknown ids stay in)."""
    try:
        return load_by_id(uc_id).hub
    except ManifestError:
        return True


def load_profile(name: str) -> dict[str, Any]:
    profiles = yaml.safe_load(PROFILES_PATH.read_text(encoding="utf-8"))
    if name not in profiles:
        raise PreflightError(f"unknown profile '{name}' (known: {sorted(profiles)})")
    raw = profiles[name]
    from .extras.jumpstarts import JUMPSTART_ALLOW_LIST

    if raw["usecases"] == "all":
        usecases = [i for i in list_ids() if _in_hub(i)]
    else:
        usecases = list(raw["usecases"])
        hidden = [i for i in usecases if not _in_hub(i)]
        if hidden:
            raise PreflightError(
                f"profile '{name}' lists use case(s) marked hub: false: {hidden}"
            )
    js = (
        list(JUMPSTART_ALLOW_LIST)
        if raw["jumpstarts"] == "all"
        else list(raw["jumpstarts"])
    )
    return {
        "usecases": usecases,
        "extras": list(raw.get("extras", [])),
        "jumpstarts": js,
    }


def hub_workspace_name(prefix: str, override: str | None) -> str:
    return override or (f"{prefix}Hub" if prefix.strip() else DEFAULT_HUB_NAME)


def build_plan(args: Any, profile: dict[str, Any]) -> list[str]:
    from .extras.jumpstarts import workspace_name

    prefix = args.prefix
    plan = [f"profile: {args.profile}", f"capacity: {args.capacity_id} (never scaled)"]
    for uid in profile["usecases"]:
        ws = with_prefix(load_by_id(uid), prefix).workspace_name
        plan.append(f"use case: {uid} -> workspace '{ws}'")
    if "cms" in profile["extras"]:
        plan.append(f"extra: cms (lakehouse) -> workspace '{prefix}{CMS_WORKSPACE}'")
    if args.with_ == "openfda":
        plan.append(
            "extra: openfda (long-running, opt-in) -> workspace "
            f"'{prefix}{OPENFDA_WORKSPACE}'"
        )
    for j in profile["jumpstarts"]:
        plan.append(f"jumpstart: {j} -> workspace '{workspace_name(j, prefix)}'")
    plan.append(
        f"hub workspace: '{hub_workspace_name(prefix, args.hub_workspace)}' (kind hub)"
    )
    plan.append("catalog: demo-hub/src/data/demo-catalog.json (from state)")
    plan.append("connectors: cms, va (rendered only when their model is deployed)")
    if args.no_publish:
        plan.append("publish: skipped (--no-publish)")
    else:
        plan.append(
            "publish: npm ci; npm run build:fabric; "
            "npx rayfin up --workspace-id <hub> --yes --json"
        )
    return plan


# ----------------------------------------------------------------- preflight
def token_claims(tok: str) -> dict[str, Any]:
    payload = tok.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return dict(json.loads(base64.urlsafe_b64decode(payload)))


def is_service_principal(tok: str) -> bool:
    """App-only token: ``idtyp == "app"``, or no ``upn``/``unique_name`` claim."""
    claims = token_claims(tok)
    if claims.get("idtyp") == "app":
        return True
    return not (claims.get("upn") or claims.get("unique_name"))


def _run(
    cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    exe = shutil.which(cmd[0]) or cmd[0]
    return subprocess.run(
        [exe, *cmd[1:]],
        capture_output=True,
        text=True,
        # npm/rayfin print UTF-8; the Windows default (cp1252) crashes the reader thread.
        encoding="utf-8",
        errors="replace",
        cwd=cwd,
        env=env,
        check=False,
    )


def preflight(args: Any, hub_name: str) -> bool:
    """Run every check; return whether the identity is a service principal."""
    try:
        tok = f.token()
    except Exception as exc:
        raise PreflightError(
            f"Azure CLI is not signed in or no Fabric token ({type(exc).__name__}); "
            "run `az login`"
        ) from exc
    try:
        sp = is_service_principal(tok)
        ci_mask(str(token_claims(tok).get("tid") or ""))
    except Exception as exc:
        raise PreflightError("Fabric token is not a readable JWT") from exc
    ci_mask(args.capacity_id)
    status, _, res = f.call("GET", "capacities")
    if status != 200:
        raise PreflightError(f"capacity list failed: HTTP {status}")
    listed = {str(c.get("id", "")).lower() for c in res.get("value", [])}
    if args.capacity_id.lower() not in listed:
        raise PreflightError("capacity not found or not visible to this identity")
    if sp and not f.find_workspace(hub_name):
        pstatus, _, _ = f.call("POST", "workspaces", {"displayName": hub_name})
        if pstatus in (401, 403):
            raise PreflightError(
                f"service principal cannot create workspaces (HTTP {pstatus}); "
                f'enable the tenant setting "{SP_SETTING}" for it'
            )
    if not os.environ.get("FABRIC_POC_HASH_SALT"):
        raise PreflightError("set environment variable FABRIC_POC_HASH_SALT")
    if not args.no_publish:
        _check_node()
    return sp


def _check_node() -> None:
    node = _run(["node", "--version"])
    m = (
        re.match(r"v(\d+)", (node.stdout or "").strip())
        if node.returncode == 0
        else None
    )
    if not m or int(m.group(1)) < 22:
        raise PreflightError(
            "Node 22+ is required to publish (use --no-publish to skip)"
        )
    if not shutil.which("npx"):
        raise PreflightError("npx not found on PATH")
    # rayfin is a demo-hub devDependency: before `npm ci` it cannot be probed.
    if (HUB_DIR / "node_modules" / ".bin").is_dir():
        r = _run(["npx", "--no-install", "rayfin", "--version"], cwd=HUB_DIR)
        if r.returncode != 0:
            raise PreflightError(
                "`npx rayfin --version` failed; run `npm ci` in demo-hub"
            )


# ---------------------------------------------------------------- connectors
def _find_model(
    state: DeployState, name: str, ws_pred: Callable[[dict[str, Any]], bool]
) -> tuple[str, str] | None:
    for _ws_name, rec in sorted(state.workspaces.items()):
        if not ws_pred(rec):
            continue
        for it in rec.get("items", []):
            if it["type"] == "SemanticModel" and it["name"] == name:
                return str(rec["id"]), str(it["id"])
    return None


def connector_values(state: DeployState) -> dict[str, dict[str, str]]:
    """``{connector: {ENV_VAR: value}}`` for connectors whose model is in state."""
    found = {
        "cms": _find_model(
            state,
            CMS_MODEL,
            lambda r: str(r.get("source", "")).startswith("extras.cms"),
        ),
        "va": _find_model(
            state,
            f"{VA_USECASE}_model",
            lambda r: r.get("source") == f"usecase:{VA_USECASE}",
        ),
    }
    return {
        name: dict(zip(CONNECTOR_VARS[name], pair, strict=True))
        for name, pair in found.items()
        if pair
    }


def render_rayfin(template: str, values: dict[str, dict[str, str]]) -> str:
    """Keep only connector blocks whose model is deployed; substitute ``${VAR}``."""
    lines = template.splitlines()
    idx = next((i for i, ln in enumerate(lines) if ln.startswith("connectors:")), None)
    if idx is None:
        return template
    head, body = lines[: idx + 1], lines[idx + 1 :]
    blocks: list[tuple[str, list[str]]] = []
    for ln in body:
        m = re.match(r"  - name:\s*(\S+)", ln)
        if m:
            # comment lines directly above a block belong to it, not the previous one
            moved: list[str] = []
            if blocks:
                prev = blocks[-1][1]
                while prev and prev[-1].lstrip().startswith("#"):
                    moved.insert(0, prev.pop())
            blocks.append((m.group(1), [*moved, ln]))
        elif blocks:
            blocks[-1][1].append(ln)
    kept = [b for name, b in blocks if name in values]
    flat = {k: v for vals in values.values() for k, v in vals.items()}
    if not kept:
        head[-1] = "connectors: []"
    out = "\n".join(head + [ln for b in kept for ln in b]) + "\n"
    out = out.replace("${...}", "env placeholders")  # header comment, not a variable
    out = re.sub(r"\$\{([A-Z0-9_]+)\}", lambda m: flat[m.group(1)], out)
    if "${" in out:
        raise RuntimeError("rendered rayfin.yml has an unresolved variable")
    return out


def write_rayfin_config(
    state: DeployState,
    template: Path = RAYFIN_TEMPLATE,
    out_yml: Path = RAYFIN_YML,
    out_env: Path = RAYFIN_ENV,
) -> list[str]:
    """Render ``rayfin.yml`` and ``rayfin/.env``; return the connectors kept."""
    values = connector_values(state)
    out_yml.parent.mkdir(parents=True, exist_ok=True)
    out_yml.write_text(
        render_rayfin(template.read_text(encoding="utf-8"), values), encoding="utf-8"
    )
    managed = {k: v for vals in values.values() for k, v in vals.items()}
    keep: list[str] = []
    if out_env.is_file():
        all_managed = {k for pair in CONNECTOR_VARS.values() for k in pair}
        keep = [
            ln
            for ln in out_env.read_text(encoding="utf-8").splitlines()
            if ln.split("=", 1)[0].strip() not in all_managed
        ]
    lines = [*keep, *(f"{k}={v}" for k, v in managed.items())]
    out_env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sorted(values)


# ------------------------------------------------------------------- publish
def parse_rayfin_json(stdout: str) -> dict[str, Any] | None:
    """The JSON document in rayfin's stdout (whole text, from first ``{``, or a line)."""
    text = stdout.strip()
    cands = [text]
    if "{" in text:
        cands.append(text[text.find("{") :])
    cands += [ln for ln in reversed(text.splitlines()) if ln.lstrip().startswith("{")]
    for cand in cands:
        try:
            doc = json.loads(cand)
        except ValueError:
            continue
        if isinstance(doc, dict):
            return doc
    return None


def publish(
    state: DeployState, hub_ws_id: str, *, non_interactive: bool, sp: bool, prefix: str
) -> int:
    for cmd in (["npm", "ci"], ["npm", "run", "build:fabric"]):
        print(f"publish: {' '.join(cmd)}")
        r = _run(cmd, cwd=HUB_DIR)
        if r.returncode != 0:
            tail = (r.stderr or r.stdout or "")[-1500:]
            print(f"error: `{' '.join(cmd)}` failed:\n{tail}", file=sys.stderr)
            return EXIT_FAILED
    env = dict(os.environ)
    if non_interactive:
        env["RAYFIN_TOKEN"] = f.token()
        env["RAYFIN_ENCRYPTION_FALLBACK_ENABLED"] = "true"
    print("publish: npx rayfin up (hub workspace)")
    r = _run(
        ["npx", "rayfin", "up", "--workspace-id", hub_ws_id, "--yes", "--json"],
        cwd=HUB_DIR,
        env=env,
    )
    doc = parse_rayfin_json(r.stdout or "")
    dep = (doc or {}).get("deployment") or {}
    url = dep.get("hostingUrl")
    if r.returncode == 0 and url:
        item_id = str(dep.get("itemId") or dep.get("appId") or dep.get("id") or "")
        state.record_app(str(url), item_id, hub_ws_id)
        state.save()
        print(f"hub published: {url}")
        return EXIT_OK
    text = " ".join(
        [
            str((doc or {}).get("error", "")),
            r.stderr or "",
            "" if doc else r.stdout or "",
        ]
    )
    if sp and AUTH_REFUSAL.search(text):
        print("known-limitation: Rayfin refused the service-principal publish (auth).")
        print("Publish as a user instead:")
        print("  npx rayfin login")
        print(
            '  (cd demo-hub && npx rayfin up --workspace-id "$(python -m '
            f"scripts.demo_deploy hub status --prefix '{prefix}' --hub-id)\" --yes)"
        )
        return EXIT_KNOWN_LIMITATION
    print(
        f"error: rayfin up failed: {text.strip()[-800:] or 'no output'}",
        file=sys.stderr,
    )
    return EXIT_FAILED


# ------------------------------------------------------------------------ up
def run_up(
    args: Any,
    *,
    deploy_fn: Callable[..., int],
    lock_fn: Callable[[str], Any],
    collisions_fn: Callable[[str], bool],
    input_fn: Callable[[str], str] = input,
) -> int:
    prefix = args.prefix
    try:
        profile = load_profile(args.profile)
        for uid in profile["usecases"]:
            load_by_id(uid)
    except PreflightError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    openfda = args.with_ == "openfda"
    if openfda:
        from .extras.openfda import LONG_RUNNING_WARNING

        print(LONG_RUNNING_WARNING)
        if not args.yes:
            if args.non_interactive:
                print(
                    "error: --with openfda needs --yes in --non-interactive mode",
                    file=sys.stderr,
                )
                return EXIT_USAGE
            if input_fn("Type 'openfda' to confirm: ").strip().lower() != "openfda":
                print("error: openFDA not confirmed", file=sys.stderr)
                return EXIT_USAGE
    hub_name = hub_workspace_name(prefix, args.hub_workspace)
    if args.dry_run:
        print("DRY RUN - no Azure, subprocess or file writes will be made")
        for i, step in enumerate(build_plan(args, profile), 1):
            print(f"{i:2d}. {step}")
        return EXIT_OK
    if collisions_fn(prefix):
        return EXIT_USAGE
    try:
        sp = preflight(args, hub_name)
    except PreflightError as exc:
        print(f"preflight failed: {exc}", file=sys.stderr)
        return EXIT_FAILED
    print(f"preflight ok (identity: {'service principal' if sp else 'user'})")

    os.environ["DEMO_CAPACITY_ID"] = args.capacity_id
    state = DeployState.load(args.state or default_path(prefix))
    state.prefix = prefix
    failures: list[str] = []
    with lock_fn("hub-up"):
        for uid in profile["usecases"]:
            uc = with_prefix(load_by_id(uid), prefix)
            print(f"== use case {uid}")
            try:
                rc = deploy_fn(uc, False, state)
            except Exception as exc:
                print(
                    f"  failed: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr
                )
                rc = EXIT_FAILED
            if rc != 0:
                failures.append(uid)
            state.save()
        extra_failures, cms_run = _run_extras(args, profile, state, sp, openfda)
        failures += extra_failures
        hub_id = f.ensure_workspace(hub_name, args.capacity_id)
        state.record_workspace(
            hub_name, hub_id, "hub", "hub", description="Fabric Demo Hub app host"
        )
        state.save()
    write_catalog(state)
    print(f"connectors: {', '.join(write_rayfin_config(state)) or 'none'}")
    rc = EXIT_OK
    if not args.no_publish:
        rc = publish(
            state, hub_id, non_interactive=args.non_interactive, sp=sp, prefix=prefix
        )
    # After publishing, so a slow CMS data load never holds back the hub itself.
    if cms_run and not _finish_cms(*cms_run):
        failures.append("cms data")
    if failures:
        print(
            f"warning: {len(failures)} deploy step(s) failed: {', '.join(failures)}",
            file=sys.stderr,
        )
    # A failed deploy step outranks the publish outcome: otherwise a known-limitation
    # publish (exit 3, a green CI job) would hide demos that never deployed.
    if failures:
        return EXIT_FAILED
    return rc


def _finish_cms(ws_id: str, job: str) -> bool:
    from .extras import cms

    print(
        "== cms data: waiting for cms_pipeline "
        f"(about 30 min, at most {cms.DATA_TIMEOUT_S // 60})",
        flush=True,
    )
    try:
        cms.finish_cms_data(ws_id, job)
    except Exception as exc:
        print(f"  failed: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return False
    return True


def _run_extras(
    args: Any, profile: dict[str, Any], state: DeployState, sp: bool, openfda: bool
) -> tuple[list[str], tuple[str, str] | None]:
    """Deploy the extras; return failed labels and the started CMS (workspace, job)."""
    from .extras import cms, jumpstarts
    from .extras import openfda as fda

    prefix = args.prefix
    failed: list[str] = []
    cms_run: tuple[str, str] | None = None

    def one(
        label: str, fn: Callable[..., Any], name: str, **kw: Any
    ) -> tuple[str, dict[str, Any]] | None:
        print(f"== extra {label}")
        done = None
        try:
            ws = f.ensure_workspace(f"{prefix}{name}", args.capacity_id)
            done = ws, fn(ws, f"{prefix}{name}", state, is_service_principal=sp, **kw)
        except Exception as exc:
            print(f"  failed: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
            failed.append(label)
        state.save()
        return done

    if "cms" in profile["extras"]:
        done = one("cms", cms.deploy_cms, CMS_WORKSPACE, variant="lakehouse")
        job = done[1].get("jobs", {}).get(cms.PL_LAKEHOUSE) if done else None
        if done and job:
            cms_run = done[0], job
    if openfda:
        one("openfda", fda.deploy_openfda, OPENFDA_WORKSPACE, confirm_long_running=True)
    if profile["jumpstarts"]:
        print("== extra jumpstarts")
        res = jumpstarts.install_jumpstarts(
            args.capacity_id,
            state,
            prefix=prefix,
            ids=profile["jumpstarts"],
            is_service_principal=sp,
        )
        for lid, r in res.items():
            print(f"  {lid}: {r['status']}")
            if r["status"] == "failed":
                failed.append(f"jumpstart:{lid}")
        state.save()
    return failed, cms_run


# ---------------------------------------------------------------- down/status
def _prefix_entries(state: DeployState, prefix: str) -> dict[str, dict[str, Any]]:
    return {n: r for n, r in state.workspaces.items() if n.startswith(prefix)}


def run_down(args: Any, input_fn: Callable[[str], str] = input) -> int:
    """Delete only state-recorded workspaces whose names start with the prefix."""
    if not args.prefix.strip():
        print("error: hub down refuses an empty prefix", file=sys.stderr)
        return EXIT_USAGE
    state = DeployState.load(args.state or default_path(args.prefix))
    targets = _prefix_entries(state, args.prefix)
    if not targets:
        print("nothing to delete: no workspace in state matches the prefix")
        return EXIT_OK
    print("workspaces to delete:")
    for n in sorted(targets):
        print(f"  - {n}")
    if (
        not args.yes
        and input_fn("Type 'delete' to confirm: ").strip().lower() != "delete"
    ):
        print("aborted")
        return EXIT_USAGE
    bad = 0
    for n, rec in sorted(targets.items()):
        status, _, _ = f.call("DELETE", f"workspaces/{rec['id']}")
        if status in (200, 202, 204, 404):
            state.data["workspaces"].pop(n, None)
            print(f"  deleted: {n}" if status != 404 else f"  already gone: {n}")
        else:
            bad += 1
            print(f"  FAILED (HTTP {status}): {n}", file=sys.stderr)
    if not _prefix_entries(state, args.prefix):
        state.data["app"] = None
    state.save()
    return EXIT_FAILED if bad else EXIT_OK


def _cms_pipeline_state(rec: dict[str, Any]) -> str:
    """Status of the newest ``cms_pipeline`` run in a recorded CMS workspace."""
    from .extras import cms

    for it in rec.get("items", []):
        if it["type"] == "DataPipeline" and it["name"] == cms.PL_LAKEHOUSE:
            status, _, res = f.call(
                "GET", f"workspaces/{rec['id']}/items/{it['id']}/jobs/instances"
            )
            if status != 200:
                return f"unknown (HTTP {status})"
            runs = res.get("value", [])
            if not runs:
                return "no runs"
            newest = max(runs, key=lambda r: str(r.get("startTimeUtc") or ""))
            return str(newest.get("status"))
    return "not deployed"


def run_status(args: Any) -> int:
    state = DeployState.load(args.state or default_path(args.prefix))
    entries = _prefix_entries(state, args.prefix) if args.prefix else state.workspaces
    if args.hub_id:
        hubs = [r["id"] for _, r in sorted(entries.items()) if r.get("kind") == "hub"]
        if not hubs:
            print("error: no hub workspace in state", file=sys.stderr)
            return EXIT_FAILED
        print(hubs[0])
        return EXIT_OK
    for n, rec in sorted(entries.items()):
        status, _, _ = f.call("GET", f"workspaces/{rec['id']}")
        print(f"{'present' if status == 200 else 'missing':<8} {rec['kind']:<9} {n}")
        if status == 200 and rec.get("source") == "extras.cms.lakehouse":
            print(f"{'':<18} cms_pipeline: {_cms_pipeline_state(rec)}")
    app = state.data.get("app")
    print(f"hub app: {app['hosting_url']}" if app else "hub app: not published")
    return EXIT_OK
