"""Compare a source and a Fabric target: counts, sampled hashes, aggregates, latency.

Values are read from both sides, normalised in Python and hashed here, because
number and timestamp formatting differs between engines. Only a key-ordered
sample is hashed, and the report states its size.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

import yaml

from .cli import EXIT_OK, EXIT_VALIDATION_FAILED, CliError
from .fabric import FabricClient, connect_warehouse
from .outputs import HtmlTable, generated_line, write_html

if TYPE_CHECKING:
    import argparse

PASS_RATE = 0.95
LATENCY_FACTOR = 2.0
AGGREGATE_REL_TOLERANCE = 1e-5  # 0.001%
DEFAULT_SAMPLE_SIZE = 1000

_PART = re.compile(r"^[A-Za-z_][A-Za-z0-9_$-]*$")
_QUOTES = {"tsql": ("[", "]"), "ansi": ('"', '"'), "backtick": ("`", "`")}
_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d{1,9})?)?"
    r"( ?(Z|UTC|[+-]\d{2}(:?\d{2})?))?$"
)
_UUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")


# ----------------------------------------------------------------- tables.yaml
@dataclass(frozen=True)
class Aggregate:
    name: str
    source_sql: str
    target_sql: str


@dataclass(frozen=True)
class TableSpec:
    source: str
    target: str
    key: tuple[str, ...]
    columns: tuple[str, ...] | None = None
    aggregates: tuple[Aggregate, ...] = ()


def _identifier_parts(name: str) -> list[str]:
    parts = str(name).split(".")
    if not 1 <= len(parts) <= 3 or not all(_PART.fullmatch(p) for p in parts):
        raise CliError(f"Not a valid identifier: {name!r}")
    return parts


def quote_identifier(name: str, style: str = "tsql") -> str:
    """Validate a one to three part name and quote each part."""
    left, right = _QUOTES[style]
    return ".".join(f"{left}{part}{right}" for part in _identifier_parts(name))


def _column_list(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise CliError(f"{label} must be a non-empty list of column names.")
    for name in value:
        if len(_identifier_parts(name)) != 1:
            raise CliError(f"{label} takes plain column names, not {name!r}")
    return tuple(value)


def _read_only_sql(sql: Any) -> str:
    text = str(sql).strip().rstrip(";").strip()
    if ";" in text or not re.match(r"(?i)(select|with)\b", text):
        raise CliError("Aggregate SQL must be a single SELECT statement.")
    return text


def _table_spec(entry: Any) -> TableSpec:
    if not isinstance(entry, dict) or not {"source", "target", "key"} <= set(entry):
        raise CliError("Each table needs 'source', 'target' and 'key'.")
    _identifier_parts(entry["source"])
    _identifier_parts(entry["target"])
    columns = entry.get("columns")
    aggregates = []
    for agg in entry.get("aggregates") or []:
        required = {"name", "source_sql", "target_sql"}
        if not isinstance(agg, dict) or not required <= set(agg):
            raise CliError("Each aggregate needs name, source_sql and target_sql.")
        aggregates.append(
            Aggregate(
                str(agg["name"]),
                _read_only_sql(agg["source_sql"]),
                _read_only_sql(agg["target_sql"]),
            )
        )
    return TableSpec(
        source=entry["source"],
        target=entry["target"],
        key=_column_list(entry["key"], "key"),
        columns=None if columns is None else _column_list(columns, "columns"),
        aggregates=tuple(aggregates),
    )


def load_tables(path: str | Path) -> list[TableSpec]:
    """Load and validate ``tables.yaml``."""
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8-sig"))
    except yaml.YAMLError as exc:
        raise CliError(f"{path} is not valid YAML: {exc}") from exc
    entries = data.get("tables") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not entries:
        raise CliError(f"{path} needs a non-empty 'tables' list.")
    return [_table_spec(entry) for entry in entries]


# --------------------------------------------------------------------- readers
@dataclass
class QueryResult:
    rows: list[tuple[Any, ...]]
    seconds: float


class TableReader(Protocol):
    """What a source or target must offer."""

    def row_count(self, table: str) -> int: ...

    def sample_rows(
        self,
        table: str,
        key: Sequence[str],
        columns: Sequence[str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return the first ``limit`` rows ordered by ``key``."""
        ...

    def query(self, sql: str) -> QueryResult:
        """Run a read-only query and report how long it took."""
        ...


class DbApiReader:
    """A reader over any DB-API connection.

    ``style`` picks the quoting (``tsql``, ``ansi`` or ``backtick``); ``tsql``
    also uses TOP and COUNT_BIG, the others LIMIT and COUNT.
    """

    def __init__(
        self,
        connection: Any,
        *,
        style: str = "ansi",
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        if style not in _QUOTES:
            raise CliError(f"Unknown quoting style: {style}")
        self._connection = connection
        self._style = style
        self._clock = clock

    def _execute(self, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
        cursor = self._connection.cursor()
        try:
            cursor.execute(sql)
            names = [column[0] for column in cursor.description]
            return names, [tuple(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def row_count(self, table: str) -> int:
        count = "COUNT_BIG(*)" if self._style == "tsql" else "COUNT(*)"
        name = quote_identifier(table, self._style)
        return int(self._execute(f"SELECT {count} FROM {name}")[1][0][0])

    def sample_sql(
        self,
        table: str,
        key: Sequence[str],
        columns: Sequence[str] | None,
        limit: int,
    ) -> str:
        """The key-ordered sample query, with every identifier checked and quoted."""
        wanted = dict.fromkeys([*key, *columns]) if columns else None
        fields = (
            ", ".join(quote_identifier(c, self._style) for c in wanted)
            if wanted
            else "*"
        )
        order = ", ".join(quote_identifier(c, self._style) for c in key)
        name = quote_identifier(table, self._style)
        if self._style == "tsql":
            return f"SELECT TOP ({int(limit)}) {fields} FROM {name} ORDER BY {order}"
        return f"SELECT {fields} FROM {name} ORDER BY {order} LIMIT {int(limit)}"

    def sample_rows(
        self,
        table: str,
        key: Sequence[str],
        columns: Sequence[str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        names, rows = self._execute(self.sample_sql(table, key, columns, limit))
        return [dict(zip(names, row, strict=True)) for row in rows]

    def query(self, sql: str) -> QueryResult:
        statement = _read_only_sql(sql)
        start = self._clock()
        _, rows = self._execute(statement)
        return QueryResult(rows, self._clock() - start)


class FabricWarehouseReader(DbApiReader):
    """A T-SQL reader for a Fabric warehouse or SQL analytics endpoint."""

    def __init__(self, connection: Any) -> None:
        super().__init__(connection, style="tsql")

    @classmethod
    def from_ids(
        cls,
        workspace_id: str,
        warehouse_id: str,
        client: FabricClient | None = None,
    ) -> FabricWarehouseReader:
        server, database = (client or FabricClient()).warehouse_endpoint(
            workspace_id, warehouse_id
        )
        return cls(connect_warehouse(server, database))


class MockReader:
    """An in-memory reader with fixed timings."""

    def __init__(
        self,
        tables: Mapping[str, Sequence[Mapping[str, Any]]],
        queries: Mapping[str, Sequence[Sequence[Any]]] | None = None,
        *,
        seconds: float = 0.1,
    ) -> None:
        self.tables = {n: [dict(r) for r in rows] for n, rows in tables.items()}
        self.queries = {
            sql: [tuple(r) for r in rows] for sql, rows in (queries or {}).items()
        }
        self.seconds = seconds

    def _rows(self, table: str) -> list[dict[str, Any]]:
        if table not in self.tables:
            raise LookupError(f"No such table: {table}")
        return self.tables[table]

    def row_count(self, table: str) -> int:
        return len(self._rows(table))

    def sample_rows(
        self,
        table: str,
        key: Sequence[str],
        columns: Sequence[str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        ordered = sorted(self._rows(table), key=lambda r: tuple(r[k] for k in key))
        wanted = list(dict.fromkeys([*key, *columns])) if columns else None
        return [
            {c: row[c] for c in wanted} if wanted else dict(row)
            for row in ordered[:limit]
        ]

    def query(self, sql: str) -> QueryResult:
        if sql not in self.queries:
            raise LookupError(f"No mock result for query: {sql}")
        return QueryResult(self.queries[sql], self.seconds)


def mock_tables() -> list[TableSpec]:
    """Fixed table list for mock mode, where no ``tables.yaml`` is read."""
    specs = []
    for name, key in (("customer", "customer_id"), ("sales", "sale_id")):
        sql = f"SELECT SUM(amount) FROM dbo.{name}"
        specs.append(
            TableSpec(
                f"dbo.{name}",
                f"dbo.{name}",
                (key,),
                aggregates=(Aggregate(f"{name} total", sql, sql),),
            )
        )
    return specs


def mock_readers(specs: Sequence[TableSpec]) -> tuple[MockReader, MockReader]:
    """Matching source and target data for any table list, so every check passes."""
    sides: list[MockReader] = []
    for side in ("source", "target"):
        tables: dict[str, list[dict[str, Any]]] = {}
        queries: dict[str, list[tuple[Any, ...]]] = {}
        for spec in specs:
            extra = [c for c in spec.columns or ("name", "amount") if c not in spec.key]
            tables[getattr(spec, side)] = [
                {**{k: n for k in spec.key}, **{c: f"{c}-{n}" for c in extra}}
                for n in range(1, 11)
            ]
            for agg in spec.aggregates:
                queries[getattr(agg, f"{side}_sql")] = [(Decimal("550.00"),)]
        sides.append(MockReader(tables, queries))
    return sides[0], sides[1]


# ------------------------------------------------------------------ normalising
def _number(value: Decimal) -> str:
    if not value.is_finite():
        return f"n:{value}"
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "n:0" if text in ("-0", "") else f"n:{text}"


def _timestamp(value: datetime) -> str:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return "t:" + value.isoformat(timespec="microseconds")


def _parse_timestamp(text: str) -> datetime | None:
    clean = re.sub(r" ?(Z|UTC)$", "+00:00", text)
    clean = re.sub(r" (?=[+-]\d{2}(:?\d{2})?$)", "", clean)
    # datetime holds microseconds; drop any further digits.
    clean = re.sub(r"(\.\d{6})\d+", r"\1", clean)
    try:
        return datetime.fromisoformat(clean)
    except ValueError:
        return None


def normalise_value(value: Any, kind: str | None = None) -> str:
    """Render a value so equal values from two engines give equal text.

    NULL and the empty string stay different. ISO timestamp strings are read as
    timestamps (naive means UTC). Other strings are kept exactly, unless ``kind``
    says the column is ``"number"`` or ``"time"`` because the other side returned
    that type.
    """
    if value is None:
        return "null"
    if isinstance(value, int | Decimal):  # bool is an int: BIT 1 equals TRUE
        return _number(Decimal(int(value) if isinstance(value, bool) else value))
    if isinstance(value, float):
        return _number(Decimal(format(value, ".15g")))
    if isinstance(value, datetime):
        return _timestamp(value)
    if isinstance(value, date):
        if kind == "time":
            return _timestamp(datetime(value.year, value.month, value.day))
        return f"d:{value.isoformat()}"
    if isinstance(value, timedelta):
        return f"i:{value.total_seconds()}"
    if isinstance(value, bytes | bytearray | memoryview):
        return "b:" + bytes(value).hex()
    if isinstance(value, uuid.UUID):
        return f"s:{str(value).lower()}"
    if isinstance(value, Mapping):
        pairs = {str(k): normalise_value(v) for k, v in value.items()}
        return "o:" + json.dumps(pairs, sort_keys=True)
    if isinstance(value, list | tuple):
        return "a:" + json.dumps([normalise_value(v) for v in value])
    text = str(value)
    if kind == "number":
        try:
            return _number(Decimal(text.strip()))
        except InvalidOperation:
            return f"s:{text}"
    if kind == "time" or _TIMESTAMP.match(text):
        parsed = _parse_timestamp(text)
        if parsed is not None:
            return _timestamp(parsed)
    if _UUID.match(text):
        return f"s:{text.lower()}"
    return f"s:{text}"


def column_kinds(rows: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Which columns hold numbers or times on either side."""
    kinds: dict[str, str] = {}
    for row in rows:
        for name, value in row.items():
            if isinstance(value, int | float | Decimal):
                kinds[name] = "number"
            elif isinstance(value, date):
                kinds[name] = "time"
    return kinds


def row_hash(
    row: Mapping[str, Any],
    columns: Sequence[str],
    kinds: Mapping[str, str] | None = None,
) -> str:
    """SHA-256 of the normalised values, in ``columns`` order."""
    kinds = kinds or {}
    values = [normalise_value(row[c], kinds.get(c)) for c in columns]
    return hashlib.sha256(json.dumps(values).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------- checks
@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


@dataclass
class TableResult:
    source: str
    target: str
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)


def meets_pass_rule(passed: int, total: int) -> bool:
    """At least 95% of the items in scope passed. Nothing in scope is a failure."""
    return total > 0 and passed / total >= PASS_RATE


@dataclass
class ValidationReport:
    tables: list[TableResult]
    sample_size: int

    @property
    def passed_count(self) -> int:
        return sum(t.passed for t in self.tables)

    @property
    def passed(self) -> bool:
        return meets_pass_rule(self.passed_count, len(self.tables))

    @property
    def exit_code(self) -> int:
        return EXIT_OK if self.passed else EXIT_VALIDATION_FAILED

    def summary(self) -> str:
        verdict = "PASSED" if self.passed else "FAILED"
        return (
            f"{verdict}: {self.passed_count} of {len(self.tables)} tables passed "
            f"(needs {PASS_RATE:.0%}). Content hashes cover a key-ordered sample of "
            f"up to {self.sample_size} rows per table."
        )


def check_row_count(
    spec: TableSpec, source: TableReader, target: TableReader
) -> CheckResult:
    left, right = source.row_count(spec.source), target.row_count(spec.target)
    return CheckResult("row count", left == right, f"source {left}, target {right}")


def check_sample_hash(
    spec: TableSpec,
    source: TableReader,
    target: TableReader,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
) -> CheckResult:
    """Compare a key-ordered sample from both sides, matching rows by key."""
    name = "content hash"
    sides = [
        [
            {str(k).lower(): v for k, v in row.items()}
            for row in reader.sample_rows(table, spec.key, spec.columns, sample_size)
        ]
        for reader, table in ((source, spec.source), (target, spec.target))
    ]
    sizes = f"{len(sides[0])} source and {len(sides[1])} target rows sampled"
    if not sides[0] or not sides[1]:
        return CheckResult(name, not sides[0] and not sides[1], sizes)
    columns = sorted(sides[0][0])
    if columns != sorted(sides[1][0]):
        differing = sorted(set(columns) ^ set(sides[1][0]))
        return CheckResult(name, False, f"columns differ: {', '.join(differing)}")
    keys = [k.lower() for k in spec.key]
    kinds = column_kinds([*sides[0], *sides[1]])
    hashed: list[dict[tuple[str, ...], str]] = []
    for rows in sides:
        by_key = {
            tuple(normalise_value(row[k], kinds.get(k)) for k in keys): row_hash(
                row, columns, kinds
            )
            for row in rows
        }
        if len(by_key) != len(rows):
            return CheckResult(name, False, "the key is not unique in the sample")
        hashed.append(by_key)
    bad = sorted(
        k
        for k in hashed[0].keys() | hashed[1].keys()
        if hashed[0].get(k) != hashed[1].get(k)
    )
    if bad:
        shown = "; ".join(",".join(v.split(":", 1)[-1] for v in k) for k in bad[:5])
        sizes += f", {len(bad)} keys differ (first: {shown})"
    return CheckResult(name, not bad, sizes)


def _same_results(
    left: Sequence[Sequence[Any]], right: Sequence[Sequence[Any]]
) -> bool:
    if len(left) != len(right):
        return False
    kinds = column_kinds(
        {str(i): v for i, v in enumerate(row)} for row in [*left, *right]
    )

    def ordered(rows: Sequence[Sequence[Any]]) -> list[list[str]]:
        rendered = [
            [normalise_value(v, kinds.get(str(i))) for i, v in enumerate(row)]
            for row in rows
        ]
        # Group labels first, so float noise in a total does not reorder rows.
        return sorted(
            rendered, key=lambda r: ([v for v in r if not v.startswith("n:")], r)
        )

    def same(a: str, b: str) -> bool:
        if a.startswith("n:") and b.startswith("n:"):
            return math.isclose(
                float(a[2:]),
                float(b[2:]),
                rel_tol=AGGREGATE_REL_TOLERANCE,
                abs_tol=1e-9,
            )
        return a == b

    return all(
        len(a) == len(b) and all(map(same, a, b))
        for a, b in zip(ordered(left), ordered(right), strict=True)
    )


def _p95(values: Sequence[float]) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def check_aggregate(
    aggregate: Aggregate,
    source: TableReader,
    target: TableReader,
    latency_runs: int = 3,
) -> list[CheckResult]:
    """Return the parity check and the latency check for one query."""
    runs = max(1, latency_runs)
    left = [source.query(aggregate.source_sql) for _ in range(runs)]
    right = [target.query(aggregate.target_sql) for _ in range(runs)]
    same = _same_results(left[0].rows, right[0].rows)
    source_p95 = _p95([r.seconds for r in left])
    target_p95 = _p95([r.seconds for r in right])
    return [
        CheckResult(
            f"aggregate: {aggregate.name}",
            same,
            "results match within 0.001%" if same else "results differ",
        ),
        CheckResult(
            f"latency: {aggregate.name}",
            target_p95 <= LATENCY_FACTOR * source_p95,
            f"p95 source {source_p95:.3f} s, target {target_p95:.3f} s "
            f"(limit {LATENCY_FACTOR:g}x source, {runs} runs)",
        ),
    ]


def _guarded(name: str, check: Callable[[], list[CheckResult]]) -> list[CheckResult]:
    try:
        return check()
    except CliError:
        raise
    except Exception as exc:  # an engine error fails this check, not the whole run
        return [CheckResult(name, False, f"error: {type(exc).__name__}: {exc}")]


def run_validation(
    specs: Sequence[TableSpec],
    source: TableReader,
    target: TableReader,
    *,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
    latency_runs: int = 3,
) -> ValidationReport:
    """Run every check for every table."""
    if not specs:
        raise CliError("There are no tables to validate.")
    if sample_size < 1:
        raise CliError("--sample-size must be at least 1.")
    results = []
    for spec in specs:
        result = TableResult(spec.source, spec.target)
        result.checks += _guarded(
            "row count", lambda s=spec: [check_row_count(s, source, target)]
        )
        result.checks += _guarded(
            "content hash",
            lambda s=spec: [check_sample_hash(s, source, target, sample_size)],
        )
        for agg in spec.aggregates:
            result.checks += _guarded(
                f"aggregate: {agg.name}",
                lambda a=agg: check_aggregate(a, source, target, latency_runs),
            )
        results.append(result)
    return ValidationReport(results, sample_size)


def write_html_report(
    path: str | Path,
    report: ValidationReport,
    *,
    title: str = "Migration validation report",
    extra_sections: Sequence[tuple[str, str | HtmlTable]] = (),
    now: datetime | None = None,
) -> Path:
    """Write the report. Key values of mismatched rows appear in it."""
    rows = [
        [t.source, t.target, c.name, "pass" if c.passed else "FAIL", c.detail]
        for t in report.tables
        for c in t.checks
    ]
    headers = ["Source", "Target", "Check", "Result", "Detail"]
    return write_html(
        path,
        title,
        [
            ("Summary", report.summary()),
            ("Checks", HtmlTable(headers, rows)),
            *extra_sections,
            ("Run", generated_line(now)),
        ],
    )


def add_validation_options(parser: argparse.ArgumentParser) -> None:
    """Add the options every validation script shares.

    None are argparse-required, so mock mode runs without them. Check the live
    ones with ``cli.require_args``.
    """
    parser.add_argument("--tables-yaml", help="Tables to compare (see tables.yaml).")
    parser.add_argument("--target-warehouse", help="Fabric warehouse ID.")
    parser.add_argument("--target-workspace", help="Fabric workspace ID.")
    parser.add_argument("--output-report", default="./validation-report.html")
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
