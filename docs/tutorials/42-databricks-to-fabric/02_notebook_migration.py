"""Tutorial 42: rewrite exported Databricks notebooks as Fabric ``.ipynb`` files.

Reads ``.py``, ``.sql`` and ``.ipynb`` exports from a local folder. ``dbutils``
calls are found with Python's tokenizer, so text in strings and comments is left
alone. Anything that needs a person is listed in ``manual-review.md``.
"""

from __future__ import annotations

import ast
import io
import json
import keyword
import re
import sys
import tokenize
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

FS_METHODS = {
    "append", "cp", "exists", "head", "ls", "mkdirs", "mount", "mounts", "mv",
    "put", "rm", "unmount",
}  # fmt: skip
NOTEBOOK_METHODS = {"run", "exit"}
WIDGET_CREATORS = {"text", "dropdown", "combobox", "multiselect"}

SHIM = """\
import notebookutils

# Secret scope name -> Key Vault URL. Fill these in before you run the notebook.
VAULT_URLS = {
%s}


class _Secrets:
    def get(self, scope, key):
        return notebookutils.credentials.getSecret(VAULT_URLS[scope], key)


class _DBUtils:
    fs = notebookutils.fs
    notebook = notebookutils.notebook
    secrets = _Secrets()


dbutils = _DBUtils()
"""

_HEADERS = {"# Databricks notebook source": "#", "-- Databricks notebook source": "--"}
_MAGIC_CELLS = {
    "sql": "%%sql",
    "sh": "%%sh",
    "scala": "%%spark",
    "r": "%%sparkr",
}
_REVIEW_PATTERNS = (
    (r"dbfs:/|/dbfs/|/mnt/", "DBFS or mount path; point it at OneLake Files/"),
    (r"spark\.databricks\.", "Databricks Spark setting; check the Fabric name"),
    (r"^\s*%conda\b", "%conda install; use an Environment file"),
    (r"^\s*%fs\b", "%fs magic; use notebookutils.fs"),
    (r"/Workspace/", "workspace path; use Fabric Git integration paths"),
)


@dataclass
class Cell:
    kind: str  # "code" or "markdown"
    source: str
    line: int = 1  # first line in the source file
    index: int = 0  # cell number, for .ipynb input


@dataclass
class Review:
    file: str
    where: str
    note: str


@dataclass
class Converted:
    cells: list[Cell]
    reviews: list[Review] = field(default_factory=list)
    parameters: dict[str, str] = field(default_factory=dict)


# --------------------------------------------------------------------- reading
def _magic_cell(language: str, body: str, line: int) -> Cell:
    if language == "md":
        return Cell("markdown", body.strip(), line)
    magic = _MAGIC_CELLS.get(language)
    if magic:
        return Cell("code", f"{magic}\n{body.strip()}", line)
    return Cell("code", f"%{language} {body}".strip(), line)


def _cell_from_lines(lines: list[tuple[int, str]], comment: str, sql: bool) -> Cell:
    while lines and not lines[0][1].strip():
        lines = lines[1:]
    start = lines[0][0]
    body = [text for _, text in lines]
    prefix = f"{comment} MAGIC"
    if body[0].startswith(prefix):
        stripped = "\n".join(t.removeprefix(prefix)[1:] for t in body).strip()
        match = re.match(r"%(\w+)[ \t]*\n?(.*)", stripped, re.DOTALL)
        if match and match.group(1) not in ("pip", "run", "conda", "fs"):
            if match.group(1) == "python":
                return Cell("code", match.group(2).strip(), start)
            return _magic_cell(match.group(1), match.group(2), start)
        return Cell("code", stripped, start)
    text = "\n".join(body).rstrip()
    if sql:
        return Cell("code", f"%%sql\n{text}", start)
    return Cell("code", text, start)


def parse_source(text: str) -> list[Cell]:
    """Split a ``.py`` or ``.sql`` export at its ``COMMAND`` markers."""
    lines = text.lstrip("\ufeff").splitlines()
    comment = _HEADERS.get(lines[0].strip()) if lines else None
    sql = comment == "--" or (comment is None and text.lstrip().startswith("--"))
    comment = comment or ("--" if sql else "#")
    groups: list[list[tuple[int, str]]] = [[]]
    for number, line in enumerate(lines, 1):
        if number == 1 and line.strip() in _HEADERS:
            continue
        if line.startswith(f"{comment} COMMAND ----------"):
            groups.append([])
        elif not line.startswith(f"{comment} DBTITLE "):
            groups[-1].append((number, line))
    return [
        _cell_from_lines(g, comment, sql)
        for g in groups
        if any(text.strip() for _, text in g)
    ]


def parse_ipynb(text: str) -> list[Cell]:
    try:
        cells = json.loads(text)["cells"]
    except (ValueError, KeyError, TypeError) as exc:
        raise cli.CliError(f"Not a notebook file: {exc}") from exc
    parsed = []
    for number, cell in enumerate(cells, 1):
        source = "".join(cell.get("source", []))
        magic = re.match(r"%(sql|md|sh|scala|r)\b[ \t]*\n?(.*)", source, re.DOTALL)
        if cell.get("cell_type") != "code":
            parsed.append(Cell("markdown", source, index=number))
        elif magic:
            converted = _magic_cell(magic.group(1), magic.group(2), 1)
            converted.index = number
            parsed.append(converted)
        else:
            parsed.append(Cell("code", source, index=number))
    return parsed


# ------------------------------------------------------------------- rewriting
def _call_end(tokens: list[tokenize.TokenInfo], start: int) -> int | None:
    """Index of the parenthesis that closes the one at ``start``."""
    depth = 0
    for index in range(start, len(tokens)):
        if tokens[index].string in ("(", "[", "{"):
            depth += 1
        elif tokens[index].string in (")", "]", "}"):
            depth -= 1
            if depth == 0:
                return index
    return None


def _literal_args(call: str) -> list[str | None]:
    """Name and default of a widget call; ``None`` where not a string literal."""
    node = ast.parse(call, mode="eval").body
    values: dict[int, Any] = dict(enumerate(node.args))
    for item in node.keywords:
        position = {"name": 0, "defaultValue": 1}.get(item.arg or "")
        if position is not None:
            values[position] = item.value
    result: list[str | None] = []
    for position in (0, 1):
        value = values.get(position)
        literal = isinstance(value, ast.Constant) and isinstance(value.value, str)
        result.append(value.value if literal else None)
    return result


class _Rewriter:
    def __init__(self, filename: str, apply_shim: bool) -> None:
        self.filename = filename
        self.apply_shim = apply_shim
        self.result = Converted([])
        self.scopes: list[str] = []
        self.needs_shim = False
        self.needs_import = False

    def review(self, cell: Cell, line: int, note: str) -> None:
        where = (
            f"cell {cell.index} line {line}"
            if cell.index
            else f"line {cell.line + line - 1}"
        )
        self.result.reviews.append(Review(self.filename, where, note))

    def code(self, cell: Cell) -> str:
        source = cell.source
        for number, line in enumerate(source.splitlines(), 1):
            for pattern, note in _REVIEW_PATTERNS:
                if re.search(pattern, line):
                    self.review(cell, number, note)
        if source.startswith("%%"):
            return source
        # IPython line magics are not Python; blank them so tokenizing works.
        plain = "\n".join(
            "" if line.lstrip().startswith(("%", "!")) else line
            for line in source.split("\n")
        )
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(plain).readline))
        except (tokenize.TokenError, SyntaxError) as exc:
            self.review(cell, 1, f"could not tokenize, left unchanged: {exc}")
            return source
        offsets = [0]
        for line in source.split("\n"):
            offsets.append(offsets[-1] + len(line) + 1)

        def offset(position: tuple[int, int]) -> int:
            return offsets[position[0] - 1] + position[1]

        edits: list[tuple[int, int, str]] = []
        for i, token in enumerate(tokens):
            if token.type != tokenize.NAME or token.string != "dbutils":
                continue
            if i and tokens[i - 1].string == ".":
                continue
            edit = self._call(cell, source, tokens, i, offset)
            if edit:
                edits.append(edit)
        applied_from = len(source) + 1
        for start, end, new in sorted(edits, reverse=True):
            if end <= applied_from:  # skip a call nested inside one already replaced
                source = source[:start] + new + source[end:]
                applied_from = start
        return source

    def _call(self, cell, source, tokens, i, offset):
        """Handle one ``dbutils`` name. Return ``(start, end, replacement)``."""
        line = tokens[i].start[0]
        names = [t.string for t in tokens[i + 1 : i + 5]]
        if len(names) < 4 or names[0] != "." or names[2] != ".":
            self.review(cell, line, "unmapped use of `dbutils`")
            self.needs_shim = True
            return None
        module, method = names[1], names[3]
        start = offset(tokens[i].start)
        if (module == "fs" and method in FS_METHODS) or (
            module == "notebook" and method in NOTEBOOK_METHODS
        ):
            self.needs_import = True
            return (start, offset(tokens[i].end), "notebookutils")
        open_at = i + 5
        is_call = open_at < len(tokens) and tokens[open_at].string == "("
        close_at = _call_end(tokens, open_at) if is_call else None
        name = f"dbutils.{module}.{method}"
        if module == "secrets" and method == "get" and close_at is not None:
            self.needs_shim = True
            call = source[start : offset(tokens[close_at].end)]
            scope = re.search(r"\(\s*(?:scope\s*=\s*)?[\"']([^\"']+)[\"']", call)
            if scope:
                self.scopes.append(scope.group(1))
            self.review(
                cell,
                line,
                f"{name}: set the Key Vault URL for scope "
                f"`{scope.group(1) if scope else '(not a literal)'}`"
                + ("" if self.apply_shim else " (run with --apply-shim)"),
            )
            return None
        if module == "widgets" and close_at is not None:
            end = offset(tokens[close_at].end)
            return self._widget(cell, line, method, source[start:end], start, end)
        self.review(cell, line, f"unmapped call `{name}`")
        self.needs_shim = True
        return None

    def _widget(self, cell, line, method, call, start, end):
        try:
            name, default = _literal_args(call)
        except SyntaxError:
            name, default = None, None
        usable = name and name.isidentifier() and not keyword.iskeyword(name)
        if method == "get" and usable:
            self.result.parameters.setdefault(name, "")
            self.review(cell, line, f"widget `{name}` read is now a parameter")
            return (start, end, name)
        if method in WIDGET_CREATORS and usable:
            self.result.parameters[name] = default or ""
            self.review(
                cell,
                line,
                f"widget `{name}` moved to the parameter cell"
                + ("" if default is not None else "; its default is not a literal"),
            )
            return (start, end, "None")
        if method in ("remove", "removeAll"):
            self.review(cell, line, f"widget call `{method}` removed")
            return (start, end, "None")
        self.review(cell, line, f"unmapped widget call `dbutils.widgets.{method}`")
        return None


def convert(cells: list[Cell], filename: str, apply_shim: bool) -> Converted:
    """Rewrite one notebook's cells."""
    rewriter = _Rewriter(filename, apply_shim)
    rewritten = [
        Cell(c.kind, rewriter.code(c), c.line, c.index) if c.kind == "code" else c
        for c in cells
    ]
    result = rewriter.result
    head: list[Cell] = []
    if result.parameters:
        lines = [f"{k} = {v!r}" for k, v in result.parameters.items()]
        head.append(Cell("code", "\n".join(lines), index=-1))  # tagged below
    if apply_shim and rewriter.needs_shim:
        scopes = "".join(
            f'    {s!r}: "https://<vault-name>.vault.azure.net/",\n'
            for s in dict.fromkeys(rewriter.scopes)
        )
        head.append(Cell("code", SHIM % scopes))
    elif rewriter.needs_import:
        head.append(Cell("code", "import notebookutils"))
    result.cells = head + rewritten
    for number, cell in enumerate(result.cells, 1):
        if cell.kind != "code" or cell.source.startswith("%%"):
            continue
        plain = "\n".join(
            "pass" if x.startswith(("%", "!")) else x for x in cell.source.split("\n")
        )
        try:
            compile(plain, filename, "exec")
        except SyntaxError as exc:
            result.reviews.append(
                Review(
                    filename,
                    f"output cell {number} line {exc.lineno}",
                    f"does not compile: {exc.msg}",
                )
            )
    return result


def to_ipynb(cells: list[Cell]) -> str:
    out = []
    for cell in cells:
        item: dict[str, Any] = {
            "cell_type": cell.kind,
            "metadata": {"tags": ["parameters"]} if cell.index == -1 else {},
            "source": cell.source.splitlines(keepends=True),
        }
        if cell.kind == "code":
            item |= {"execution_count": None, "outputs": []}
        out.append(item)
    notebook = {
        "cells": out,
        "metadata": {"language_info": {"name": "python"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    return json.dumps(notebook, indent=1) + "\n"


def mock_exports() -> dict[str, str]:
    """One export of each kind."""
    python = """\
# Databricks notebook source
# MAGIC %md
# MAGIC ## Bronze slot load

# COMMAND ----------

dbutils.widgets.text("run_date", "2026-12-01", "Run date")
run_date = dbutils.widgets.get("run_date")
password = dbutils.secrets.get(scope="casino-kv", key="sql-password")

# COMMAND ----------

# dbutils.fs.ls in a comment stays as it is
files = dbutils.fs.ls("/mnt/raw/slots")
dbutils.library.restartPython()
dbutils.notebook.exit("done")

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT COUNT(*) FROM main.bronze.slot_telemetry
"""
    sql = """\
-- Databricks notebook source
SELECT machine_id, SUM(coin_in) FROM main.silver.slots GROUP BY machine_id
"""
    ipynb = json.dumps(
        {"cells": [{"cell_type": "code", "source": ["display(dbutils.fs.ls('/'))"]}]}
    )
    return {
        "etl/bronze_slots.py": python,
        "reports/rollup.sql": sql,
        "explore.ipynb": ipynb,
    }


def read_exports(folder: Path) -> dict[str, str]:
    if not folder.is_dir():
        raise cli.CliError(f"No such folder: {folder}")
    found = {
        p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8-sig")
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p.suffix.lower() in (".py", ".sql", ".ipynb")
    }
    if not found:
        raise cli.CliError(f"No .py, .sql or .ipynb files under {folder}")
    return found


def migrate(exports: dict[str, str], target: Path, apply_shim: bool) -> list[Review]:
    reviews: list[Review] = []
    used: set[str] = set()
    for name, text in exports.items():
        path = Path(name)
        try:
            cells = (
                parse_ipynb(text)
                if path.suffix.lower() == ".ipynb"
                else parse_source(text)
            )
        except cli.CliError as exc:
            reviews.append(Review(name, "file", f"not converted: {exc}"))
            continue
        result = convert(cells, name, apply_shim)
        out = path.with_suffix(".ipynb").as_posix()
        if out.lower() in used:
            out = f"{path.with_suffix('').as_posix()}_{path.suffix[1:]}.ipynb"
        used.add(out.lower())
        outputs.write_text(target / out, to_ipynb(result.cells))
        reviews += result.reviews
    return reviews


def _build_parser():
    parser = cli.build_parser(
        "Rewrite exported Databricks notebooks for Fabric.", live_path=False
    )
    parser.add_argument("--source-export", help="Folder of exported notebooks.")
    parser.add_argument("--target-dir", default="./fabric-notebooks/")
    parser.add_argument(
        "--apply-shim",
        action="store_true",
        help="Add a dbutils shim where a notebook still uses dbutils.",
    )
    return parser


def _run(args) -> int:
    cli.require_args(args, "source_export")
    exports = (
        mock_exports() if args.mock_mode else read_exports(Path(args.source_export))
    )
    target = Path(args.target_dir)
    reviews = migrate(exports, target, args.apply_shim)
    table = outputs.markdown_table(
        ["File", "Where", "What to check"],
        [(r.file, r.where, r.note) for r in reviews],
    )
    outputs.write_markdown(target / "manual-review.md", ["# Manual review", "", table])
    print(f"{len(exports)} notebooks read, {len(reviews)} items in manual-review.md")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
