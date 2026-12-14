"""Model exposure scanner for operations group 09 (Safe public sharing). Makes NO network calls.

Publish to web exposes the WHOLE semantic model: a hidden column is still
queryable, so "hidden" is not "protected". This scanner reads TMDL text and
reports, per table and column, what a pre-publish review should look at.

Finding kinds:

``sensitive-name``  a column name matches a sensitive pattern (token match, not
                    substring: ``classname`` and ``shipping`` do not match ``ssn``
                    or ``pin``). BLOCKS the scan.
``detail-grain``    a table carries a person-level key (``person_id``,
                    ``patientId``, ``member key`` ...), so its rows are about
                    individuals. BLOCKS the scan.
``hidden-column``   a column (or table) is hidden. It is ALWAYS reported. It
                    blocks only when it is not structural: a hidden relationship
                    key, a hidden ``isKey`` column or a hidden sort-by column is
                    ordinary in an aggregate model and does not block on its own.

``unscannable-table`` a table has neither columns nor measures (for example only a
                    partition or a calculated source), so there is nothing to
                    inspect. BLOCKS the scan. A measures-only table is fine; if it
                    also has a partition a non-blocking note is added.
``quasi-identifier`` a column named like ``Age``, ``Gender``, ``Sex``, ``Race``,
                    ``Ethnicity``, ``Latitude``, ``Longitude``, ``BirthYear``, a bare
                    ``Name`` or ``Notes``. Normal in an aggregate model, so NON-blocking:
                    a person should look.
``possible-person-table`` one table holds three or more quasi-identifier columns AND
                    either a bare ``Name`` column or no numeric or aggregate column
                    (numeric ``dataType``, a ``sum``/``average``-style ``summarizeBy``,
                    or a name with an aggregate token; the quasi-identifier columns
                    and key columns do not count). BLOCKS the scan: it looks like a
                    person-level table.
``suppressed-match`` a sensitive pattern matched, but the name reads as an aggregate
                    (``DiagnosisCount``, ``TotalSalary``, ``EmailOpenRate``) or is on a
                    small explicit list (``PhoneCalls``, ``IcdChapter``). NON-blocking,
                    listed so it is not hidden. The rule never applies to
                    ``government-id`` or ``personal-name`` patterns: ``ssn_count`` blocks.

Each column is matched by its display name AND its ``sourceColumn`` (``Harmless`` with
``sourceColumn: SSN`` blocks; ``[SSN]`` and ``Table[SSN]`` forms are read).

LIMITS, plainly: this scanner is NAME-BASED. It does not read data, DAX or Power Query
(M), so a column can hold sensitive values under a bland name, and a measure or
calculation can expose what a column hides. A pass is NOT proof of safety; a person
still reviews the model before anything is published.

Measures are not columns and are never scored. An input that is empty, has no
tables, or cannot be parsed raises ``TmdlParseError`` (CLI exit 2): it never
reads as "clean".

Library use (stdlib only). There is no ``from __future__ import annotations``, so
annotations are real objects and the module loads through
``importlib.util.spec_from_file_location`` whether or not the loader registers it
in ``sys.modules``::

    result = scan({"orders.tmdl": text})
    result.ok, result.findings

CLI::

    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_scanner.py <tmdl-dir> [--json] [--patterns <file.json>]

Exit codes: 0 = pass, 1 = scan failed (blocking findings), 2 = unusable input.
"""

import argparse
import json
import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Any

SENSITIVE = "sensitive-name"
HIDDEN = "hidden-column"
DETAIL = "detail-grain"
UNSCANNABLE = "unscannable-table"
QUASI = "quasi-identifier"
PERSON_TABLE = "possible-person-table"
SUPPRESSED = "suppressed-match"
KINDS = (SENSITIVE, HIDDEN, DETAIL, UNSCANNABLE, QUASI, PERSON_TABLE, SUPPRESSED)
# Kinds that always fail the scan. ``hidden-column`` fails only when non-structural;
# ``unscannable-table`` fails unless it is the non-blocking measures-only partition note;
# ``quasi-identifier`` and ``suppressed-match`` never fail.
FAIL_KINDS = (SENSITIVE, DETAIL, PERSON_TABLE)

# Labels whose matches are never suppressed by the aggregate-name rule.
PROTECTED_LABELS = frozenset({"government-id", "personal-name"})
# Whole tokens that, at the start or end of a name, mark an aggregate (min/max excluded).
AGGREGATE_TOKENS = frozenset(
    {"count", "total", "avg", "average", "sum", "rate", "pct", "percent"}
)
# Explicit benign phrases: a match lying inside one of these is suppressed (not hidden).
BENIGN_PHRASES: tuple[tuple[str, ...], ...] = (
    ("phone", "calls"),
    ("phone", "call"),
    ("icd", "chapter"),
    ("icd", "chapters"),
    ("email", "opens"),
    ("email", "opened"),
)
# Whole-name quasi-identifiers (the entire column name must equal one of these).
QUASI_NAMES: tuple[tuple[str, ...], ...] = (
    ("age",),
    ("gender",),
    ("sex",),
    ("race",),
    ("ethnicity",),
    ("latitude",),
    ("longitude",),
    ("birth", "year"),
    ("birthyear",),
    ("name",),
    ("notes",),
    ("note",),
)
NUMERIC_TYPES = frozenset(
    {
        "int64",
        "int",
        "integer",
        "double",
        "decimal",
        "number",
        "currency",
        "float",
        "fixeddecimal",
    }
)
AGGREGATE_SUMMARIZE = frozenset(
    {"sum", "average", "count", "distinctcount", "min", "max"}
)

# Pattern label -> phrases. A phrase matches when its tokens appear contiguously
# in the column's tokens. Joined spellings (firstname, zipcode) are listed too,
# because a single token like ``firstname`` has no boundary to split on.
DEFAULT_PATTERNS: dict[str, tuple[str, ...]] = {
    "government-id": (
        "ssn",
        "social security",
        "passport",
        "driver license",
        "drivers license",
        "national id",
        "tax id",
        "itin",
        "hicn",
        "dl number",
        "dlnumber",
        "dl num",
        "dl no",
        "driver lic",
        "drivers lic",
    ),
    "personal-name": (
        "first name",
        "firstname",
        "last name",
        "lastname",
        "middle name",
        "full name",
        "fullname",
        "surname",
        "given name",
        "family name",
        "maiden name",
        "legal name",
        "fname",
        "lname",
        "f name",
        "l name",
        "first nm",
        "firstnm",
        "last nm",
        "lastnm",
    ),
    "contact": (
        "email",
        "phone",
        "telephone",
        "mobile",
        "address",
        "street",
        "addr",
        "e mail",
        "cell",
    ),
    "birth": (
        "dob",
        "birth date",
        "birthdate",
        "date of birth",
        "dateofbirth",
        "birth dt",
        "birthdt",
        "birthday",
        "birth day",
    ),
    "small-geography": ("zip", "zipcode", "zip code", "postal code", "postcode"),
    "health": (
        "diagnosis",
        "icd",
        "mrn",
        "medical record",
        "mbi",
        "prescription",
        "diag",
        "dx",
        "patient notes",
        "patient note",
        "clinical notes",
        "clinician notes",
        "physician notes",
        "provider notes",
        "medical notes",
        "case notes",
    ),
    "financial": (
        "credit card",
        "card number",
        "iban",
        "routing number",
        "account number",
        "bank account",
        "salary",
    ),
    "credential": ("password", "passwd", "pin", "api key"),
}

PERSON_WORDS = frozenset(
    {
        "person",
        "patient",
        "member",
        "beneficiary",
        "enrollee",
        "individual",
        "player",
        "customer",
        "employee",
        "user",
        "citizen",
        "bene",
        "pat",
        "pt",
        "subscriber",
        "mbr",
        "insured",
        "policyholder",
        "cardholder",
        "resident",
        "client",
        "subject",
        "participant",
        "applicant",
        "claimant",
        "taxpayer",
        "guest",
        "student",
        "visitor",
    }
)
KEY_WORDS = frozenset({"id", "key", "number", "num", "no", "code", "ref", "identifier"})
_JOINED_KEYS = frozenset(
    p + k for p in PERSON_WORDS for k in ("id", "key", "number", "identifier")
)

NON_TMDL_SUFFIXES = (".pbism", ".json", ".platform")

KNOWN_TOP = frozenset(
    {
        "table",
        "model",
        "database",
        "relationship",
        "role",
        "expression",
        "perspective",
        "culture",
        "cultureInfo",
        "queryGroup",
        "ref",
        "annotation",
        "function",
        "dataSource",
        "createOrReplace",
        "calculationGroup",
    }
)


class TmdlParseError(ValueError):
    """The input is empty, has no tables, or is not TMDL. Never treat it as clean."""


@dataclass
class Finding:
    """One reported item."""

    table: str
    column: str | None
    kind: str  # one of KINDS
    detail: str


@dataclass
class ScanResult:
    """Scan outcome: ``ok`` is False when any finding blocks."""

    ok: bool
    findings: list[Finding] = field(default_factory=list)
    blocking: list[Finding] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """JSON-ready form."""
        return {
            "ok": self.ok,
            "findings": [
                vars(f) | {"blocking": f in self.blocking} for f in self.findings
            ],
        }


@dataclass
class Column:
    """A parsed column (calculated columns included)."""

    name: str
    hidden: bool = False
    calculated: bool = False
    is_key: bool = False
    sort_by: str | None = None
    source: str | None = None  # the sourceColumn value, reduced to the bare column name
    data_type: str | None = None
    summarize_by: str | None = None


@dataclass
class Table:
    """A parsed table; measures are counted, not scored."""

    name: str
    hidden: bool = False
    columns: dict[str, Column] = field(default_factory=dict)
    measures: list[str] = field(default_factory=list)
    has_partition: bool = False


@dataclass
class Model:
    """All tables across the input files plus relationship column references."""

    tables: dict[str, Table] = field(default_factory=dict)
    relationship_refs: set[tuple[str, str]] = field(default_factory=set)


# ----------------------------------------------------------------------------- parsing


def read_name(text: str, *, stop: str = "=:") -> tuple[str, str]:
    """Read one TMDL name (quoted with '' escapes, or bare) and return (name, rest)."""
    text = text.lstrip()
    if text.startswith("'"):
        out: list[str] = []
        i = 1
        while i < len(text):
            if text[i] == "'":
                if text[i + 1 : i + 2] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out), text[i + 1 :]
            out.append(text[i])
            i += 1
        raise TmdlParseError(f"unterminated quoted name: {text[:40]!r}")
    match = re.match(rf"[^\s{re.escape(stop)}]+", text)
    if not match:
        raise TmdlParseError(f"expected a name, found: {text[:40]!r}")
    return match.group(0), text[match.end() :]


def _read_column_ref(text: str) -> tuple[str | None, str]:
    """A relationship column: ``Table.Column`` (table set) or a bare ``Column`` (table None)."""
    first, rest = read_name(text, stop="=:.")
    if rest.lstrip().startswith("."):
        return first, read_name(rest.lstrip()[1:], stop="=:.")[0]
    return None, first


def _flush_relationship(rel: dict[str, tuple[str | None, str]], model: Model) -> None:
    """Record both ends of a relationship (``Table.Column`` or fromTable/fromColumn style)."""
    for side in ("from", "to"):
        if f"{side}Column" not in rel:
            continue
        table, column = rel[f"{side}Column"]
        table = table or rel.get(f"{side}Table", (None, ""))[1]
        if table:
            model.relationship_refs.add((table, column))


def _read_source_column(raw: str) -> str | None:
    """Reduce a ``sourceColumn`` value to the bare column name.

    Handles ``SSN``, ``'Social Security'``, ``"SSN"``, ``[SSN]`` and ``Table[SSN]``.
    """
    value = raw.lstrip(" :=").strip()
    if not value:
        return None
    bracket = re.search(r"\[(.+)\]\s*$", value)
    if bracket:
        return bracket.group(1).strip()
    if value.startswith("'"):
        try:
            return read_name(value)[0]
        except TmdlParseError:
            return value.strip("'")
    return value.strip('"')


def _is_true(stripped: str, key: str) -> bool:
    return bool(re.fullmatch(rf"{key}(\s*[:=]\s*true)?", stripped, re.IGNORECASE))


def strip_block_comments(text: str) -> str:
    """Blank out ``/* ... */`` comments, keeping line structure.

    Quoted names (``'...'``), double-quoted strings, ``//`` line comments and fenced
    ``` blocks are copied through untouched, so a ``/*`` inside them is not a comment.
    Quote state resets at each newline, so one stray apostrophe cannot hide the rest.
    """
    out: list[str] = []
    i, n = 0, len(text)
    quote = ""
    fenced = False
    while i < n:
        ch = text[i]
        if text.startswith("```", i):
            fenced = not fenced
            out.append("```")
            i += 3
            continue
        if fenced:
            out.append(ch)
            i += 1
            continue
        if ch == "\n":
            quote = ""
            out.append(ch)
            i += 1
            continue
        if quote:
            if ch == quote:
                quote = ""
            out.append(ch)
            i += 1
            continue
        if ch in "'\"":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end == -1 else end
            out.append(text[i:end])
            i = end
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = n if end == -1 else end + 2
            out.append("".join("\n" if c == "\n" else " " for c in text[i:end]))
            i = end
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _significant_lines(text: str) -> list[tuple[int, str, int]]:
    """(indent, stripped, line number) for lines outside comments and fenced blocks."""
    out: list[tuple[int, str, int]] = []
    in_fence = False
    for number, raw in enumerate(
        strip_block_comments(text.removeprefix(chr(0xFEFF))).splitlines(), 1
    ):
        stripped = raw.strip()
        fences = stripped.count("```")
        if in_fence:
            if fences % 2:
                in_fence = False
            continue
        if not stripped or stripped.startswith("//"):
            continue
        if fences % 2:
            in_fence = True
        indent = len(raw.expandtabs(4)) - len(raw.expandtabs(4).lstrip())
        out.append((indent, stripped, number))
    return out


def _parse_file(name: str, text: str, model: Model) -> int:
    """Parse one file into ``model``; return the number of table blocks found."""
    lines = _significant_lines(text)
    if not lines:
        raise TmdlParseError(f"{name}: no TMDL content")
    base = min(indent for indent, _, _ in lines)
    tables_seen = 0
    top = ""
    table: Table | None = None
    child_indent: int | None = None
    item: Column | None = None
    in_measure = False
    rel: dict[str, tuple[str | None, str]] = {}
    for indent, stripped, number in lines:
        where = f"{name}:{number}"
        if indent == base:
            word = stripped.split(None, 1)[0].rstrip(":=")
            if word not in KNOWN_TOP:
                raise TmdlParseError(
                    f"{where}: not a TMDL declaration: {stripped[:40]!r}"
                )
            _flush_relationship(rel, model)
            rel = {}
            top, table, child_indent, item, in_measure = word, None, None, None, False
            if word == "table":
                try:
                    tname, _ = read_name(stripped[len("table") :])
                except TmdlParseError as exc:
                    raise TmdlParseError(f"{where}: {exc}") from exc
                table = model.tables.setdefault(tname, Table(tname))
                tables_seen += 1
            continue
        if top == "relationship":
            for side in ("from", "to"):
                try:
                    if re.match(rf"{side}Table\b", stripped):
                        value = stripped[len(side) + 5 :].lstrip(" :=")
                        rel[f"{side}Table"] = (None, read_name(value)[0])
                    elif re.match(rf"{side}Column\b", stripped):
                        value = stripped[len(side) + 6 :].lstrip(" :=")
                        rel[f"{side}Column"] = _read_column_ref(value)
                except TmdlParseError as exc:
                    raise TmdlParseError(f"{where}: {exc}") from exc
            continue
        if top != "table" or table is None:
            continue
        if child_indent is None:
            child_indent = indent
        if indent == child_indent:
            item, in_measure = None, False
            if re.match(r"column\s", stripped):
                try:
                    cname, rest = read_name(stripped[len("column") :])
                except TmdlParseError as exc:
                    raise TmdlParseError(f"{where}: {exc}") from exc
                item = table.columns.setdefault(cname, Column(cname))
                item.calculated = item.calculated or rest.lstrip().startswith("=")
            elif re.match(r"measure\s", stripped):
                try:
                    mname, _ = read_name(stripped[len("measure") :])
                except TmdlParseError as exc:
                    raise TmdlParseError(f"{where}: {exc}") from exc
                table.measures.append(mname)
                in_measure = True
            elif re.match(r"partition\s", stripped):
                table.has_partition = True
            elif _is_true(stripped, "isHidden"):
                table.hidden = True
        elif indent > child_indent and item is not None and not in_measure:
            if _is_true(stripped, "isHidden"):
                item.hidden = True
            elif _is_true(stripped, "isKey"):
                item.is_key = True
            elif re.match(r"sourceColumn\b", stripped):
                item.source = _read_source_column(stripped[len("sourceColumn") :])
            elif re.match(r"dataType\b", stripped):
                item.data_type = stripped[len("dataType") :].lstrip(" :=").lower()
            elif re.match(r"summarizeBy\b", stripped):
                item.summarize_by = stripped[len("summarizeBy") :].lstrip(" :=").lower()
            elif stripped.startswith("sortByColumn"):
                try:
                    item.sort_by, _ = read_name(
                        stripped[len("sortByColumn") :].lstrip(" :=")
                    )
                except TmdlParseError as exc:
                    raise TmdlParseError(f"{where}: {exc}") from exc
    _flush_relationship(rel, model)
    return tables_seen


def parse_model(tmdl_files: Mapping[str, str]) -> Model:
    """Parse every file; raise ``TmdlParseError`` for empty or table-less input.

    Files named ``*.pbism``, ``*.json`` or ``*.platform`` (the other parts of a model
    definition) are skipped by extension; every other file must parse as TMDL.
    """
    if not tmdl_files:
        raise TmdlParseError("no TMDL files were provided")
    model = Model()
    total = 0
    for name in sorted(tmdl_files):
        if name.lower().endswith(NON_TMDL_SUFFIXES):
            continue
        total += _parse_file(name, tmdl_files[name], model)
    if total == 0 or not model.tables:
        raise TmdlParseError("no tables found in the TMDL input")
    return model


# ----------------------------------------------------------------------------- scoring

_TOKEN = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+")


def tokenize(name: str) -> list[str]:
    """Split snake_case, camelCase, PascalCase, acronyms and spaced names into lowercase tokens."""
    return [t.lower() for t in _TOKEN.findall(name)]


def compile_patterns(
    patterns: Mapping[str, Iterable[str]] | None,
) -> list[tuple[str, str, tuple[str, ...]]]:
    """(label, phrase, phrase tokens) triples."""
    source = DEFAULT_PATTERNS if patterns is None else patterns
    out = []
    for label, phrases in source.items():
        for phrase in phrases:
            tokens = tuple(tokenize(phrase))
            if tokens:
                out.append((label, phrase, tokens))
    return out


def _find(tokens: list[str], phrase: tuple[str, ...]) -> int:
    """Index where ``phrase`` appears contiguously in ``tokens``, or -1."""
    n = len(phrase)
    for i in range(len(tokens) - n + 1):
        if tuple(tokens[i : i + n]) == phrase:
            return i
    return -1


def _contains(tokens: list[str], phrase: tuple[str, ...]) -> bool:
    return _find(tokens, phrase) >= 0


def is_person_key(tokens: list[str]) -> bool:
    """True for ``person_id``, ``patientId``, ``member key`` and joined spellings."""
    if any(t in _JOINED_KEYS for t in tokens):
        return True
    return any(a in PERSON_WORDS and b in KEY_WORDS for a, b in pairwise(tokens))


def is_quasi_identifier(tokens: list[str]) -> bool:
    """True when the WHOLE name is a quasi-identifier (``Age`` yes, ``age_band`` no)."""
    return tuple(tokens) in QUASI_NAMES


def _suppression(
    tokens: list[str], label: str, ptokens: tuple[str, ...], index: int
) -> str | None:
    """Reason a sensitive match is really an aggregate, or None. Never for protected labels."""
    if label in PROTECTED_LABELS:
        return None
    for phrase in BENIGN_PHRASES:
        j = _find(tokens, phrase)
        if j >= 0 and j <= index and index + len(ptokens) <= j + len(phrase):
            return f"explicit benign phrase '{' '.join(phrase)}'"
    if len(tokens) > 1:
        for tok in (tokens[0], tokens[-1]):
            if tok in AGGREGATE_TOKENS:
                return f"aggregate token '{tok}'"
    return None


def _match_name(
    tokens: list[str], compiled: list[tuple[str, str, tuple[str, ...]]]
) -> tuple[tuple[str, str] | None, tuple[str, str, str] | None]:
    """(blocking match (label, phrase), suppressed match (label, phrase, reason))."""
    suppressed: tuple[str, str, str] | None = None
    for label, phrase, ptokens in compiled:
        index = _find(tokens, ptokens)
        if index < 0:
            continue
        reason = _suppression(tokens, label, ptokens, index)
        if reason is None:
            return (label, phrase), suppressed
        if suppressed is None:
            suppressed = (label, phrase, reason)
    return None, suppressed


def _numeric_or_aggregate(col: Column, tokens: list[str]) -> bool:
    """A column that makes a table look aggregate (quasi-identifier and key columns never count)."""
    if is_quasi_identifier(tokens) or any(t in KEY_WORDS for t in tokens):
        return False
    return bool(
        (col.data_type in NUMERIC_TYPES)
        or (col.summarize_by in AGGREGATE_SUMMARIZE)
        or (
            tokens and (tokens[0] in AGGREGATE_TOKENS or tokens[-1] in AGGREGATE_TOKENS)
        )
    )


def score_model(
    model: Model,
    patterns: Mapping[str, Iterable[str]] | None = None,
    *,
    hidden_blocks: bool = True,
) -> ScanResult:
    """Score a parsed model. ``hidden_blocks=False`` is for schema-only input (no relationships)."""
    compiled = compile_patterns(patterns)
    structural = set(model.relationship_refs)
    for tname, table in model.tables.items():
        for col in table.columns.values():
            if col.is_key:
                structural.add((tname, col.name))
            if col.sort_by:
                structural.add((tname, col.sort_by))
    findings: list[Finding] = []
    blocking: list[Finding] = []

    def add(finding: Finding, blocks: bool) -> None:
        findings.append(finding)
        if blocks:
            blocking.append(finding)

    for tname, table in model.tables.items():
        if table.hidden:
            add(
                Finding(
                    tname,
                    None,
                    HIDDEN,
                    "hidden table: still queryable through Publish to web",
                ),
                hidden_blocks,
            )
        if not table.columns and not table.measures:
            add(
                Finding(
                    tname,
                    None,
                    UNSCANNABLE,
                    "table has no columns and no measures (for example only a partition or a calculated source): nothing to inspect, review it by hand",
                ),
                True,
            )
        elif not table.columns and table.has_partition:
            add(
                Finding(
                    tname,
                    None,
                    UNSCANNABLE,
                    "measures-only table with a partition: the source columns are not listed here, so they were not inspected",
                ),
                False,
            )
        quasi_cols: list[str] = []
        has_bare_name = False
        has_aggregate = False
        for col in table.columns.values():
            tokens = tokenize(col.name)
            src_tokens = (
                tokenize(col.source)
                if col.source and col.source.lower() != col.name.lower()
                else None
            )
            kind_note = "calculated column" if col.calculated else "column"
            if src_tokens is None:
                where = f"{kind_note} name"
            else:
                where = f"{kind_note} '{col.name}' (sourceColumn '{col.source}')"
            hit: tuple[str, str] | None = None
            soft: tuple[str, str, str] | None = None
            via = ""
            for text_tokens, source_label in (
                (tokens, "name"),
                (src_tokens, "sourceColumn"),
            ):
                if text_tokens is None:
                    continue
                found, maybe = _match_name(text_tokens, compiled)
                if found and hit is None:
                    hit, via = found, source_label
                if maybe and soft is None:
                    soft = maybe
            if hit:
                suffix = f" (in the {via})" if src_tokens is not None else ""
                add(
                    Finding(
                        tname,
                        col.name,
                        SENSITIVE,
                        f"{where} matches {hit[0]} pattern '{hit[1]}'{suffix}",
                    ),
                    True,
                )
            elif soft:
                add(
                    Finding(
                        tname,
                        col.name,
                        SUPPRESSED,
                        f"{where} matches {soft[0]} pattern '{soft[1]}' but reads as an aggregate ({soft[2]}); not blocking, a person should confirm",
                    ),
                    False,
                )
            if col.hidden:
                if (tname, col.name) in structural:
                    add(
                        Finding(
                            tname,
                            col.name,
                            HIDDEN,
                            "structural: hidden relationship key, key or sort-by column (does not block on its own)",
                        ),
                        False,
                    )
                else:
                    add(
                        Finding(
                            tname,
                            col.name,
                            HIDDEN,
                            "hidden but not structural: a hidden column is still queryable through Publish to web",
                        ),
                        hidden_blocks,
                    )
            if is_person_key(tokens) or (src_tokens and is_person_key(src_tokens)):
                add(
                    Finding(
                        tname,
                        col.name,
                        DETAIL,
                        "person-level key: rows in this table are about individuals",
                    ),
                    True,
                )
            if is_quasi_identifier(tokens) or (
                src_tokens is not None and is_quasi_identifier(src_tokens)
            ):
                quasi_cols.append(col.name)
                has_bare_name = has_bare_name or tokens == ["name"]
                add(
                    Finding(
                        tname,
                        col.name,
                        QUASI,
                        "quasi-identifier: harmless alone, but combined with other attributes it can single out a person; a person should look",
                    ),
                    False,
                )
            elif _numeric_or_aggregate(col, tokens):
                has_aggregate = True
        if len(quasi_cols) >= 3 and (has_bare_name or not has_aggregate):
            why = (
                "a bare Name column"
                if has_bare_name
                else "no numeric or aggregate column"
            )
            add(
                Finding(
                    tname,
                    None,
                    PERSON_TABLE,
                    f"possible person-level table: {len(quasi_cols)} quasi-identifier columns ({', '.join(quasi_cols)}) together with {why}",
                ),
                True,
            )
    return ScanResult(ok=not blocking, findings=findings, blocking=blocking)


def scan(
    tmdl_files: dict[str, str],
    patterns: Mapping[str, Iterable[str]] | None = None,
) -> ScanResult:
    """Scan TMDL text (file name -> text). Raises ``TmdlParseError`` on empty or unparseable input."""
    return score_model(parse_model(tmdl_files), patterns)


# ----------------------------------------------------------------------------- CLI


def read_directory(directory: Path) -> dict[str, str]:
    """Read every ``*.tmdl`` file under ``directory`` (sorted, POSIX-style relative keys)."""
    if not directory.is_dir():
        raise TmdlParseError(f"not a directory: {directory}")
    return {
        p.relative_to(directory).as_posix(): p.read_text(encoding="utf-8-sig")
        for p in sorted(directory.rglob("*.tmdl"))
        if p.is_file()
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Scan TMDL models for public-sharing exposure."
    )
    parser.add_argument("directory", type=Path, help="directory of .tmdl files")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument(
        "--patterns",
        type=Path,
        default=None,
        help="JSON {label: [phrase, ...]} replacing the defaults",
    )
    args = parser.parse_args(argv)
    try:
        patterns = (
            json.loads(args.patterns.read_text(encoding="utf-8"))
            if args.patterns
            else None
        )
        result = scan(read_directory(args.directory), patterns)
    except (TmdlParseError, OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"ERROR: cannot scan (this is NOT a clean result): {exc}\n")
        return 2
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        for f in result.findings:
            mark = "BLOCK" if f in result.blocking else "note "
            where = f.table if f.column is None else f"{f.table}.{f.column}"
            print(f"{mark} {f.kind:<14} {where}: {f.detail}")
        print(
            "PASS: no blocking findings"
            if result.ok
            else f"FAIL: {len(result.blocking)} blocking finding(s)"
        )
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
