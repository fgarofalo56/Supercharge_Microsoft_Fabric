"""Rules for the file-based materialized lake view part (PUBLIC PREVIEW row).

LOCAL SIMULATION - not executed in Fabric.
analytics-spark-mlv-file-data-ingestion is a public preview row. The Learn
article states no stage; the stage comes from the Fabric November 2026 feature
summary (see the matrix row gap_detail).

Source (read 2026-12-19): https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/create-materialized-lake-view
"""

from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

LEARN_URL = "https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/create-materialized-lake-view"
LEARN_READ_ON = "2026-12-19"
REFRESH_MODES = ("APPEND_ONLY", "FULL", "MIRROR")
SCHEMA_MODES = ("DYNAMIC", "FIXED")
PATH_COLUMN = "__filepath__"


class NotSimulatedError(Exception):
    """A case Learn does not describe, so the demo refuses to guess."""


@dataclass
class SourceFile:
    """One CSV file in the source folder (header row assumed, as 'header'='true')."""

    name: str
    columns: tuple[str, ...]
    rows: list[dict[str, str | None]]
    digest: str


@dataclass
class Result:
    """What one create or refresh did."""

    operation: str
    files_read: list[str]
    outcome: str
    reason: str
    row_count: int


@dataclass
class View:
    """The simulated view and the demo's ledger of files already read."""

    schema_mode: str
    refresh_mode: str
    columns: list[str] = field(default_factory=list)
    ledger: dict[str, str] = field(default_factory=dict)
    rows: list[dict[str, str | None]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.schema_mode not in SCHEMA_MODES:
            raise ValueError(f"schema_mode must be one of {SCHEMA_MODES}")
        if self.refresh_mode not in REFRESH_MODES:
            raise ValueError(f"refresh_mode must be one of {REFRESH_MODES}")

    def null_count(self, column: str) -> int:
        return sum(1 for r in self.rows if r.get(column) is None)

    def rows_from(self, name: str) -> int:
        return sum(1 for r in self.rows if r.get(PATH_COLUMN) == name)


def read_source_file(path: Path) -> SourceFile:
    """Read one CSV with a header row."""
    text = path.read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    rows = [dict(r) for r in reader]
    return SourceFile(
        path.name,
        tuple(reader.fieldnames or ()),
        rows,
        hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def _ingest(view: View, files: list[SourceFile]) -> None:
    for f in files:
        for col in f.columns:
            if col not in view.columns:
                view.columns.append(col)
        for row in f.rows:
            new = {c: row.get(c) for c in view.columns}
            new[PATH_COLUMN] = f.name
            view.rows.append(new)


def create(view: View, folder: dict[str, SourceFile]) -> Result:
    """Create the view: it ingests every file in the folder."""
    files = [folder[n] for n in sorted(folder)]
    shapes = {frozenset(f.columns) for f in files}
    if view.schema_mode == "FIXED" and len(shapes) > 1:
        return Result(
            "create",
            [],
            "failed",
            "FIXED needs one schema; the folder holds files with different schemas (documented)",
            0,
        )
    if view.schema_mode == "FIXED" and files:
        view.columns = list(files[0].columns)
    _ingest(view, files)
    view.ledger = {f.name: f.digest for f in files}
    return Result(
        "create", [f.name for f in files], "ok", "all files ingested", len(view.rows)
    )


def refresh(view: View, folder: dict[str, SourceFile]) -> Result:
    """Refresh against the current folder under the view's refresh mode."""
    mode = view.refresh_mode
    removed = sorted(set(view.ledger) - set(folder))
    new = sorted(set(folder) - set(view.ledger))
    changed = sorted(
        n for n in set(folder) & set(view.ledger) if folder[n].digest != view.ledger[n]
    )
    if mode in ("APPEND_ONLY", "MIRROR") and changed:
        raise NotSimulatedError(
            f"{mode} with an overwritten file ({', '.join(changed)}): Learn does not say"
        )
    if mode == "APPEND_ONLY" and removed:
        raise NotSimulatedError(
            f"APPEND_ONLY with a removed file ({', '.join(removed)}): Learn does not say"
        )
    to_read = sorted(folder) if mode == "FULL" else new
    if view.schema_mode == "FIXED":
        for name in to_read:
            if set(folder[name].columns) != set(view.columns):
                return Result(
                    "refresh",
                    [],
                    "rejected",
                    f"schema drift in {name}; FIXED rejects it (whole refresh rejected: demo assumption)",
                    len(view.rows),
                )
    if mode == "FULL":
        view.rows = []
    elif mode == "MIRROR":
        view.rows = [r for r in view.rows if r.get(PATH_COLUMN) not in removed]
    _ingest(view, [folder[n] for n in to_read])
    if mode == "APPEND_ONLY":
        view.ledger.update({n: folder[n].digest for n in new})
    else:
        view.ledger = {n: folder[n].digest for n in folder}
    return Result("refresh", to_read, "ok", f"mode {mode}", len(view.rows))
