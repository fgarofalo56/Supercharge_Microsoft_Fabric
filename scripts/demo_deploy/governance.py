"""Governance for deployed demos: tags, descriptions, OneLake roles, label, endorsement.

``plan`` (the default) prints every intended call and makes none: no network, no
``az`` token call. ``apply`` is the only mutating path. It reads the current state,
writes a snapshot to a gitignored folder, applies each step, reads everything back
and exits non-zero when anything failed or did not match. ``restore`` puts tags,
descriptions and this tool's OneLake roles back to a snapshot.

Safety rules, in one place:

* The OneLake roles PUT replaces the whole role set, so every page of the current
  roles is read first and merged. A role this tool did not create is never changed
  or removed. If the read fails there is no PUT.
* Roles this tool creates are named ``DdGov<fingerprint><Name>``: a reserved prefix
  plus a fingerprint of the use-case id. Role names are alphanumeric only, so the
  marker lives in the name. A name is treated as ours only when the fingerprint
  matches AND an earlier snapshot for the same workspace and use case shows the
  name did not exist before our first write. Any other role with a planned name is
  a clash and is an error (it is never taken over).
* A preserved ``DefaultReader`` role can still expose restricted tables. The plan
  says so; this tool does not touch it.
* The sensitivity label GUID and tag ids are tenant-specific. They come from
  untracked ``temp/governance.local.yaml`` or environment variables and are never
  printed or committed.
* Sensitivity labels are read back with Get Item (``sensitivityLabel.id``). An item
  that already carries a different label is left unchanged and listed; this tool
  never replaces a label. Each item's prior label id is recorded in the snapshot.
* For ``public_shareable: true`` the model exposure scanner is a pre-share gate.
  It fails closed: a failing scan, or a scanner that cannot be loaded, is an error.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from . import agent as agent_mod
from . import fabric as f
from . import model as model_mod
from . import report
from .manifest import (
    MAX_TAGS,
    REPO_ROOT,
    ManifestError,
    RoleSpec,
    UseCase,
    check_tags,
    normalize_label,
    parse_endorsement,
    parse_label,
    split_column,
)
from .state import STATE_DIR, ci_mask

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_NOT_APPLIED = 3  # applied, but a step needs an operator input that is missing

DEFAULTS_PATH = Path(__file__).with_name("governance_defaults.yaml")
LOCAL_PATH = REPO_ROOT / "temp" / "governance.local.yaml"
SNAPSHOT_DIR = STATE_DIR / "governance"
SCANNER_PATH = (
    REPO_ROOT
    / "scripts"
    / "demos"
    / "fabric-capability-refresh"
    / "operations"
    / "safe-public-sharing"
    / "exposure_scanner.py"
)
ENV_LABEL_IDS = "DEMO_GOVERNANCE_LABEL_IDS"
ENV_TAG_IDS = "DEMO_GOVERNANCE_TAG_IDS"  # JSON object {"tag name": "tag id"}

# Endorsement (promote or certify) has no supported API; decided 2026-12-17.
# Read 2026-12-17:
#   https://learn.microsoft.com/rest/api/fabric/core/items/update-item
#     (the Items - Update Item request body has only displayName and description)
#   https://learn.microsoft.com/fabric/fundamentals/endorsement-promote-certify
#     (documents portal steps only)
# Revisit if either page gains an endorsement field or operation.
ENDORSEMENT_ARTICLE = (
    "https://learn.microsoft.com/fabric/fundamentals/endorsement-promote-certify"
)
ENDORSEMENT_REASON = (
    "no supported API sets endorsement, the Items update call has only name and "
    f"description; steps: {ENDORSEMENT_ARTICLE}"
)

MAX_DESCRIPTION = 256
ROLE_PREFIX = "DdGov"
GOLD_LAKEHOUSE = "lh_gold"
READER_ROLE = "Reader"
MAX_PAGES = 1000
MAX_ATTEMPTS = 5
ITEM_PATH = "workspaces/<workspace-id>/items"
_sleep = time.sleep


class GovernanceError(RuntimeError):
    """A governance step cannot proceed; the message is safe to print."""


# ----------------------------------------------------------------------- config
@dataclass
class GovernanceConfig:
    """A complete, resolved governance configuration for one use case."""

    use_case: str
    tags: list[str]
    label: str
    endorsement: str
    public_shareable: bool = False
    restricted_tables: list[str] = field(default_factory=list)
    restricted_columns: dict[str, list[str]] = field(default_factory=dict)
    roles: list[RoleSpec] = field(default_factory=list)
    lakehouse_label: str | None = None
    default_tags: list[str] = field(default_factory=list)  # central `defaults:` only

    @property
    def holds_restricted(self) -> bool:
        """The gold lakehouse holds data the aggregate-only model does not."""
        return bool(self.restricted_tables or self.restricted_columns)

    def item_label(self, target: Target) -> str | None:
        """The label for one item; ``None`` = this tool does not label it."""
        if target.type == "Lakehouse" and self.holds_restricted:
            return self.lakehouse_label
        return self.label

    def item_tags(self, target: Target) -> list[str]:
        """Tags for one item: a restricted lakehouse only gets the central defaults."""
        if target.type == "Lakehouse" and self.holds_restricted:
            return [t for t in self.tags if t in self.default_tags]
        return list(self.tags)


def _load_defaults(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not isinstance(data.get("defaults"), dict):
        raise ManifestError(f"{path.name}: needs a top-level 'defaults' mapping")
    extra = set(data) - {"defaults", "overrides"}
    if extra:
        raise ManifestError(f"{path.name}: unknown keys {sorted(extra)}")
    return data


def _check_layer(layer: Any, where: str) -> dict[str, Any]:
    if not isinstance(layer, dict):
        raise ManifestError(f"{where}: must be a mapping")
    extra = set(layer) - {"tags", "label", "endorsement"}
    if extra:
        raise ManifestError(
            f"{where}: unknown keys {sorted(extra)} (only tags, label and "
            "endorsement may be set centrally)"
        )
    return layer


def resolve(uc: UseCase, defaults_path: Path = DEFAULTS_PATH) -> GovernanceConfig:
    """defaults < per-id override < the manifest's own block; tags are unioned."""
    data = _load_defaults(defaults_path)
    layers = [_check_layer(data["defaults"], "defaults")]
    overrides = data.get("overrides") or {}
    if uc.id in overrides:
        layers.append(_check_layer(overrides[uc.id], f"overrides.{uc.id}"))
    own = uc.governance
    if own is not None:
        layers.append(
            {
                k: v
                for k, v in (
                    ("tags", own.tags),
                    ("label", own.label),
                    ("endorsement", own.endorsement),
                )
                if v is not None
            }
        )
    tags: list[str] = []
    label: Any = None
    endorsement: Any = None
    for layer in layers:
        tags += list(layer.get("tags") or [])
        label = layer.get("label", label)
        endorsement = layer.get("endorsement", endorsement)
    tags = list(dict.fromkeys(tags))
    where = f"governance[{uc.id}]"
    if len(tags) > MAX_TAGS:
        raise ManifestError(
            f"{where}: defaults plus own tags make {len(tags)} tags (limit {MAX_TAGS})"
        )
    cfg = GovernanceConfig(
        use_case=uc.id,
        tags=check_tags(tags, where),
        label=parse_label(label, where),
        endorsement=parse_endorsement(endorsement, where),
        default_tags=list(
            dict.fromkeys(check_tags(list(data["defaults"].get("tags") or []), where))
        ),
    )
    if own is not None:
        cfg.lakehouse_label = own.lakehouse_label
        cfg.public_shareable = own.public_shareable
        cfg.restricted_tables = list(own.restricted_tables)
        cfg.restricted_columns = {k: list(v) for k, v in own.restricted_columns.items()}
        cfg.roles = list(own.roles)
    if (
        cfg.public_shareable
        and cfg.holds_restricted
        and cfg.lakehouse_label is not None
        and cfg.lakehouse_label == cfg.label
    ):
        raise ManifestError(
            f"{where}: lakehouse_label equals label on a public_shareable use case "
            "with restricted data; the lakehouse must not carry the public label"
        )
    return cfg


def effective_roles(uc: UseCase, cfg: GovernanceConfig) -> list[RoleSpec]:
    """Explicit roles, plus a ``Reader`` role built from the restricted lists.

    The reader role is an allow-list: it reads every model table that is not
    restricted, with restricted columns left out. A restricted table that is not
    listed is therefore unreadable through this role.
    """
    roles = list(cfg.roles)
    if (cfg.restricted_tables or cfg.restricted_columns) and not any(
        r.name == READER_ROLE for r in roles
    ):
        allowed = [t for t in uc.gold_tables if t not in cfg.restricted_tables]
        hidden = {t: list(c) for t, c in cfg.restricted_columns.items() if t in allowed}
        roles.append(RoleSpec(READER_ROLE, allowed, hidden))
    return roles


# ------------------------------------------------------------ operator-only inputs
@dataclass
class LocalConfig:
    """Tenant-specific ids, from untracked ``temp/governance.local.yaml`` or env."""

    label_ids: dict[str, str] = field(default_factory=dict)
    tag_ids: dict[str, str] = field(default_factory=dict)
    members: list[dict[str, str]] = field(default_factory=list)

    def label_id(self, label: str) -> str | None:
        """Id configured for exactly this label; never another label's id."""
        want = normalize_label(label)
        return next(
            (v for k, v in self.label_ids.items() if v and normalize_label(k) == want),
            None,
        )


def _env_ids(name: str) -> dict[str, str]:
    """A JSON object of name -> id from an environment variable ({} when unset)."""
    raw = os.environ.get(name)
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except ValueError as exc:
        raise GovernanceError(f"{name} is not valid JSON") from exc
    if not isinstance(parsed, dict):
        raise GovernanceError(f"{name} must be a JSON object")
    return {str(k): str(v) for k, v in parsed.items()}


def load_local(path: Path = LOCAL_PATH) -> LocalConfig:
    local = LocalConfig()
    if path.is_file():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        local.label_ids = {
            str(k): str(v) for k, v in (data.get("label_ids") or {}).items()
        }
        local.tag_ids = {str(k): str(v) for k, v in (data.get("tag_ids") or {}).items()}
        local.members = [dict(m) for m in data.get("members") or []]
    local.tag_ids.update(_env_ids(ENV_TAG_IDS))
    local.label_ids.update(_env_ids(ENV_LABEL_IDS))
    for value in [*local.label_ids.values(), *local.tag_ids.values()]:
        ci_mask(value)
    return local


# ------------------------------------------------------------------------ targets
@dataclass
class Target:
    name: str
    type: str
    description: str


def fit(text: str, limit: int = MAX_DESCRIPTION) -> str:
    """Trim to ``limit`` characters on a word boundary, ending with a period."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:.")
    return cut + "."


def targets(uc: UseCase) -> list[Target]:
    """The use-case items that carry a description, tags and a label."""
    about = f"{uc.title}. {uc.description.strip()}".strip()
    return [
        Target(
            model_mod.model_name(uc),
            "SemanticModel",
            fit(f"Semantic model: {about} All data is synthetic."),
        ),
        Target(
            report.report_name(uc),
            "Report",
            fit(f"Interactive report: {about} All data is synthetic."),
        ),
        Target(
            agent_mod.agent_name(uc),
            "DataAgent",
            fit(
                f"Data agent: ask plain-language questions about {uc.title}. "
                "Answers come from gold tables. All data is synthetic."
            ),
        ),
        Target(
            GOLD_LAKEHOUSE,
            "Lakehouse",
            fit(f"Gold tables for {uc.title}. All data is synthetic."),
        ),
    ]


# ------------------------------------------------------------------ role helpers
def fingerprint(uc_id: str) -> str:
    return hashlib.sha256(uc_id.encode("utf-8")).hexdigest()[:6]


def _pascal(text: str) -> str:
    return "".join(p[:1].upper() + p[1:] for p in re.split(r"[^A-Za-z0-9]+", text) if p)


def role_name(uc_id: str, logical: str) -> str:
    """OneLake role names are alphanumeric, start with a letter, max 128 chars."""
    return f"{ROLE_PREFIX}{fingerprint(uc_id)}{_pascal(logical)}"[:128]


def has_our_marker(name: str, uc_id: str) -> bool:
    return name.startswith(ROLE_PREFIX + fingerprint(uc_id))


def build_role(
    uc_id: str,
    spec: RoleSpec,
    columns: model_mod.Columns,
    members: list[dict[str, str]],
) -> dict[str, Any]:
    """One OneLake role: Read on ``spec.tables``; hidden columns left out (allow-list)."""
    cols: list[dict[str, Any]] = []
    for table, hidden in spec.hidden_columns.items():
        if table not in spec.tables:
            continue
        live = [c for c, _ in columns.get(table, [])]
        if not live:
            raise GovernanceError(
                f"role {spec.name}: no live columns known for '{table}'; "
                "cannot build the column allow-list"
            )
        keep = [c for c in live if c not in hidden]
        cols.append(
            {
                "tablePath": f"/Tables/{table}",
                "columnNames": keep,
                "columnEffect": "Permit",
                "columnAction": ["Read"],
            }
        )
    rule: dict[str, Any] = {
        "effect": "Permit",
        "permission": [
            {
                "attributeName": "Path",
                "attributeValueIncludedIn": [f"/Tables/{t}" for t in spec.tables],
            },
            {"attributeName": "Action", "attributeValueIncludedIn": ["Read"]},
        ],
    }
    if cols:
        rule["constraints"] = {"columns": cols}
    return {
        "name": role_name(uc_id, spec.name),
        "decisionRules": [rule],
        "members": {"microsoftEntraMembers": members},
    }


def _canon(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _canon(obj[k]) for k in sorted(obj)}
    if isinstance(obj, list):
        items = [_canon(i) for i in obj]
        return sorted(items, key=lambda i: json.dumps(i, sort_keys=True))
    return obj


def _members(role: dict[str, Any]) -> list[tuple[str, str]]:
    block = role.get("members") or {}
    found = block.get("microsoftEntraMembers") or []
    return sorted((str(m.get("objectId")), str(m.get("tenantId"))) for m in found)


def role_signature(role: dict[str, Any]) -> str:
    """Comparable form of a role: name, rules and Entra members only."""
    return json.dumps(
        [role.get("name"), _canon(role.get("decisionRules") or []), _members(role)],
        sort_keys=True,
    )


def _strip(role: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in role.items() if k not in ("id", "eTag")}


def merge_roles(
    live: list[dict[str, Any]], desired: list[dict[str, Any]], owned: set[str]
) -> list[dict[str, Any]]:
    """Every live role we do not own, untouched, plus the desired roles."""
    names = {d["name"] for d in desired}
    kept = [_strip(r) for r in live if r.get("name") not in owned | names]
    return [*kept, *desired]


def precheck_skippable(status: int, res: Any) -> bool:
    """Whether a non-200 reply to ``PUT ...?dryRun=true`` means "no such parameter".

    Only a reply that says the route/parameter is not supported skips the
    pre-check: 404, 405, 501, or a 400 whose text names ``dryRun`` as unsupported
    or unknown. Every other 4xx (a real validation error about the roles) and every
    5xx is a failure, never a skip.
    """
    if status in (404, 405, 501):
        return True
    if status == 400:
        text = json.dumps(res).lower() if not isinstance(res, str) else res.lower()
        return "dryrun" in text and any(
            w in text
            for w in ("not supported", "unsupported", "unknown", "unrecognized")
        )
    return False


# ----------------------------------------------------------------------- HTTP
def _header(headers: dict[str, str], name: str) -> str | None:
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


def _call(
    method: str, path: str, body: dict[str, Any] | None = None
) -> tuple[int, dict[str, str], Any]:
    """``fabric.call`` plus bounded 429 back-off and 202 long-running-op following."""
    status, headers, res = 0, {}, {}  # type: ignore[var-annotated]
    for attempt in range(MAX_ATTEMPTS):
        status, headers, res = f.call(method, path, body)
        if status != 429 or attempt == MAX_ATTEMPTS - 1:
            break
        wait = _header(headers, "Retry-After") or ""
        _sleep(min(int(wait) if wait.isdigit() else 2**attempt, 60))
    if status == 202:
        location = _header(headers, "Location")
        if location:
            return 200, headers, f.poll_lro(location, f"{method} {path.split('?')[0]}")
    return status, headers, res


def _items(ws: str) -> list[dict[str, Any]]:
    """Every item in the workspace (all pages, with 429 back-off)."""
    out: list[dict[str, Any]] = []
    token, seen = "", set()
    for _ in range(MAX_PAGES):
        suffix = f"?continuationToken={urllib.parse.quote(token)}" if token else ""
        status, _, res = _call("GET", f"workspaces/{ws}/items{suffix}")
        if status != 200 or not isinstance(res, dict):
            raise GovernanceError(f"listing workspace items failed (HTTP {status})")
        out += [i for i in res.get("value", []) if isinstance(i, dict)]
        token = str(res.get("continuationToken") or "")
        if not token:
            return out
        if token in seen:
            raise GovernanceError("listing items: repeated continuation token")
        seen.add(token)
    raise GovernanceError("listing items: too many pages")


def list_roles(ws: str, lh: str) -> tuple[list[dict[str, Any]], str | None]:
    """Every page of the lakehouse's OneLake roles, plus the ETag if one is returned."""
    base = f"workspaces/{ws}/items/{lh}/dataAccessRoles"
    roles: list[dict[str, Any]] = []
    token, etag, seen = "", None, set()
    for _ in range(MAX_PAGES):
        suffix = f"?continuationToken={urllib.parse.quote(token)}" if token else ""
        status, headers, res = _call("GET", base + suffix)
        if status != 200 or not isinstance(res, dict):
            raise GovernanceError(f"reading OneLake roles failed (HTTP {status})")
        roles += [r for r in res.get("value", []) if isinstance(r, dict)]
        etag = etag or _header(headers, "ETag")
        token = str(res.get("continuationToken") or "")
        if not token:
            return roles, etag
        if token in seen:
            raise GovernanceError("reading OneLake roles: repeated continuation token")
        seen.add(token)
    raise GovernanceError("reading OneLake roles: too many pages")


# ------------------------------------------------------------------- the scanner
@dataclass
class GateResult:
    ok: bool
    scanned: str
    not_seen: str
    findings: list[str] = field(default_factory=list)
    error: str | None = None
    partial: bool = False


def load_scanner(path: Path | None = None) -> Any:
    """Load ``exposure_scanner.py`` by file path (registered in ``sys.modules`` first)."""
    path = path or SCANNER_PATH
    if not path.is_file():
        raise GovernanceError(f"exposure scanner not found at {path.name}")
    name = "exposure_scanner"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise GovernanceError("exposure scanner cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        sys.modules.pop(name, None)
        raise GovernanceError(
            f"exposure scanner failed to load ({type(exc).__name__})"
        ) from exc
    if not callable(getattr(module, "scan", None)):
        sys.modules.pop(name, None)
        raise GovernanceError("exposure scanner has no scan() function")
    return module


def run_scan(
    files: dict[str, str], scanner_path: Path | None = None
) -> tuple[bool, list[str]]:
    """Scan TMDL files. Raises :class:`GovernanceError` when the scanner is unusable."""
    scanner = load_scanner(scanner_path)
    try:
        result = scanner.scan(files)
        ok = bool(result.ok)
        findings = [
            f"{getattr(x, 'table', '?')}.{getattr(x, 'column', '?')} "
            f"[{getattr(x, 'kind', '?')}] {getattr(x, 'detail', '')}".strip()
            for x in result.findings
        ]
    except Exception as exc:
        raise GovernanceError(
            f"exposure scanner failed ({type(exc).__name__})"
        ) from exc
    return ok, findings


def declared_columns(uc: UseCase) -> model_mod.Columns:
    """Columns the manifest itself names, which is all an offline run can know.

    Sources: relationship keys, the ``visual`` hints, ``table.column`` references in
    the report spec, and restricted/hidden columns. The live gold schema is NOT
    known offline, so this is a partial view of the model.
    """
    found: dict[str, dict[str, str]] = {t: {} for t in uc.gold_tables}

    def add(table: str, col: str) -> None:
        if table in found and col:
            found[table].setdefault(col, "varchar")

    for r in uc.relationships:
        add(r.from_table, r.from_column)
        add(r.to_table, r.to_column)
    if uc.visual:
        add(uc.visual.category_table, uc.visual.category_column)
        for ref in uc.visual.table_columns:
            add(*split_column(ref))

    def walk(value: Any) -> None:
        if isinstance(value, str) and "." in value:
            add(*split_column(value))
        elif isinstance(value, list):
            for v in value:
                walk(v)

    if uc.report:
        for page in uc.report.pages:
            for vis in page.visuals:
                for v in vis.params.values():
                    walk(v)
    own = uc.governance
    if own:
        for table, cols in own.restricted_columns.items():
            for c in cols:
                add(table, c)
        for role in own.roles:
            for table, cols in role.hidden_columns.items():
                for c in cols:
                    add(table, c)
    return {t: list(cols.items()) for t, cols in found.items()}


_PLACEHOLDER_ENDPOINT = {
    "connectionString": "<sql-endpoint>",
    "id": "<sql-endpoint-id>",
}


def offline_gate(uc: UseCase, scanner_path: Path | None = None) -> GateResult:
    """Scan the model as far as the manifest allows, without any network call."""
    cols = declared_columns(uc)
    files = model_mod.build_tmdl(uc, _PLACEHOLDER_ENDPOINT, cols, True)
    n_cols = sum(len(c) for c in cols.values())
    bare = [t for t in uc.gold_tables if not cols.get(t)]
    scanned = (
        f"declared model: {len(uc.gold_tables)} tables, {n_cols} columns named by the "
        "manifest (relationships, visual and report references)"
    )
    not_seen = (
        "NOT SEEN: the live gold columns (not knowable offline); "
        + (f"tables with no declared column: {bare}; " if bare else "")
        + "apply and deploy re-scan the real live definition before their first write"
    )
    try:
        ok, findings = run_scan(files, scanner_path)
    except GovernanceError as exc:
        return GateResult(False, scanned, not_seen, error=str(exc), partial=True)
    return GateResult(ok, scanned, not_seen, findings, partial=True)


def live_model(
    ws: str, uc: UseCase
) -> tuple[dict[str, str], model_mod.Columns]:  # pragma: no cover - needs Fabric
    """SQL endpoint and live gold columns (the exact input of ``build_tmdl``)."""
    lh = f.find(ws, GOLD_LAKEHOUSE, "Lakehouse")
    if not lh:
        raise GovernanceError(f"{GOLD_LAKEHOUSE} not found in the workspace")
    sql = f.lakehouse_sql_endpoint(ws, lh)
    cols = model_mod.fetch_columns_sql(
        sql["connectionString"], GOLD_LAKEHOUSE, uc.gold_tables
    )
    return sql, cols


LiveModelFn = Callable[[str, UseCase], "tuple[dict[str, str], model_mod.Columns]"]


def live_gate(
    ws: str, uc: UseCase, fetch: LiveModelFn, scanner_path: Path | None = None
) -> GateResult:
    """Scan the definition the deployer would build from the live gold columns."""
    try:
        sql, cols = fetch(ws, uc)
        files = model_mod.build_tmdl(uc, sql, cols)
        ok, findings = run_scan(files, scanner_path)
    except Exception as exc:
        return GateResult(
            False, "live model", "", error=f"{type(exc).__name__}: {str(exc)[:200]}"
        )
    n_cols = sum(len(c) for c in cols.values())
    return GateResult(
        ok, f"live model: {len(uc.gold_tables)} tables, {n_cols} columns", "", findings
    )


def print_gate(g: GateResult) -> None:
    status = "FAIL"
    if g.ok:
        status = "PASS (partial: declared columns only)" if g.partial else "PASS"
    print(f"pre-share gate (exposure scanner): {status}")
    print(f"  scanned: {g.scanned}")
    if g.not_seen:
        print(f"  {g.not_seen}")
    if g.error:
        print(f"  error: {g.error} (fail closed)")
    for line in g.findings:
        print(f"  finding: {line}")


# --------------------------------------------------------------------------- plan
def _sp(text: str) -> str:
    return f"[dry-run] {text}"


def plan(
    uc: UseCase,
    cfg: GovernanceConfig | None = None,
    local: LocalConfig | None = None,
    scanner_path: Path | None = None,
) -> int:
    """Print every intended call, grouped by identity. Makes no call of any kind."""
    cfg = cfg or resolve(uc)
    local = local if local is not None else load_local()
    tg = targets(uc)
    roles = effective_roles(uc, cfg)
    groups = label_groups(cfg, tg)
    unlabelled = [t for t in tg if cfg.item_label(t) is None]
    tag_ids = {t: local.tag_ids.get(t) for t in cfg.tags}
    missing_tags = [t for t, i in tag_ids.items() if not i]
    rc = EXIT_OK

    print(f"governance plan for {uc.id} (plan only: nothing is sent)")
    print(f"  workspace: {uc.workspace_name}")
    print(f"  tags ({len(cfg.tags)}): {', '.join(cfg.tags)}")
    print(f"  sensitivity label: {cfg.label}")
    differing = [
        t for t in tg if cfg.item_label(t) != cfg.label or cfg.item_tags(t) != cfg.tags
    ]
    if differing:
        print("  differs per item (the lakehouse also holds restricted data):")
        for t in differing:
            lab = cfg.item_label(t)
            print(
                f"    {t.name}: label "
                f"{lab if lab is not None else '(none: not labelled)'}; tags "
                f"({len(cfg.item_tags(t))}): {', '.join(cfg.item_tags(t))}"
            )
    print(f"  endorsement: {cfg.endorsement}")
    print(f"  public_shareable: {str(cfg.public_shareable).lower()}")
    if cfg.restricted_tables:
        print(f"  restricted tables: {', '.join(cfg.restricted_tables)}")
    for table, cols in cfg.restricted_columns.items():
        print(f"  restricted columns in {table}: {', '.join(cols)}")

    if cfg.public_shareable:
        print()
        gate = offline_gate(uc, scanner_path)
        print_gate(gate)
        if not gate.ok:
            rc = EXIT_FAILED

    print("\n== Service principal (workspace Contributor or higher)")
    print(_sp("GET workspaces"))
    print(_sp("GET workspaces/<workspace-id>/items"))
    for t in tg:
        print(_sp(f"PATCH {ITEM_PATH}/<item-id:{t.name}>  description ({t.type})"))
    for t in tg:
        print(_sp(f"POST {ITEM_PATH}/<item-id:{t.name}>/applyTags"))
    if roles:
        base = f"{ITEM_PATH}/<item-id:{GOLD_LAKEHOUSE}>/dataAccessRoles"
        print(_sp(f"GET {base}  (every page; merge, foreign roles kept)"))
        print(_sp(f"PUT {base}?dryRun=true"))
        print(_sp(f"PUT {base}"))
        for spec in roles:
            hidden = sum(len(v) for v in spec.hidden_columns.values())
            print(
                f"    role {role_name(uc.id, spec.name)}: read {len(spec.tables)} "
                f"table(s), {hidden} column(s) hidden (column allow-list is built "
                "from the live schema at apply)"
            )
    print(_sp("GET workspaces/<workspace-id>/items  (read-back)"))
    print(_sp(f"GET {ITEM_PATH}/<item-id>  (label read-back, one per item)"))
    if roles:
        print(
            _sp(
                f"GET {ITEM_PATH}/<item-id:{GOLD_LAKEHOUSE}>/dataAccessRoles  (read-back)"
            )
        )

    print("\n== Fabric administrator (label assignment)")
    for label, members in groups:
        print(
            _sp(
                f"POST admin/items/bulkSetLabels  (1 request for '{label}', up to "
                f"{len(members)} unlabelled item(s); labelled items are left alone)"
            )
        )
    for t in unlabelled:
        print(
            f"  note: {t.name} is NOT labelled: it holds restricted data and the "
            "manifest sets no governance.lakehouse_label"
        )

    print("\n== Portal-only steps")
    for label, _members in groups:
        if not local.label_id(label):
            print(
                f"  - label id for '{label}' is not configured: set {ENV_LABEL_IDS} or"
            )
            print(
                "    label_ids in temp/governance.local.yaml; the label step is reported not applied"
            )
            print(
                "    use a label that can be applied: a label that has sublabels cannot"
            )
    if missing_tags:
        print(f"  - tag id(s) not configured for: {', '.join(missing_tags)}")
        print(
            "    a Fabric administrator creates them (admin portal > Tags), then add the ids"
        )
        print(f"    under tag_ids in temp/governance.local.yaml or {ENV_TAG_IDS}")
    if cfg.endorsement != "none":
        print(
            f"  - endorse as '{cfg.endorsement}' in the portal ({ENDORSEMENT_REASON}): "
            + ", ".join(t.name for t in tg)
        )
    if roles:
        print(
            "  - a preserved DefaultReader role may still grant read on restricted tables;"
        )
        print("    review it in the lakehouse's OneLake security settings")
    return rc


def label_groups(
    cfg: GovernanceConfig, tg: list[Target]
) -> list[tuple[str, list[Target]]]:
    """Targets grouped by the label they get (one bulk request each); unlabelled omitted."""
    groups: dict[str, list[Target]] = {}
    for t in tg:
        lab = cfg.item_label(t)
        if lab is not None:
            groups.setdefault(lab, []).append(t)
    return list(groups.items())


def summary_line(uc: UseCase) -> str:
    cfg = resolve(uc)
    lake = f" (lakehouse '{cfg.lakehouse_label}')" if cfg.lakehouse_label else ""
    return (
        f"governance: {len(cfg.tags)} tags, label '{cfg.label}'{lake}, endorsement "
        f"{cfg.endorsement}, {len(effective_roles(uc, cfg))} OneLake role(s) "
        "(plan only; --governance apply to execute)"
    )


# ------------------------------------------------------------------------ snapshot
def _ws_hash(ws: str) -> str:
    return hashlib.sha256(ws.encode("utf-8")).hexdigest()[:8]


def snapshot_files(snapdir: Path, uc_id: str, ws: str) -> list[Path]:
    found = (
        sorted(snapdir.glob(f"{uc_id}-{_ws_hash(ws)}-*.json"))
        if snapdir.is_dir()
        else []
    )
    out = []
    for p in found:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("use_case") == uc_id and data.get("workspace", {}).get("id") == ws:
            out.append(p)
    return out


def write_snapshot(snapdir: Path, uc_id: str, ws: str, data: dict[str, Any]) -> Path:
    """Write atomically (temp file, then a hard link) and never overwrite a snapshot."""
    snapdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    final = snapdir / f"{uc_id}-{_ws_hash(ws)}-{stamp}.json"
    fd, tmp = tempfile.mkstemp(dir=snapdir, prefix="snapshot.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        try:
            os.link(tmp, final)
        except FileExistsError as exc:
            raise GovernanceError(f"snapshot {final.name} already exists") from exc
        except OSError:  # filesystem without hard links
            if final.exists():
                raise GovernanceError(f"snapshot {final.name} already exists") from None
            os.replace(tmp, final)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return final


def owned_names(prior: list[Path], live: list[dict[str, Any]], uc_id: str) -> set[str]:
    """Live role names this tool created for ``uc_id`` (see module docstring).

    Only a snapshot that recorded its roles can say what existed before our first
    write. If none did, nothing is ours: a planned name that exists is a clash.
    """
    for path in prior:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        roles = data.get("roles") if isinstance(data, dict) else None
        if not isinstance(roles, list):
            continue
        before = {r.get("name") for r in roles if isinstance(r, dict)}
        return {
            str(r["name"])
            for r in live
            if has_our_marker(str(r.get("name")), uc_id) and r.get("name") not in before
        }
    return set()


# --------------------------------------------------------------------------- apply
@dataclass
class StepResult:
    step: str
    # ok | failed | not-applied (operator input missing: exit 3) | skipped | portal
    # (a manual step by design, e.g. endorsement: never changes the exit code)
    status: str
    detail: str = ""


def _item_tags(item: dict[str, Any]) -> dict[str, str]:
    return {
        str(t.get("id")): str(t.get("displayName", ""))
        for t in item.get("tags") or []
        if isinstance(t, dict)
    }


def _index(items: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {(str(i.get("displayName")), str(i.get("type"))): i for i in items}


def read_labels(ws: str, items: list[dict[str, Any]]) -> dict[str, str | None]:
    """Each item's label id via Get Item: ``""`` = none, ``None`` = unreadable."""
    out: dict[str, str | None] = {}
    for it in items:
        iid = str(it["id"])
        try:
            status, _, res = _call("GET", f"workspaces/{ws}/items/{iid}")
        except Exception:
            out[iid] = None
            continue
        if status != 200 or not isinstance(res, dict):
            out[iid] = None
            continue
        label = res.get("sensitivityLabel")
        lid = label.get("id") if isinstance(label, dict) else None
        out[iid] = str(lid) if lid else ""
    return out


def _summarize(results: list[StepResult]) -> int:
    print("\nsummary")
    for r in results:
        print(f"  [{r.status}] {r.step}" + (f": {r.detail}" if r.detail else ""))
    if any(r.status == "failed" for r in results):
        return EXIT_FAILED
    if any(r.status == "not-applied" for r in results):
        return EXIT_NOT_APPLIED
    return EXIT_OK


def _desired_roles(
    uc: UseCase,
    cfg: GovernanceConfig,
    local: LocalConfig,
    live_cols: Callable[[], model_mod.Columns],
) -> list[dict[str, Any]]:
    specs = effective_roles(uc, cfg)
    needs_cols = any(s.hidden_columns for s in specs)
    cols = live_cols() if needs_cols else {}
    return [build_role(uc.id, s, cols, local.members) for s in specs]


def apply(
    uc: UseCase,
    cfg: GovernanceConfig | None = None,
    local: LocalConfig | None = None,
    *,
    ws: str | None = None,
    snapdir: Path = SNAPSHOT_DIR,
    fetch: LiveModelFn | None = None,
    scanner_path: Path | None = None,
) -> int:
    """Apply governance to a deployed use case. Returns an exit code."""
    cfg = cfg or resolve(uc)
    local = local if local is not None else load_local()
    fetch = fetch or live_model
    ws = ws or f.find_workspace(uc.workspace_name)
    if not ws:
        print(f"error: workspace '{uc.workspace_name}' not found; deploy first")
        return EXIT_FAILED
    ci_mask(ws)
    print(f"governance apply for {uc.id} in workspace '{uc.workspace_name}'")

    # Fail closed before any write: scan the real live model for a public one.
    cache: dict[str, Any] = {}

    def fetch_cached(w: str, u: UseCase) -> tuple[dict[str, str], model_mod.Columns]:
        if "m" not in cache:
            cache["m"] = fetch(w, u)
        return cache["m"]  # type: ignore[no-any-return]

    def live_cols() -> model_mod.Columns:
        return fetch_cached(ws, uc)[1]  # type: ignore[arg-type]

    if cfg.public_shareable:
        gate = live_gate(ws, uc, fetch_cached, scanner_path)
        print_gate(gate)
        if not gate.ok:
            print("error: pre-share gate failed; nothing was written")
            return EXIT_FAILED

    live_items = _items(ws)
    index = _index(live_items)
    present = [t for t in targets(uc) if (t.name, t.type) in index]
    results: list[StepResult] = []
    for t in targets(uc):
        if (t.name, t.type) not in index:
            results.append(StepResult(f"item {t.name}", "skipped", "not deployed"))
    if not present:
        results.append(StepResult("governance", "failed", "no use-case items found"))
        return _summarize(results)

    # Pre-state, then the snapshot, then the first write.
    gold = index.get((GOLD_LAKEHOUSE, "Lakehouse"))
    roles_wanted = bool(effective_roles(uc, cfg))
    pre_roles: list[dict[str, Any]] | None = None
    etag: str | None = None
    roles_err = ""
    if roles_wanted:
        if not gold:
            roles_err = f"{GOLD_LAKEHOUSE} not found"
        else:
            try:
                pre_roles, etag = list_roles(ws, str(gold["id"]))
            except GovernanceError as exc:
                roles_err = str(exc)
    prior = snapshot_files(snapdir, uc.id, ws)
    prior_labels = read_labels(ws, [index[(t.name, t.type)] for t in present])
    snap_path = write_snapshot(
        snapdir,
        uc.id,
        ws,
        {
            "version": 1,
            "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "use_case": uc.id,
            "workspace": {"id": ws, "name": uc.workspace_name},
            "items": [
                {
                    "id": index[(t.name, t.type)]["id"],
                    "type": t.type,
                    "name": t.name,
                    "description": index[(t.name, t.type)].get("description") or "",
                    "tags": [
                        {"id": i, "name": n}
                        for i, n in _item_tags(index[(t.name, t.type)]).items()
                    ],
                    "label_id": prior_labels.get(str(index[(t.name, t.type)]["id"])),
                }
                for t in present
            ],
            "roles": pre_roles,
            "roles_etag": etag,
        },
    )
    print(f"snapshot written: {snap_path.name} (in {snapdir.name}/, gitignored)")

    results.append(_step_descriptions(ws, present, index))
    results.append(_step_tags(ws, cfg, local, present, index))
    if roles_wanted:
        if pre_roles is None or gold is None:
            results.append(
                StepResult("onelake roles", "failed", f"{roles_err}; no PUT was sent")
            )
        else:
            results.append(
                _step_roles(
                    ws, uc, cfg, local, str(gold["id"]), pre_roles, prior, live_cols
                )
            )
    else:
        results.append(StepResult("onelake roles", "skipped", "no roles configured"))
    results.append(_step_label(ws, cfg, local, present, index, prior_labels))
    held_back = [t.name for t in present if cfg.item_label(t) is None]
    if held_back:
        results.append(
            StepResult(
                "lakehouse label",
                "skipped",
                f"{', '.join(held_back)} not labelled: it holds restricted data and "
                "the manifest sets no governance.lakehouse_label",
            )
        )
    if cfg.endorsement != "none":
        results.append(
            StepResult(
                "endorsement",
                "portal",
                f"portal step: endorse as '{cfg.endorsement}' ({ENDORSEMENT_REASON})",
            )
        )
    return _summarize(results)


def _step_descriptions(
    ws: str, present: list[Target], index: dict[tuple[str, str], dict[str, Any]]
) -> StepResult:
    try:
        for t in present:
            item = index[(t.name, t.type)]
            if item.get("description") != t.description:
                status, _, _res = _call(
                    "PATCH",
                    f"workspaces/{ws}/items/{item['id']}",
                    {"description": t.description},
                )
                if status != 200:
                    return StepResult(
                        "descriptions", "failed", f"{t.name}: HTTP {status}"
                    )
        after = _index(_items(ws))
        bad = [
            t.name
            for t in present
            if (after.get((t.name, t.type)) or {}).get("description") != t.description
        ]
        if bad:
            return StepResult("descriptions", "failed", f"read-back mismatch: {bad}")
        return StepResult("descriptions", "ok", f"{len(present)} item(s) read back")
    except Exception as exc:
        return StepResult(
            "descriptions", "failed", f"{type(exc).__name__}: {str(exc)[:150]}"
        )


def _step_tags(
    ws: str,
    cfg: GovernanceConfig,
    local: LocalConfig,
    present: list[Target],
    index: dict[tuple[str, str], dict[str, Any]],
) -> StepResult:
    ids = {t: local.tag_ids[t] for t in cfg.tags if t in local.tag_ids}
    missing = [t for t in cfg.tags if t not in ids]
    if not ids:
        return StepResult(
            "tags", "not-applied", f"no tag ids configured for {missing}; see the plan"
        )
    try:
        for t in present:
            item = index[(t.name, t.type)]
            want = [ids[n] for n in cfg.item_tags(t) if n in ids]
            todo = [i for i in want if i not in _item_tags(item)]
            if todo:
                status, _, _ = _call(
                    "POST",
                    f"workspaces/{ws}/items/{item['id']}/applyTags",
                    {"tags": todo},
                )
                if status != 200:
                    return StepResult("tags", "failed", f"{t.name}: HTTP {status}")
        after = _index(_items(ws))
        bad = [
            t.name
            for t in present
            if not {ids[n] for n in cfg.item_tags(t) if n in ids}
            <= set(_item_tags(after.get((t.name, t.type)) or {}))
        ]
        if bad:
            return StepResult("tags", "failed", f"read-back mismatch: {bad}")
        if missing:
            return StepResult(
                "tags",
                "not-applied",
                f"applied {len(ids)}; no id configured for {missing}",
            )
        return StepResult(
            "tags", "ok", f"{len(ids)} tag(s) on {len(present)} item(s), read back"
        )
    except Exception as exc:
        return StepResult("tags", "failed", f"{type(exc).__name__}: {str(exc)[:150]}")


def _step_roles(
    ws: str,
    uc: UseCase,
    cfg: GovernanceConfig,
    local: LocalConfig,
    lh: str,
    pre_roles: list[dict[str, Any]],
    prior: list[Path],
    live_cols: Callable[[], model_mod.Columns],
) -> StepResult:
    path = f"workspaces/{ws}/items/{lh}/dataAccessRoles"
    try:
        desired = _desired_roles(uc, cfg, local, live_cols)
        owned = owned_names(prior, pre_roles, uc.id)
        live_names = {r.get("name") for r in pre_roles}
        for d in desired:
            if d["name"] in live_names and d["name"] not in owned:
                raise GovernanceError(
                    f"role name clash: '{d['name']}' already exists and was not created "
                    "by this tool (no earlier snapshot shows it as ours); it is left "
                    "untouched, nothing was written"
                )
        merged = merge_roles(pre_roles, desired, owned)
        again, _ = list_roles(ws, lh)
        if [
            role_signature(r) for r in sorted(again, key=lambda r: str(r.get("name")))
        ] != [
            role_signature(r)
            for r in sorted(pre_roles, key=lambda r: str(r.get("name")))
        ]:
            raise GovernanceError(
                "OneLake roles changed while applying; nothing was written"
            )
        status, _, res = _call("PUT", path + "?dryRun=true", {"value": merged})
        if status != 200 and not precheck_skippable(status, res):
            raise GovernanceError(f"roles pre-check rejected (HTTP {status})")
        status, _, res = _call("PUT", path, {"value": merged})
        if status != 200:
            raise GovernanceError(f"roles PUT failed (HTTP {status})")
        after, _ = list_roles(ws, lh)
        by_name = {r.get("name"): r for r in after}
        bad = [
            str(d["name"])
            for d in desired
            if role_signature(by_name.get(d["name"], {})) != role_signature(d)
        ]
        lost = [
            str(r.get("name"))
            for r in pre_roles
            if r.get("name") not in owned
            and r.get("name") not in {d["name"] for d in desired}
            and r.get("name") not in by_name
        ]
        if bad or lost:
            return StepResult(
                "onelake roles",
                "failed",
                f"read-back mismatch: {bad}; foreign lost: {lost}",
            )
        return StepResult(
            "onelake roles",
            "ok",
            f"{len(desired)} role(s) ours, {len(merged) - len(desired)} other role(s) kept, read back",
        )
    except Exception as exc:
        return StepResult(
            "onelake roles", "failed", f"{type(exc).__name__}: {str(exc)[:200]}"
        )


def _step_label(
    ws: str,
    cfg: GovernanceConfig,
    local: LocalConfig,
    present: list[Target],
    index: dict[tuple[str, str], dict[str, Any]],
    prior: dict[str, str | None],
) -> StepResult:
    """One bulk request per distinct label; the combined result hides nothing."""
    groups = label_groups(cfg, present)
    if not groups:
        return StepResult("sensitivity label", "skipped", "no item gets a label")
    outcomes = [
        (
            label,
            [t.name for t in members],
            _label_group(ws, label, local, members, index, prior),
        )
        for label, members in groups
    ]
    if len(outcomes) == 1:
        return outcomes[0][2]
    statuses = {r.status for _, _, r in outcomes}
    if "failed" in statuses:
        status = "failed"
    elif "not-applied" in statuses:
        status = "not-applied"
    elif statuses == {"skipped"}:
        status = "skipped"
    else:
        status = "ok"
    detail = "; ".join(
        f"'{label}' on {', '.join(names)}: {r.status}"
        + (f" ({r.detail})" if r.detail else "")
        for label, names, r in outcomes
    )
    return StepResult("sensitivity label", status, detail)


def _label_group(
    ws: str,
    label: str,
    local: LocalConfig,
    present: list[Target],
    index: dict[tuple[str, str], dict[str, Any]],
    prior: dict[str, str | None],
) -> StepResult:
    label_id = local.label_id(label)
    if not label_id:
        return StepResult(
            "sensitivity label",
            "not-applied",
            f"no label id configured for '{label}' (operator step, see the plan)",
        )
    todo: list[Target] = []
    same: list[str] = []
    kept: list[str] = []
    unknown: list[str] = []
    for t in present:
        before = prior.get(str(index[(t.name, t.type)]["id"]))
        if before is None:
            unknown.append(t.name)
        elif before == "":
            todo.append(t)
        elif before == label_id:
            same.append(t.name)
        else:
            kept.append(t.name)
    notes = ""
    if kept:
        notes += f"; already labelled, left unchanged: {kept}"
    if unknown:
        notes += f"; current label unreadable, left unchanged: {unknown}"

    def outcome(applied: int) -> StepResult:
        if unknown:
            return StepResult(
                "sensitivity label", "failed", f"{applied} applied and read back{notes}"
            )
        if not applied and not same:
            return StepResult(
                "sensitivity label", "skipped", f"nothing to apply{notes}"
            )
        text = f"{applied} applied and read back"
        if same:
            text += f", {len(same)} already had it"
        return StepResult("sensitivity label", "ok", text + notes)

    if not todo:
        return outcome(0)
    body = {
        "items": [{"id": index[(t.name, t.type)]["id"], "type": t.type} for t in todo],
        "labelId": label_id,
        "assignmentMethod": "Standard",
    }
    try:
        status, _, res = _call("POST", "admin/items/bulkSetLabels", body)
    except Exception as exc:
        return StepResult("sensitivity label", "failed", f"{type(exc).__name__}")
    if status in (401, 403):
        return StepResult(
            "sensitivity label",
            "not-applied",
            f"HTTP {status}: needs a Fabric administrator identity and a label in "
            "the caller's label policy",
        )
    if status != 200:
        return StepResult(
            "sensitivity label",
            "failed",
            f"HTTP {status} for '{label}' (check that the label has no sublabels)",
        )
    results = res.get("itemsResults") if isinstance(res, dict) else None
    if isinstance(results, list):
        bad = [
            r
            for r in results
            if isinstance(r, dict)
            and str(r.get("status", "")).lower() not in ("succeeded", "success")
        ]
        if bad:
            return StepResult(
                "sensitivity label", "failed", f"{len(bad)} item(s) not labelled"
            )
    # The read-back decides, whatever the bulk response said or left out.
    after = read_labels(ws, [index[(t.name, t.type)] for t in todo])
    wrong = [
        t.name
        for t in todo
        if after.get(str(index[(t.name, t.type)]["id"])) != label_id
    ]
    if wrong:
        return StepResult(
            "sensitivity label", "failed", f"read-back mismatch: {wrong}{notes}"
        )
    return outcome(len(todo))


# -------------------------------------------------------------------------- restore
def load_snapshot(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GovernanceError(f"cannot read snapshot {path.name}") from exc
    if not isinstance(data, dict) or data.get("version") != 1:
        raise GovernanceError(f"{path.name} is not a governance snapshot")
    return data


def restore(
    uc: UseCase,
    snapshot: Path,
    cfg: GovernanceConfig | None = None,
    *,
    ws: str | None = None,
    dry_run: bool = False,
) -> int:
    """Return tags, descriptions and this tool's roles to the snapshot state."""
    cfg = cfg or resolve(uc)
    snap = load_snapshot(snapshot)
    if snap.get("use_case") != uc.id:
        print(
            f"error: snapshot is for use case '{snap.get('use_case')}', not '{uc.id}'"
        )
        return EXIT_FAILED
    if snap.get("workspace", {}).get("name") != uc.workspace_name:
        print("error: snapshot was taken in a different workspace name; refusing")
        return EXIT_FAILED
    _restore_notes(uc, snapshot, snap)
    if dry_run:
        print(f"[dry-run] restore {uc.id} from {snapshot.name} (no call made)")
        for it in snap.get("items", []):
            print(
                _sp(
                    f"PATCH {ITEM_PATH}/<item-id:{it['name']}>  description back to snapshot"
                )
            )
            print(
                _sp(
                    f"POST {ITEM_PATH}/<item-id:{it['name']}>/unapplyTags  (tags we added)"
                )
            )
        if snap.get("roles") is not None:
            print(_sp(f"GET {ITEM_PATH}/<item-id:{GOLD_LAKEHOUSE}>/dataAccessRoles"))
            print(
                _sp(
                    f"PUT {ITEM_PATH}/<item-id:{GOLD_LAKEHOUSE}>/dataAccessRoles  (our roles only)"
                )
            )
        return EXIT_OK
    ws = ws or f.find_workspace(uc.workspace_name)
    if not ws or ws != snap.get("workspace", {}).get("id"):
        print("error: the snapshot does not belong to this workspace; refusing")
        return EXIT_FAILED
    ci_mask(ws)
    results = [_restore_items(ws, cfg, snap)]
    if snap.get("roles") is None:
        results.append(
            StepResult("onelake roles", "skipped", "snapshot holds no roles")
        )
    else:
        results.append(_restore_roles(ws, uc, snap))
    results.append(
        StepResult(
            "sensitivity label",
            "portal",
            "labels this tool set are not removed; remove them in the portal",
        )
    )
    return _summarize(results)


def _restore_notes(uc: UseCase, snapshot: Path, snap: dict[str, Any]) -> None:
    """Warn when the snapshot is not the earliest; say labels are not removed."""
    ws_id = snap.get("workspace", {}).get("id")
    earliest = snapshot_files(snapshot.parent, uc.id, str(ws_id))
    if earliest and earliest[0].resolve() != snapshot.resolve():
        print(
            f"warning: {snapshot.name} was taken after an earlier apply; restoring it "
            "returns to the applied state, not the original. The earliest snapshot "
            f"for this use case and workspace is {earliest[0].name}"
        )
    affected = [
        it["name"] for it in snap.get("items", []) if it.get("label_id") in ("", None)
    ]
    print(
        "note: sensitivity labels this tool set are NOT removed by restore "
        "(operator step: review them in the portal)"
    )
    if affected:
        print(f"  items that had no label before the snapshot: {', '.join(affected)}")


def _restore_items(ws: str, cfg: GovernanceConfig, snap: dict[str, Any]) -> StepResult:
    try:
        live = {str(i.get("id")): i for i in _items(ws)}
        for it in snap.get("items", []):
            cur = live.get(str(it["id"]))
            if not cur:
                continue
            if (cur.get("description") or "") != it["description"]:
                status, _, _ = _call(
                    "PATCH",
                    f"workspaces/{ws}/items/{it['id']}",
                    {"description": it["description"]},
                )
                if status != 200:
                    return StepResult(
                        "descriptions and tags",
                        "failed",
                        f"{it['name']}: HTTP {status}",
                    )
            had = {t["id"] for t in it["tags"]}
            now = _item_tags(cur)
            # Remove only tags this tool manages (by name); never someone else's.
            drop = [i for i, n in now.items() if n in cfg.tags and i not in had]
            add = [i for i in had if i not in now]
            if drop:
                status, _, _ = _call(
                    "POST",
                    f"workspaces/{ws}/items/{it['id']}/unapplyTags",
                    {"tags": drop},
                )
                if status != 200:
                    return StepResult(
                        "descriptions and tags",
                        "failed",
                        f"unapply {it['name']}: HTTP {status}",
                    )
            if add:
                status, _, _ = _call(
                    "POST", f"workspaces/{ws}/items/{it['id']}/applyTags", {"tags": add}
                )
                if status != 200:
                    return StepResult(
                        "descriptions and tags",
                        "failed",
                        f"apply {it['name']}: HTTP {status}",
                    )
        after = {str(i.get("id")): i for i in _items(ws)}
        bad = []
        for it in snap.get("items", []):
            cur = after.get(str(it["id"]))
            if not cur:
                continue
            now = _item_tags(cur)
            if (
                (cur.get("description") or "") != it["description"]
                or any(i not in now for i in (t["id"] for t in it["tags"]))
                or any(
                    n in cfg.tags and i not in {t["id"] for t in it["tags"]}
                    for i, n in now.items()
                )
            ):
                bad.append(it["name"])
        if bad:
            return StepResult(
                "descriptions and tags", "failed", f"read-back mismatch: {bad}"
            )
        return StepResult(
            "descriptions and tags", "ok", "back to the snapshot, read back"
        )
    except Exception as exc:
        return StepResult(
            "descriptions and tags", "failed", f"{type(exc).__name__}: {str(exc)[:150]}"
        )


def _restore_roles(ws: str, uc: UseCase, snap: dict[str, Any]) -> StepResult:
    try:
        lh = next(
            (str(i["id"]) for i in snap["items"] if i["name"] == GOLD_LAKEHOUSE), None
        )
        if not lh:
            return StepResult(
                "onelake roles", "failed", f"{GOLD_LAKEHOUSE} not in the snapshot"
            )
        before = list(snap["roles"])
        before_names = {r.get("name") for r in before}
        live, _ = list_roles(ws, lh)
        # Ours = our marker and not present before our first write. Foreign roles
        # (including ones added after the snapshot) are kept exactly as they are.
        ours_now = {
            str(r["name"])
            for r in live
            if has_our_marker(str(r.get("name")), uc.id)
            and r.get("name") not in before_names
        }
        restored = [r for r in before if has_our_marker(str(r.get("name")), uc.id)]
        keep = [
            _strip(r)
            for r in live
            if r.get("name") not in ours_now | {x.get("name") for x in restored}
        ]
        merged = [*keep, *[_strip(r) for r in restored]]
        path = f"workspaces/{ws}/items/{lh}/dataAccessRoles"
        status, _, res = _call("PUT", path + "?dryRun=true", {"value": merged})
        if status != 200 and not precheck_skippable(status, res):
            raise GovernanceError(f"roles pre-check rejected (HTTP {status})")
        status, _, _ = _call("PUT", path, {"value": merged})
        if status != 200:
            raise GovernanceError(f"roles PUT failed (HTTP {status})")
        after, _ = list_roles(ws, lh)
        names = {r.get("name") for r in after}
        left = sorted(str(n) for n in ours_now if n in names)
        lost = [str(r.get("name")) for r in keep if r.get("name") not in names]
        if left or lost:
            return StepResult(
                "onelake roles",
                "failed",
                f"read-back mismatch: ours left {left}; lost {lost}",
            )
        return StepResult(
            "onelake roles",
            "ok",
            f"{len(ours_now)} of our role(s) removed, {len(keep)} other(s) kept",
        )
    except Exception as exc:
        return StepResult(
            "onelake roles", "failed", f"{type(exc).__name__}: {str(exc)[:200]}"
        )


# ----------------------------------------------------------------------------- scan
def scan(
    uc: UseCase, tmdl_dir: Path | None = None, scanner_path: Path | None = None
) -> int:
    """Scan the offline declared model (or a TMDL directory) and print the result."""
    if tmdl_dir is not None:
        if not tmdl_dir.is_dir():
            print(f"error: --tmdl-dir {tmdl_dir.name} is not a directory (fail closed)")
            return EXIT_FAILED
        if not any(tmdl_dir.rglob("*.tmdl")):
            print(
                f"error: no *.tmdl file under {tmdl_dir.name}; nothing was scanned "
                "(fail closed)"
            )
            return EXIT_FAILED
        files = {
            p.relative_to(tmdl_dir).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(tmdl_dir.rglob("*.tmdl"))
        }
        try:
            ok, findings = run_scan(files, scanner_path)
        except GovernanceError as exc:
            print(f"error: {exc} (fail closed)")
            return EXIT_FAILED
        gate = GateResult(
            ok, f"{len(files)} TMDL file(s) in {tmdl_dir.name}", "", findings
        )
    else:
        gate = offline_gate(uc, scanner_path)
    print_gate(gate)
    return EXIT_OK if gate.ok else EXIT_FAILED


# ------------------------------------------------------------------------------ CLI
def run_cli(args: Any) -> int:
    from .manifest import load_by_id, with_prefix

    uc = with_prefix(load_by_id(args.use_case), getattr(args, "prefix", ""))
    cmd = args.gov_cmd
    try:
        if cmd == "plan":
            return plan(uc)
        if cmd == "scan":
            tdir = Path(args.tmdl_dir) if args.tmdl_dir else None
            return scan(uc, tdir)
        if cmd == "apply":
            return apply(uc)
        return restore(uc, Path(args.snapshot), dry_run=args.dry_run)
    except GovernanceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_FAILED
