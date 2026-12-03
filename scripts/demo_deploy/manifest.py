"""Use-case manifest model and validation.

Manifests are YAML files in ``usecases/``; ``usecases/_schema.yaml`` documents
the fields. Validation is done here with plain dataclasses.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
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

    @property
    def workspace_name(self) -> str:
        return self.workspace or f"UC - {self.title}"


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
        generators.append(Generator(key, records, g.get("flag")))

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


def check_workspace_collisions(manifests: list[UseCase]) -> list[str]:
    """Report names claimed by two different manifests in the same workspace.

    Checks table names (bronze/silver/gold), ``Files/`` upload targets and notebook
    stems. Returns one readable message per collision; empty when clean.
    """
    problems: list[str] = []
    by_ws: dict[str, list[UseCase]] = {}
    for uc in manifests:
        by_ws.setdefault(uc.workspace_name, []).append(uc)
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
