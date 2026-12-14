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
KINDS = (SENSITIVE, HIDDEN, DETAIL)
# Kinds that always fail the scan. ``hidden-column`` fails only when non-structural.
FAIL_KINDS = (SENSITIVE, DETAIL)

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
    ),
    "contact": (
        "email",
        "phone",
        "telephone",
        "mobile",
        "address",
        "street",
    ),
    "birth": ("dob", "birth date", "birthdate", "date of birth", "dateofbirth"),
    "small-geography": ("zip", "zipcode", "zip code", "postal code", "postcode"),
    "health": (
        "diagnosis",
        "icd",
        "mrn",
        "medical record",
        "mbi",
        "prescription",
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
    kind: str  # sensitive-name | hidden-column | detail-grain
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


@dataclass
class Table:
    """A parsed table; measures are counted, not scored."""

    name: str
    hidden: bool = False
    columns: dict[str, Column] = field(default_factory=dict)
    measures: list[str] = field(default_factory=list)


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


def _is_true(stripped: str, key: str) -> bool:
    return bool(re.fullmatch(rf"{key}(\s*[:=]\s*true)?", stripped, re.IGNORECASE))


def _significant_lines(text: str) -> list[tuple[int, str, int]]:
    """(indent, stripped, line number) for lines outside comments and fenced blocks."""
    out: list[tuple[int, str, int]] = []
    in_fence = False
    for number, raw in enumerate(text.removeprefix(chr(0xFEFF)).splitlines(), 1):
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
            elif _is_true(stripped, "isHidden"):
                table.hidden = True
        elif indent > child_indent and item is not None and not in_measure:
            if _is_true(stripped, "isHidden"):
                item.hidden = True
            elif _is_true(stripped, "isKey"):
                item.is_key = True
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


def _contains(tokens: list[str], phrase: tuple[str, ...]) -> bool:
    n = len(phrase)
    return any(tuple(tokens[i : i + n]) == phrase for i in range(len(tokens) - n + 1))


def is_person_key(tokens: list[str]) -> bool:
    """True for ``person_id``, ``patientId``, ``member key`` and joined spellings."""
    if any(t in _JOINED_KEYS for t in tokens):
        return True
    return any(a in PERSON_WORDS and b in KEY_WORDS for a, b in pairwise(tokens))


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
        for col in table.columns.values():
            tokens = tokenize(col.name)
            kind_note = "calculated column" if col.calculated else "column"
            for label, phrase, ptokens in compiled:
                if _contains(tokens, ptokens):
                    add(
                        Finding(
                            tname,
                            col.name,
                            SENSITIVE,
                            f"{kind_note} name matches {label} pattern '{phrase}'",
                        ),
                        True,
                    )
                    break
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
            if is_person_key(tokens):
                add(
                    Finding(
                        tname,
                        col.name,
                        DETAIL,
                        "person-level key: rows in this table are about individuals",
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
