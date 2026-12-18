"""Use-case manifest model and validation.

Manifests are YAML files in ``usecases/``; ``usecases/_schema.yaml`` documents
the fields. Validation is done here with plain dataclasses.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

from .agent import MIN_FEWSHOTS

MAX_FACT_ROWS = 10_000_000
MAX_KPI_CARDS = 4
LAYERS = ("bronze", "silver", "gold")
USECASES_DIR = Path(__file__).parent / "usecases"
REPO_ROOT = Path(__file__).resolve().parents[2]


class ManifestError(ValueError):
    """Raised when a manifest is invalid."""


@dataclass
class Generator:
    key: str
    records: int
    flag: str | None = None  # explicit CLI flag, e.g. "--slots"; else --dataset
    history_days: int | None = None  # overrides the use case's history_days


@dataclass
class Upload:
    source: str  # file name inside the local generator output dir
    target: str  # path in lh_bronze, must start with Files/


@dataclass
class Measure:
    name: str
    table: str
    expression: str
    format: str = "#,0"


@dataclass
class Relationship:
    from_table: str
    from_column: str
    to_table: str
    to_column: str


@dataclass
class FewShot:
    question: str
    query: str


@dataclass
class Visual:
    """Optional report hints: chart category/value, table columns."""

    category_table: str
    category_column: str
    value_measure: str
    table_columns: list[str] = field(default_factory=list)


@dataclass
class VisualSpec:
    """One report visual: ``type``, 12x12 ``grid`` box (col, row, w, h), validated params."""

    type: str
    grid: tuple[int, int, int, int]
    title: str | None = None
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class PageSpec:
    name: str
    title: str
    subtitle: str
    visuals: list[VisualSpec]


@dataclass
class ReportSpec:
    theme: str
    pages: list[PageSpec]


@dataclass
class RoleSpec:
    """One OneLake security role: read on ``tables``, ``hidden_columns`` left out."""

    name: str
    tables: list[str]
    hidden_columns: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class GovernanceSpec:
    """The manifest's own ``governance:`` block. ``None`` means "not set here"."""

    public_shareable: bool = False
    tags: list[str] | None = None
    label: str | None = None
    lakehouse_label: str | None = None
    endorsement: str | None = None
    restricted_tables: list[str] = field(default_factory=list)
    restricted_columns: dict[str, list[str]] = field(default_factory=dict)
    roles: list[RoleSpec] = field(default_factory=list)

    def restricted_model_tables(self, gold_tables: list[str]) -> list[str]:
        """Semantic-model tables this block restricts in whole or in part."""
        marked = set(self.restricted_tables) | set(self.restricted_columns)
        for role in self.roles:
            marked |= set(role.hidden_columns)
        return [t for t in gold_tables if t in marked]


@dataclass
class UseCase:
    id: str
    title: str
    generators: list[Generator]
    uploads: list[Upload]
    notebooks: dict[str, list[str]]
    gold_tables: list[str]
    measures: list[Measure]
    relationships: list[Relationship]
    dax_smoke: str
    agent_instructions: str
    fewshots: list[FewShot]
    visual: Visual | None = None
    description: str = ""
    workspace: str | None = None  # optional explicit workspace name
    report: ReportSpec | None = None  # optional multi-page report spec
    governance: GovernanceSpec | None = None  # optional governance block
    hub: bool = True  # False keeps the use case out of hub profiles
    history_days: int | None = None  # generate.py --days; None keeps its default (30)

    @property
    def workspace_name(self) -> str:
        return self.workspace or f"UC - {self.title}"


GRID_COLS = 12
GRID_ROWS = 12
MAX_REPORT_PAGES = 5
THEMES = ("va", "default")
PAGE_NAME = re.compile(r"^[a-z0-9_]+$")
SLICER_STYLES = ("dropdown", "tile", "list")

# Param kinds: m=measure, ms=measures, c=column ref (table.column), cs=columns,
# mc=measure or column, mcs=measures/columns, int, num, numm=number or measure, str, style.
_CATEGORY_OPTIONAL: dict[str, str] = {
    "legend": "c",
    "small_multiples": "c",
    "top_n": "int",
    "sort": "sort",
}
# Visual-level state filters; only meaningful where one column holds a US state.
_STATE_SCOPE: dict[str, str] = {"states_only": "bool", "territories_only": "bool"}
_CATEGORY_TYPES = (
    "line",
    "area",
    "column",
    "bar",
    "stacked_column",
    "ribbon",
    "waterfall",
    "funnel",
    "donut",
    "treemap",
)
# type -> (required params, optional params)
VISUAL_TYPES: dict[str, tuple[dict[str, str], dict[str, str]]] = {
    "kpi_row": ({"measures": "ms"}, {}),
    "card": ({"measure": "m"}, {}),
    **{
        t: (
            {"x": "c", "y": "ms"},
            {**_CATEGORY_OPTIONAL, **(_STATE_SCOPE if t in ("bar", "column") else {})},
        )
        for t in _CATEGORY_TYPES
    },
    "combo": ({"x": "c", "columns": "ms", "lines": "ms"}, {"legend": "c"}),
    "scatter": ({"details": "c", "x": "m", "y": "m"}, {"size": "m", "legend": "c"}),
    "gauge": ({"value": "m"}, {"target": "m", "min": "numm", "max": "numm"}),
    "filled_map": ({"location": "c", "value": "m"}, {"tooltips": "ms", **_STATE_SCOPE}),
    "map": ({"location": "c", "value": "m"}, {"tooltips": "ms", **_STATE_SCOPE}),
    "decomposition_tree": ({"analyze": "m", "explain_by": "cs"}, {}),
    "key_influencers": ({"target": "mc", "explain_by": "cs"}, {}),
    "table": ({"columns": "mcs"}, {"data_bars": "ms", "color_scale": "ms"}),
    "matrix": ({"rows": "cs", "values": "ms"}, {"columns": "cs", "color_scale": "ms"}),
    "slicer": ({"field": "c"}, {"style": "style"}),
    "text": ({"text": "str"}, {"size": "num"}),
}


def split_column(ref: str) -> tuple[str, str]:
    """``table.column`` -> (table, column)."""
    table, _, col = ref.partition(".")
    return table, col


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _check_param(
    kind: str, val: Any, where: str, gold: list[str], measures: set[str]
) -> Any:
    def measure(v: Any) -> str:
        if not isinstance(v, str) or v not in measures:
            raise ManifestError(f"{where}: unknown measure {v!r}")
        return v

    def column(v: Any) -> str:
        if not isinstance(v, str) or "." not in v:
            raise ManifestError(f"{where}: column ref {v!r} must be 'table.column'")
        table, col = split_column(v)
        if table not in gold or not col:
            raise ManifestError(
                f"{where}: column ref {v!r} uses table '{table}' not in gold_tables"
            )
        return v

    def listed(v: Any, fn: Any) -> list[str]:
        if isinstance(v, str):
            v = [v]
        if not isinstance(v, list) or not v:
            raise ManifestError(f"{where}: expected a non-empty list, got {v!r}")
        return [fn(i) for i in v]

    def either(v: Any) -> str:
        return measure(v) if isinstance(v, str) and v in measures else column(v)

    if kind == "m":
        return measure(val)
    if kind == "ms":
        return listed(val, measure)
    if kind == "c":
        return column(val)
    if kind == "cs":
        return listed(val, column)
    if kind == "mc":
        return either(val)
    if kind == "mcs":
        return listed(val, either)
    if kind == "bool":
        if not isinstance(val, bool):
            raise ManifestError(f"{where}: expected true or false, got {val!r}")
        return val
    if kind == "int":
        if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
            raise ManifestError(f"{where}: expected a positive int, got {val!r}")
        return val
    if kind == "num":
        if not _is_num(val) or val <= 0:
            raise ManifestError(f"{where}: expected a positive number, got {val!r}")
        return val
    if kind == "numm":
        return val if _is_num(val) else measure(val)
    if kind == "sort":
        if val not in ("asc", "desc"):
            raise ManifestError(f"{where}: sort must be 'asc' or 'desc', got {val!r}")
        return val
    if kind == "style":
        if val not in SLICER_STYLES:
            raise ManifestError(f"{where}: style must be one of {SLICER_STYLES}")
        return val
    if not isinstance(val, str) or not val.strip():
        raise ManifestError(f"{where}: expected a non-empty string")
    return val


def _parse_visual(
    raw: Any, where: str, gold: list[str], measures: set[str]
) -> VisualSpec:
    if not isinstance(raw, dict):
        raise ManifestError(f"{where}: visual must be a mapping")
    vtype = raw.get("type")
    if vtype not in VISUAL_TYPES:
        raise ManifestError(
            f"{where}: unknown visual type {vtype!r} (known: {sorted(VISUAL_TYPES)})"
        )
    where = f"{where}[{vtype}]"
    required, optional = VISUAL_TYPES[vtype]
    for key in _STATE_SCOPE:
        if key in raw and key not in optional:
            raise ManifestError(
                f"{where}: '{key}' only applies to filled_map, map, bar and column "
                f"visuals (they filter one state column), not '{vtype}'"
            )
    if raw.get("states_only") is True and raw.get("territories_only") is True:
        raise ManifestError(
            f"{where}: states_only and territories_only are mutually exclusive"
        )
    extra = set(raw) - {"type", "grid", "title", *required, *optional}
    if extra:
        raise ManifestError(f"{where}: unknown keys {sorted(extra)}")
    missing = [k for k in required if raw.get(k) in (None, "", [])]
    if missing:
        raise ManifestError(f"{where}: missing required keys {missing}")
    grid = raw.get("grid")
    if (
        not isinstance(grid, (list, tuple))
        or len(grid) != 4
        or not all(isinstance(g, int) and not isinstance(g, bool) for g in grid)
    ):
        raise ManifestError(f"{where}: grid must be [col, row, width, height] ints")
    col, row, w, h = grid
    if (
        col < 0
        or row < 0
        or w < 1
        or h < 1
        or col + w > GRID_COLS
        or row + h > GRID_ROWS
    ):
        raise ManifestError(
            f"{where}: grid {list(grid)} outside the {GRID_COLS}x{GRID_ROWS} grid"
        )
    kinds = {**required, **optional}
    params = {
        k: _check_param(kinds[k], raw[k], f"{where}.{k}", gold, measures)
        for k in kinds
        if raw.get(k) is not None
    }
    title = raw.get("title")
    return VisualSpec(vtype, (col, row, w, h), str(title) if title else None, params)


def _parse_report(
    data: Any, where: str, uc_id: str, gold: list[str], measures: set[str]
) -> ReportSpec:
    where = f"{where}.report"
    if not isinstance(data, dict):
        raise ManifestError(f"{where}: must be a mapping")
    extra = set(data) - {"theme", "pages"}
    if extra:
        raise ManifestError(f"{where}: unknown keys {sorted(extra)}")
    theme = str(data.get("theme") or ("va" if uc_id.startswith("va-") else "default"))
    if theme not in THEMES:
        raise ManifestError(f"{where}: unknown theme {theme!r} (known: {list(THEMES)})")
    raw_pages = data.get("pages")
    if not isinstance(raw_pages, list) or not 1 <= len(raw_pages) <= MAX_REPORT_PAGES:
        raise ManifestError(f"{where}: pages must be a list of 1-{MAX_REPORT_PAGES}")
    pages: list[PageSpec] = []
    for rp in raw_pages:
        if not isinstance(rp, dict):
            raise ManifestError(f"{where}: each page must be a mapping")
        name = str(rp.get("name", ""))
        if not PAGE_NAME.match(name):
            raise ManifestError(f"{where}: page name {name!r} must match [a-z0-9_]+")
        if any(p.name == name for p in pages):
            raise ManifestError(f"{where}: duplicate page name '{name}'")
        pextra = set(rp) - {"name", "title", "subtitle", "visuals"}
        if pextra:
            raise ManifestError(f"{where}.{name}: unknown keys {sorted(pextra)}")
        rvis = rp.get("visuals")
        if not isinstance(rvis, list) or not rvis:
            raise ManifestError(f"{where}.{name}: visuals must be a non-empty list")
        visuals = [_parse_visual(v, f"{where}.{name}", gold, measures) for v in rvis]
        pages.append(
            PageSpec(
                name,
                str(rp.get("title") or name),
                str(rp.get("subtitle") or ""),
                visuals,
            )
        )
    return ReportSpec(theme, pages)


MAX_TAGS = 10
MAX_TAG_LEN = 40
ENDORSEMENTS = ("none", "promoted", "certified")
GOVERNANCE_KEYS = {
    "public_shareable",
    "tags",
    "label",
    "lakehouse_label",
    "endorsement",
    "restricted_tables",
    "restricted_columns",
    "roles",
}
ROLE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,63}$")


def check_tags(tags: Any, where: str) -> list[str]:
    """Validate a tag list: at most 10 non-empty names of at most 40 characters."""
    if not isinstance(tags, list) or not all(isinstance(t, str) and t for t in tags):
        raise ManifestError(f"{where}: tags must be a list of non-empty strings")
    if len(tags) > MAX_TAGS:
        raise ManifestError(f"{where}: {len(tags)} tags exceed the limit of {MAX_TAGS}")
    for t in tags:
        if len(t) > MAX_TAG_LEN:
            raise ManifestError(
                f"{where}: tag {t[:20]!r}... is {len(t)} characters "
                f"(limit {MAX_TAG_LEN})"
            )
    return list(dict.fromkeys(tags))


def _str_list(v: Any, where: str) -> list[str]:
    if not isinstance(v, list) or not all(isinstance(i, str) and i for i in v):
        raise ManifestError(f"{where}: expected a list of non-empty strings")
    return list(v)


def _column_map(v: Any, where: str) -> dict[str, list[str]]:
    if not isinstance(v, dict):
        raise ManifestError(f"{where}: must be a mapping of table -> [columns]")
    out: dict[str, list[str]] = {}
    for table, cols in v.items():
        if not isinstance(table, str) or not table:
            raise ManifestError(f"{where}: table names must be strings")
        names = _str_list(cols, f"{where}.{table}")
        if not names:
            raise ManifestError(f"{where}.{table}: column list is empty")
        out[table] = names
    return out


def normalize_label(name: str) -> str:
    """One spelling for a label path: ``Parent/Sub`` and ``Parent\\Sub`` -> ``Parent \\ Sub``."""
    return " \\ ".join(part.strip() for part in re.split(r"[\\/]", name))


def parse_label(v: Any, where: str) -> str:
    if not isinstance(v, str) or not v.strip() or len(v) > 100:
        raise ManifestError(f"{where}: label must be a non-empty string (<= 100 chars)")
    label = normalize_label(v)
    if not all(label.split(" \\ ")):
        raise ManifestError(f"{where}: label {v!r} has an empty part")
    return label


def parse_endorsement(v: Any, where: str) -> str:
    if not isinstance(v, str) or v.lower() not in ENDORSEMENTS:
        raise ManifestError(f"{where}: endorsement must be one of {list(ENDORSEMENTS)}")
    return v.lower()


def _parse_governance(data: Any, where: str, gold: list[str]) -> GovernanceSpec:
    where = f"{where}.governance"
    if not isinstance(data, dict):
        raise ManifestError(f"{where}: must be a mapping")
    extra = set(data) - GOVERNANCE_KEYS
    if extra:
        raise ManifestError(f"{where}: unknown keys {sorted(extra)}")
    shareable = data.get("public_shareable", False)
    if not isinstance(shareable, bool):
        raise ManifestError(f"{where}: public_shareable must be true or false")
    spec = GovernanceSpec(public_shareable=shareable)
    if data.get("tags") is not None:
        spec.tags = check_tags(data["tags"], where)
    if data.get("label") is not None:
        spec.label = parse_label(data["label"], where)
    if data.get("lakehouse_label") is not None:
        spec.lakehouse_label = parse_label(data["lakehouse_label"], where)
    if data.get("endorsement") is not None:
        spec.endorsement = parse_endorsement(data["endorsement"], where)
    if data.get("restricted_tables") is not None:
        spec.restricted_tables = _str_list(
            data["restricted_tables"], f"{where}.restricted_tables"
        )
    if data.get("restricted_columns") is not None:
        spec.restricted_columns = _column_map(
            data["restricted_columns"], f"{where}.restricted_columns"
        )
    raw_roles = data.get("roles") or []
    if not isinstance(raw_roles, list):
        raise ManifestError(f"{where}.roles: must be a list")
    for rr in raw_roles:
        if not isinstance(rr, dict):
            raise ManifestError(f"{where}.roles: each role must be a mapping")
        rextra = set(rr) - {"name", "tables", "hidden_columns"}
        if rextra:
            raise ManifestError(f"{where}.roles: unknown keys {sorted(rextra)}")
        rname = str(rr.get("name", ""))
        if not ROLE_NAME.match(rname):
            raise ManifestError(
                f"{where}.roles: role name {rname!r} must match {ROLE_NAME.pattern}"
            )
        if any(r.name == rname for r in spec.roles):
            raise ManifestError(f"{where}.roles: duplicate role '{rname}'")
        tables = _str_list(rr.get("tables"), f"{where}.roles[{rname}].tables")
        if not tables:
            raise ManifestError(f"{where}.roles[{rname}]: tables is empty")
        hidden = _column_map(
            rr.get("hidden_columns") or {}, f"{where}.roles[{rname}].hidden_columns"
        )
        spec.roles.append(RoleSpec(rname, tables, hidden))
    if (
        shareable
        and (spec.restricted_tables or spec.restricted_columns)
        and spec.label is not None
        and spec.lakehouse_label is not None
        and spec.lakehouse_label == spec.label
    ):
        raise ManifestError(
            f"{where}: lakehouse_label equals label on a public_shareable use case "
            "with restricted data; the lakehouse must not carry the public label"
        )
    clash = spec.restricted_model_tables(gold)
    if shareable and clash:
        raise ManifestError(
            f"{where}: public_shareable is true but model tables {clash} are "
            "marked restricted; a public model must not contain restricted data"
        )
    return spec


def _history_days(v: Any, where: str) -> int | None:
    if v is None:
        return None
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
        raise ManifestError(f"{where}: history_days must be a positive int, got {v!r}")
    return v


def _need(data: dict[str, Any], key: str, where: str) -> Any:
    if key not in data or data[key] in (None, "", []):
        raise ManifestError(f"{where}: missing required field '{key}'")
    return data[key]


def parse(data: Any, source: str = "manifest") -> UseCase:
    """Validate a loaded YAML document and build a :class:`UseCase`."""
    if not isinstance(data, dict):
        raise ManifestError(f"{source}: top level must be a mapping")
    uc_id = str(_need(data, "id", source))
    where = f"{source}[{uc_id}]"

    generators = []
    for g in _need(data, "generators", where):
        key = str(_need(g, "key", where))
        records = _need(g, "records", f"{where}.generators[{key}]")
        if not isinstance(records, int) or records <= 0:
            raise ManifestError(f"{where}: records for '{key}' must be a positive int")
        if records > MAX_FACT_ROWS:
            raise ManifestError(
                f"{where}: records for '{key}' ({records:,}) exceed "
                f"MAX_FACT_ROWS ({MAX_FACT_ROWS:,})"
            )
        gdays = _history_days(g.get("history_days"), f"{where}.generators[{key}]")
        generators.append(Generator(key, records, g.get("flag"), gdays))

    uploads = []
    for u in _need(data, "uploads", where):
        target = str(_need(u, "target", where))
        if not target.startswith("Files/"):
            raise ManifestError(f"{where}: upload target '{target}' must start Files/")
        uploads.append(Upload(str(_need(u, "source", where)), target))

    nb_raw = _need(data, "notebooks", where)
    notebooks: dict[str, list[str]] = {}
    for layer in LAYERS:
        paths = nb_raw.get(layer) or []
        if not paths:
            raise ManifestError(f"{where}: notebooks.{layer} needs at least one path")
        notebooks[layer] = [str(p) for p in paths]
    unknown = set(nb_raw) - set(LAYERS)
    if unknown:
        raise ManifestError(f"{where}: unknown notebook layers {sorted(unknown)}")

    gold_tables = [str(t) for t in _need(data, "gold_tables", where)]
    measures = []
    for m in _need(data, "measures", where):
        mm = Measure(
            str(_need(m, "name", where)),
            str(_need(m, "table", where)),
            str(_need(m, "expression", where)),
            str(m.get("format", "#,0")),
        )
        if mm.table not in gold_tables:
            raise ManifestError(
                f"{where}: measure '{mm.name}' targets table '{mm.table}' "
                "not in gold_tables"
            )
        measures.append(mm)

    rels = []
    for r in data.get("relationships") or []:
        rel = Relationship(
            str(_need(r, "from_table", where)),
            str(_need(r, "from_column", where)),
            str(_need(r, "to_table", where)),
            str(_need(r, "to_column", where)),
        )
        for t in (rel.from_table, rel.to_table):
            if t not in gold_tables:
                raise ManifestError(
                    f"{where}: relationship table '{t}' not in gold_tables"
                )
        rels.append(rel)

    agent = _need(data, "agent", where)
    fewshots = [
        FewShot(str(_need(f, "question", where)), str(_need(f, "query", where)))
        for f in agent.get("fewshots") or []
    ]
    if len(fewshots) < MIN_FEWSHOTS:
        raise ManifestError(
            f"{where}: agent needs at least {MIN_FEWSHOTS} fewshots, got {len(fewshots)}"
        )

    visual = None
    if data.get("visual"):
        v = data["visual"]
        visual = Visual(
            str(_need(v, "category_table", where)),
            str(_need(v, "category_column", where)),
            str(_need(v, "value_measure", where)),
            [str(c) for c in v.get("table_columns") or []],
        )

    report = None
    if data.get("report"):
        report = _parse_report(
            data["report"], where, uc_id, gold_tables, {m.name for m in measures}
        )

    governance = None
    if data.get("governance") is not None:
        governance = _parse_governance(data["governance"], where, gold_tables)
    hub = data.get("hub", True)
    if not isinstance(hub, bool):
        raise ManifestError(f"{where}: hub must be true or false, got {hub!r}")

    return UseCase(
        id=uc_id,
        title=str(_need(data, "title", where)),
        generators=generators,
        uploads=uploads,
        notebooks=notebooks,
        gold_tables=gold_tables,
        measures=measures,
        relationships=rels,
        dax_smoke=str(_need(data, "dax_smoke", where)),
        agent_instructions=str(_need(agent, "instructions", where)),
        fewshots=fewshots,
        visual=visual,
        description=str(data.get("description", "")),
        workspace=str(data["workspace"]) if data.get("workspace") else None,
        report=report,
        governance=governance,
        hub=hub,
        history_days=_history_days(data.get("history_days"), where),
    )


def load(path: Path) -> UseCase:
    with path.open(encoding="utf-8") as fh:
        return parse(yaml.safe_load(fh), source=path.name)


def list_ids(directory: Path = USECASES_DIR) -> list[str]:
    return sorted(
        p.stem for p in directory.glob("*.yaml") if not p.name.startswith("_")
    )


def load_by_id(uc_id: str, directory: Path = USECASES_DIR) -> UseCase:
    path = directory / f"{uc_id}.yaml"
    if not path.exists():
        raise ManifestError(
            f"unknown use case '{uc_id}' (known: {list_ids(directory)})"
        )
    return load(path)


def load_all(directory: Path = USECASES_DIR) -> list[UseCase]:
    return [load_by_id(i, directory) for i in list_ids(directory)]


_TABLE_REF = {layer: re.compile(rf"\blh_{layer}\.([A-Za-z0-9_]+)") for layer in LAYERS}


def _notebook_tables(layer: str, path: str) -> set[str]:
    """Tables a layer notebook references in its own lakehouse (``lh_<layer>.<name>``)."""
    nb = REPO_ROOT / path
    if not nb.is_file():
        return set()
    return set(_TABLE_REF[layer].findall(nb.read_text(encoding="utf-8")))


def _claims(uc: UseCase) -> dict[tuple[str, str], str]:
    """Map (kind, name) -> description of every shared-lakehouse name a manifest claims."""
    claims: dict[tuple[str, str], str] = {}
    for t in uc.gold_tables:
        claims[("table", f"gold.{t}")] = f"gold table '{t}'"
    for layer in LAYERS:
        for path in uc.notebooks[layer]:
            for t in _notebook_tables(layer, path):
                claims[("table", f"{layer}.{t}")] = f"{layer} table '{t}'"
            stem = Path(path).stem
            claims[("notebook", stem)] = f"notebook stem '{stem}'"
    for u in uc.uploads:
        claims[("upload", u.target)] = f"Files/ upload target '{u.target}'"
    return claims


def with_prefix(uc: UseCase, prefix: str = "") -> UseCase:
    """Copy of ``uc`` whose workspace name is prefixed (in memory; YAML untouched)."""
    if not prefix:
        return uc
    return replace(uc, workspace=prefix + uc.workspace_name)


def check_workspace_collisions(manifests: list[UseCase], prefix: str = "") -> list[str]:
    """Report names claimed by two different manifests in the same workspace.

    Checks table names (bronze/silver/gold), ``Files/`` upload targets and notebook
    stems. Prefixed workspace names are what collide. Returns one readable message
    per collision; empty when clean.
    """
    problems: list[str] = []
    by_ws: dict[str, list[UseCase]] = {}
    for uc in manifests:
        by_ws.setdefault(prefix + uc.workspace_name, []).append(uc)
    for ws, members in sorted(by_ws.items()):
        seen: dict[tuple[str, str], str] = {}
        for uc in sorted(members, key=lambda m: m.id):
            for key, desc in sorted(_claims(uc).items()):
                if key in seen and seen[key] != uc.id:
                    problems.append(
                        f"workspace '{ws}': use cases '{seen[key]}' and '{uc.id}' "
                        f"both claim {desc}"
                    )
                else:
                    seen.setdefault(key, uc.id)
    return problems
