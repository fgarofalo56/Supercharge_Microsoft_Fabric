"""Tutorial 44: translate BigQuery Standard SQL to Fabric Warehouse T-SQL.

The rules are the README's dialect tables. This is a tokenising rewriter, not a
parser: what it recognises as outside the rules is left in place with a
``/* REVIEW: ... */`` comment. Run every translated file against the Warehouse.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

_TOKEN = re.compile(
    r"""
     (?P<comment>--[^\n]*|\#[^\n]*|/\*.*?\*/)
    |(?P<string>(?:[rRbB]{1,2})?(?:'''.*?'''|\"\"\".*?\"\"\"
        |'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"))
    |(?P<quoted>`[^`]*`)
    |(?P<number>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)
    |(?P<word>[^\W\d]\w*)
    |(?P<space>\s+)
    |(?P<punct><=|>=|<>|!=|\|\||/\*|.)
    """,
    re.S | re.X,
)

TYPE_MAP = {
    "INT64": "BIGINT",
    "FLOAT64": "FLOAT",
    "NUMERIC": "DECIMAL(38,9)",
    "BIGNUMERIC": "DECIMAL(38,9)",
    "STRING": "VARCHAR(MAX)",
    "BYTES": "VARBINARY(MAX)",
    "BOOL": "BIT",
    "TIMESTAMP": "DATETIME2(6)",  # holds UTC; Warehouse has no datetimeoffset
    "DATETIME": "DATETIME2(6)",
    "DATE": "DATE",
}
BIGNUMERIC_REASON = "BIGNUMERIC has 38 decimal places and a wider range; check values"
FORMAT_CODES = {"Y": "yyyy", "m": "MM", "d": "dd", "H": "HH", "M": "mm", "S": "ss"}

# Words that can stand before "(" without being a function call.
_KEYWORDS = frozenset(
    [
        "ALL",
        "AND",
        "ANY",
        "APPLY",
        "AS",
        "BETWEEN",
        "BY",
        "CASE",
        "CHAR",
        "CROSS",
        "DATETIME2",
        "DECIMAL",
        "DISTINCT",
        "ELSE",
        "EXCEPT",
        "EXISTS",
        "FROM",
        "HAVING",
        "IN",
        "IS",
        "JOIN",
        "LIKE",
        "NOT",
        "ON",
        "OPENJSON",
        "OPTIONS",
        "OR",
        "OVER",
        "QUALIFY",
        "RETURN",
        "RETURNS",
        "SELECT",
        "SET",
        "THEN",
        "UNION",
        "VALUES",
        "VARBINARY",
        "VARCHAR",
        "WHEN",
        "WHERE",
        "WITH",
    ]
)
# Functions the README marks "Direct", plus the standard aggregates and windows.
_DIRECT = frozenset(
    [
        "ABS",
        "APPROX_COUNT_DISTINCT",
        "AVG",
        "COALESCE",
        "CONCAT",
        "COUNT",
        "DENSE_RANK",
        "FIRST_VALUE",
        "LAG",
        "LAST_VALUE",
        "LEAD",
        "LOWER",
        "MAX",
        "MIN",
        "NTILE",
        "NULLIF",
        "RANK",
        "ROW_NUMBER",
        "SUM",
        "UPPER",
    ]
)
_BOOLEAN_CONTEXT = {"WHERE", "AND", "OR", "NOT", "ON", "WHEN", "HAVING", "QUALIFY", "("}
_WORD_REASONS = {
    "LIMIT": "no LIMIT in T-SQL; use TOP or OFFSET FETCH",
    "INTERVAL": "INTERVAL is only translated inside DATE_ADD",
    "TRUE": "T-SQL has no TRUE literal; use 1",
    "FALSE": "T-SQL has no FALSE literal; use 0",
    "TEMP": "temporary objects differ",
    "OPTIONS": "BigQuery OPTIONS has no equivalent",
    "CLUSTER": "CLUSTER BY is not translated",
    "DECLARE": "scripting differs",
    "EXECUTE": "scripting differs",
    "ASSERT": "ASSERT has no equivalent",
    "ARRAY": "no ARRAY type in Warehouse; store as JSON and use OPENJSON",
}


@dataclass
class Token:
    kind: str
    text: str


@dataclass
class Group:
    children: list
    closed: bool = True


def _parse(sql: str) -> list:
    root: list = []
    stack: list[Group] = []
    current = root
    for match in _TOKEN.finditer(sql):
        kind, text = match.lastgroup, match.group()
        if text == "(":
            group = Group([], closed=False)
            current.append(group)
            stack.append(group)
            current = group.children
        elif text == ")" and stack:
            stack.pop().closed = True
            current = stack[-1].children if stack else root
        else:
            current.append(Token(kind, text))
    return root


def _significant(node) -> bool:
    return isinstance(node, Group) or node.kind not in ("space", "comment")


def _word(node) -> str:
    return node.text.upper() if isinstance(node, Token) and node.kind == "word" else ""


def _step(nodes: list, index: int, step: int) -> int | None:
    """Index of the next significant node before (-1) or after (1) ``index``."""
    index += step
    while 0 <= index < len(nodes):
        if _significant(nodes[index]):
            return index
        index += step
    return None


def _split(nodes: list, separator: str) -> list[list]:
    parts: list[list] = [[]]
    for node in nodes:
        is_sep = isinstance(node, Token) and node.text.upper() == separator
        if is_sep and node.kind in ("punct", "word"):
            parts.append([])
        else:
            parts[-1].append(node)
    return parts


class Translator:
    """Translate one SQL text. ``findings`` collects the review reasons."""

    def __init__(self) -> None:
        self.findings: list[str] = []

    def translate(self, sql: str) -> str:
        return self._render(_parse(sql), 0)

    def review(self, reason: str) -> str:
        self.findings.append(reason)
        return f"/* REVIEW: {reason} */"

    def _flag(self, text: str, reason: str) -> str:
        return f"{text} {self.review(reason)}"

    # -------------------------------------------------------------- rendering
    def _render(self, nodes: list, depth: int) -> str:
        out: list[str] = []
        index = 0
        while index < len(nodes):
            node = nodes[index]
            if isinstance(node, Group):
                inner = self._render(node.children, depth + 1)
                out.append(f"({inner})" if node.closed else f"({inner}")
                if not node.closed:
                    out.append(self.review("unbalanced parenthesis"))
            elif node.kind == "word":
                index = self._render_word(nodes, index, out, depth)
            else:
                out.append(self._render_token(node, depth))
            index += 1
        return "".join(out)

    def _render_token(self, token: Token, depth: int) -> str:
        text = token.text
        if token.kind == "comment":
            if text.startswith("/*"):
                return text
            body = text[2 if text.startswith("--") else 1 :]
            # Inside parentheses the arguments may be rejoined on one line.
            return f"/*{body.replace('*/', '* /')} */" if depth else f"--{body}"
        if token.kind == "string":
            return self._string(text)
        if token.kind == "quoted":
            return self._quoted(text[1:-1])
        if text == "||":
            return self._flag(text, "string concatenation: use CONCAT")
        if text == "/":
            return self._flag(text, "/ truncates integers in T-SQL, not in BigQuery")
        if text == "[":
            return self._flag(text, "array subscript or literal is not translated")
        if text in ("'", '"', "`", "/*"):
            return self._flag(text, "unterminated quote or comment")
        return text

    def _string(self, text: str) -> str:
        prefix = text[: len(text) - len(text.lstrip("rRbB"))].lower()
        body = text[len(prefix) :]
        triple = body.startswith(("'''", '"""'))
        inner = body[3:-3] if triple else body[1:-1]
        if "b" in prefix or triple or ("\\" in inner and "r" not in prefix):
            return self._flag(text, "string literal needs rewriting for T-SQL")
        if body[0] == "'" and not prefix:
            return text
        escaped = inner.replace("'", "''")
        return f"'{escaped}'"

    def _quoted(self, name: str) -> str:
        parts = [p.replace("]", "]]") for p in name.split(".")]
        text = ".".join(f"[{p}]" for p in parts)
        if len(parts) > 2:
            return self._flag(text, "three-part name: map the project to a warehouse")
        return text

    def _render_word(self, nodes: list, index: int, out: list[str], depth: int) -> int:
        """Append the translation of the word at ``index``; return the last used."""
        word = nodes[index].text
        upper = word.upper()
        after = _step(nodes, index, 1)
        before = _step(nodes, index, -1)
        follower = nodes[after] if after is not None else None
        leader = nodes[before] if before is not None else None
        leader_text = leader.text if isinstance(leader, Token) else ""
        dotted = leader_text == "."

        if isinstance(follower, Group):
            if self._is_table_name(nodes, index):
                out.append(word)
                if self._declares_table(nodes, index):
                    out.extend(n.text for n in nodes[index + 1 : after])
                    out.append(self._columns(follower, depth))
                    return after
                return index
            if upper == "EXCEPT" and leader_text == "*":
                out.append(self._flag(word, "SELECT * EXCEPT: list the columns"))
                return index
            if upper not in _KEYWORDS:
                if dotted:
                    out.append(self._flag(word, f"no rule for function {upper}"))
                    return index
                context = _word(leader) or leader_text
                if before is None and depth:
                    context = "("
                out.append(self._call(upper, word, follower, context, out, depth))
                return after
        if upper in ("CURRENT_DATE", "CURRENT_TIMESTAMP") and not dotted:
            out.append(self._now(upper))
        elif upper == "SAFE" and getattr(follower, "text", "") == ".":
            out.append(self._flag(word, "SAFE. prefix has no equivalent"))
        elif upper in ("DATE", "TIMESTAMP", "DATETIME") and (
            isinstance(follower, Token) and follower.kind == "string"
        ):
            out.append(self._flag(word, f"typed literal: use CAST(... AS {upper})"))
        elif (
            upper == "BY"
            and _word(leader) == "GROUP"
            and isinstance(follower, Token)
            and follower.kind == "number"
        ):
            out.append(self._flag(word, "GROUP BY position: name the columns"))
        elif upper == "DISTINCT" and _word(leader) in ("UNION", "EXCEPT", "INTERSECT"):
            out.append(self._flag(word, "set operator DISTINCT is implicit in T-SQL"))
        elif upper == "FUNCTION" and _word(leader) in ("CREATE", "TEMP", "REPLACE"):
            out.append(self._flag(word, "rewrite the function signature for T-SQL"))
        elif upper in _WORD_REASONS and not dotted:
            out.append(self._flag(word, _WORD_REASONS[upper]))
        else:
            out.append(word)
        return index

    @staticmethod
    def _name_start(nodes: list, index: int) -> int | None:
        """Index of the node before the dotted name that ends at ``index``."""
        before = _step(nodes, index, -1)
        while before is not None and getattr(nodes[before], "text", "") in (".", "-"):
            part = _step(nodes, before, -1)
            before = None if part is None else _step(nodes, part, -1)
        return before

    def _is_table_name(self, nodes: list, index: int) -> bool:
        before = self._name_start(nodes, index)
        names_table = before is not None and _word(nodes[before]) in (
            "INTO",
            "TABLE",
            "VIEW",
            "EXISTS",
        )
        return names_table and _word(nodes[index]) not in _KEYWORDS

    def _declares_table(self, nodes: list, index: int) -> bool:
        before = self._name_start(nodes, index)
        return before is not None and _word(nodes[before]) in ("TABLE", "EXISTS")

    def _columns(self, group: Group, depth: int) -> str:
        """Map the type word of each column in a CREATE TABLE list."""
        entries = []
        for entry in _split(group.children, ","):
            words = [i for i, n in enumerate(entry) if _significant(n)]
            if len(words) > 1:
                kind = _word(entry[words[1]])
                if kind in TYPE_MAP:
                    text = TYPE_MAP[kind]
                    if kind == "BIGNUMERIC":
                        text = self._flag(text, BIGNUMERIC_REASON)
                    entry = list(entry)
                    entry[words[1]] = Token("punct", text)
            entries.append(self._render(entry, depth + 1))
        return f"({','.join(entries)})"

    def _now(self, name: str) -> str:
        if name == "CURRENT_DATE":
            return "CAST(SYSUTCDATETIME() AS DATE)"
        return "SYSUTCDATETIME()"

    # -------------------------------------------------------------- functions
    def _call(
        self,
        name: str,
        word: str,
        group: Group,
        context: str,
        out: list[str],
        depth: int,
    ) -> str:
        raw = _split(group.children, ",") if group.children else []
        if name in ("CAST", "SAFE_CAST") and len(raw) == 1:
            return self._cast(name, raw[0], depth)
        if name == "EXTRACT" and len(raw) == 1:
            return self._extract(word, raw[0], depth)
        # Render each node once, so findings are not counted twice.
        mark = len(self.findings)
        args = [self._render(a, depth + 1).strip() for a in raw]
        unchanged = f"{word}({', '.join(args)})"
        if name == "UNNEST" and len(args) == 1:
            return self._unnest(args[0], out)
        rule = getattr(self, f"_fn_{name.lower()}", None)
        if rule:
            result = rule(args, raw)
            if result is None:
                return self._flag(unchanged, f"{name} form is outside the rules")
            boolean = name in ("STARTS_WITH", "ENDS_WITH", "REGEXP_CONTAINS")
            if boolean and context not in _BOOLEAN_CONTEXT:
                result = self._flag(result, "boolean value: wrap in CASE WHEN")
            return result
        del self.findings[mark:]
        text = f"{word}({self._render(group.children, depth + 1)})"
        if name in _DIRECT:
            return text
        return self._flag(text, f"no rule for function {name}")

    def _cast(self, name: str, nodes: list, depth: int) -> str:
        target = "CAST" if name == "CAST" else "TRY_CAST"
        cut = max((i for i, n in enumerate(nodes) if _word(n) == "AS"), default=None)
        if cut is None:
            text = f"{name}({self._render(nodes, depth + 1)})"
            return self._flag(text, "CAST without AS")
        value = self._render(nodes[:cut], depth + 1).strip()
        rest = [n for n in nodes[cut + 1 :] if _significant(n)]
        kind = _word(rest[0]) if rest else ""
        reason = BIGNUMERIC_REASON if kind == "BIGNUMERIC" else ""
        if len(rest) == 1 and kind in TYPE_MAP:
            sql_type = TYPE_MAP[kind]
        elif (
            len(rest) == 2
            and kind in ("NUMERIC", "BIGNUMERIC")
            and isinstance(rest[1], Group)
        ):
            size = self._render(rest[1].children, depth + 1).replace(" ", "")
            sql_type = f"DECIMAL({size})"
            precision = size.split(",")[0]
            if not precision.isdigit() or int(precision) > 38:
                reason = "Warehouse decimal precision is at most 38"
        else:
            sql_type = self._render(nodes[cut + 1 :], depth + 1).strip()
            reason = f"no type rule for {kind or 'this type'}"
        result = f"{target}({value} AS {sql_type})"
        return self._flag(result, reason) if reason else result

    def _extract(self, word: str, nodes: list, depth: int) -> str:
        parts = _split(nodes, "FROM")
        part = [n for n in parts[0] if _significant(n)]
        name = _word(part[0]) if len(part) == 1 else ""
        same = ("YEAR", "QUARTER", "MONTH", "DAY", "HOUR", "MINUTE", "SECOND")
        zoned = any(_word(n) == "ZONE" for n in nodes)
        known = (*same, "DAYOFYEAR", "DAYOFWEEK")
        if len(parts) != 2 or name not in known or zoned:
            text = f"{word}({self._render(nodes, depth + 1)})"
            return self._flag(text, "EXTRACT form is outside the rules")
        source = self._render(parts[1], depth + 1).strip()
        if name == "DAYOFWEEK":
            return self._flag(
                f"DATEPART(WEEKDAY, {source})",
                "weekday numbering depends on @@DATEFIRST",
            )
        return f"DATEPART({name}, {source})"

    def _unnest(self, array: str, out: list[str]) -> str:
        """``FROM t, UNNEST(x)`` or ``CROSS JOIN UNNEST(x)`` becomes CROSS APPLY."""
        seen = [i for i, text in enumerate(out) if text.strip()]
        if seen and out[seen[-1]] == ",":
            out[seen[-1]] = " CROSS APPLY"
        elif seen and out[seen[-1]].upper() == "JOIN":
            out[seen[-1]] = "APPLY"
        return self._flag(
            f"OPENJSON({array})", "UNNEST: add a WITH (column type path) list"
        )

    def _fn_date_add(self, args, raw):
        if len(raw) != 2:
            return None
        nodes = raw[1]
        seen = [i for i, n in enumerate(nodes) if _significant(n)]
        if len(seen) < 3 or _word(nodes[seen[0]]) != "INTERVAL":
            return None
        part = _word(nodes[seen[-1]])
        if not part:
            return None
        # args[1] is "INTERVAL n PART /* REVIEW */"; rebuild n from its nodes.
        self.findings.remove(_WORD_REASONS["INTERVAL"])
        amount = self._render(nodes[seen[0] + 1 : seen[-1]], 1).strip()
        return f"DATEADD({part}, {amount}, {args[0]})"

    def _fn_date_diff(self, args, raw):
        if len(args) != 3:
            return None
        part = args[2].upper()
        if part not in ("YEAR", "QUARTER", "MONTH", "WEEK", "DAY"):
            return None
        return f"DATEDIFF({part}, {args[1]}, {args[0]})"

    def _fn_date_trunc(self, args, raw):
        if len(args) != 2:
            return None
        part = args[1].upper()
        if part == "ISOWEEK":
            return f"DATETRUNC(ISO_WEEK, {args[0]})"
        if part == "WEEK":
            return self._flag(
                f"DATETRUNC(WEEK, {args[0]})", "week start depends on @@DATEFIRST"
            )
        units = ("YEAR", "QUARTER", "MONTH", "DAY", "HOUR", "MINUTE", "SECOND")
        return f"DATETRUNC({part}, {args[0]})" if part in units else None

    _fn_timestamp_trunc = _fn_date_trunc

    def _fn_current_date(self, args, raw):
        return None if args else self._now("CURRENT_DATE")

    def _fn_current_timestamp(self, args, raw):
        return None if args else self._now("CURRENT_TIMESTAMP")

    def _fn_last_day(self, args, raw):
        if len(args) == 1 or (len(args) == 2 and args[1].upper() == "MONTH"):
            return f"EOMONTH({args[0]})"
        return None

    def _fn_unix_seconds(self, args, raw):
        if len(args) != 1:
            return None
        return f"DATEDIFF_BIG(SECOND, '1970-01-01', {args[0]})"

    def _parse_text(self, args, iso: str, iso_sql: str, sql_type: str):
        if len(args) != 2:
            return None
        if args[0] == f"'{iso}'":
            return iso_sql.format(args[1])
        return self._flag(
            f"TRY_PARSE({args[1]} AS {sql_type} USING 'en-US')",
            "check the format string",
        )

    def _fn_parse_date(self, args, raw):
        return self._parse_text(args, "%Y-%m-%d", "CONVERT(DATE, {}, 23)", "DATE")

    def _fn_parse_timestamp(self, args, raw):
        return self._parse_text(
            args, "%Y-%m-%d %H:%M:%S", "TRY_CAST({} AS DATETIME2(6))", "DATETIME2(6)"
        )

    def _fn_format_date(self, args, raw):
        if len(args) != 2 or not re.fullmatch(r"'(%[YmdHMS]|[-:/. ])+'", args[0]):
            return None
        pattern = re.sub(r"%(\w)", lambda m: FORMAT_CODES[m[1]], args[0])
        return f"FORMAT({args[1]}, {pattern})"

    _fn_format_timestamp = _fn_format_date

    def _fn_if(self, args, raw):
        return f"IIF({', '.join(args)})" if len(args) == 3 else None

    def _fn_ifnull(self, args, raw):
        return f"COALESCE({args[0]}, {args[1]})" if len(args) == 2 else None

    def _fn_safe_divide(self, args, raw):
        if len(args) != 2:
            return None
        top, bottom = args
        return (
            f"CASE WHEN ({bottom}) = 0 THEN NULL "
            f"ELSE CAST({top} AS FLOAT) / ({bottom}) END"
        )

    def _fn_mod(self, args, raw):
        return f"(({args[0]}) % ({args[1]}))" if len(args) == 2 else None

    def _fn_countif(self, args, raw):
        if len(args) != 1:
            return None
        return f"SUM(CASE WHEN {args[0]} THEN 1 ELSE 0 END)"

    def _fn_any_value(self, args, raw):
        return f"MIN({args[0]})" if len(args) == 1 else None

    def _fn_approx_quantiles(self, args, raw):
        return self._flag(
            f"APPROX_QUANTILES({', '.join(args)})",
            "returns an array; rewrite with PERCENTILE_CONT and compare values",
        )

    def _fn_string_agg(self, args, raw):
        modifiers = ("ORDER", "LIMIT", "DISTINCT")
        if not 1 <= len(args) <= 2 or any(
            _word(n) in modifiers for a in raw for n in a
        ):
            return None
        delimiter = args[1] if len(args) == 2 else "','"
        return f"STRING_AGG({args[0]}, {delimiter})"

    def _fn_array_to_string(self, args, raw):
        if len(args) != 2:
            return None
        return self._flag(
            f"(SELECT STRING_AGG(value, {args[1]}) FROM OPENJSON({args[0]}))",
            "array must be stored as JSON; element order is not guaranteed",
        )

    def _fn_split(self, args, raw):
        if not 1 <= len(args) <= 2:
            return None
        delimiter = args[1] if len(args) == 2 else "','"
        return self._flag(
            f"STRING_SPLIT({args[0]}, {delimiter})", "returns a table, not an array"
        )

    def _fn_struct(self, args, raw):
        return self._flag(
            f"STRUCT({', '.join(args)})",
            "no STRUCT type; flatten to columns or store as JSON",
        )

    def _fn_length(self, args, raw):
        if len(args) != 1:
            return None
        return self._flag(f"LEN({args[0]})", "LEN ignores trailing spaces")

    def _fn_trim(self, args, raw):
        return f"TRIM({args[0]})" if len(args) == 1 else None

    def _fn_round(self, args, raw):
        return f"ROUND({', '.join(args)})" if len(args) == 2 else None

    def _fn_lpad(self, args, raw):
        if len(args) != 3:
            return None
        value, size, pad = args
        return self._flag(
            f"RIGHT(REPLICATE({pad}, {size}) + {value}, {size})",
            "differs when the value is longer than the width or the pad repeats",
        )

    @staticmethod
    def _plain(literal: str) -> str | None:
        """The text of a literal with no LIKE wildcards, else None."""
        match = re.fullmatch(r"'([^'%_\[\]]*)'", literal)
        return match[1] if match else None

    def _fn_starts_with(self, args, raw):
        text = self._plain(args[1]) if len(args) == 2 else None
        return None if text is None else f"{args[0]} LIKE '{text}%'"

    def _fn_ends_with(self, args, raw):
        text = self._plain(args[1]) if len(args) == 2 else None
        return None if text is None else f"{args[0]} LIKE '%{text}'"

    def _fn_regexp_contains(self, args, raw):
        if len(args) != 2:
            return None
        match = re.fullmatch(r"'(\^?)([A-Za-z0-9 ,:/-]*)(\$?)'", args[1])
        if not match:
            return self._flag(
                f"REGEXP_CONTAINS({args[0]}, {args[1]})", "regular expression"
            )
        start, text, end = match.groups()
        pattern = ("" if start else "%") + text + ("" if end else "%")
        return f"{args[0]} LIKE '{pattern}'"

    def _fn_regexp_extract(self, args, raw):
        return self._flag(f"REGEXP_EXTRACT({', '.join(args)})", "use a notebook UDF")

    def _fn_regexp_replace(self, args, raw):
        return self._flag(
            f"REGEXP_REPLACE({', '.join(args)})",
            "regex functions are preview in Warehouse; check or use a notebook",
        )


def translate(sql: str) -> tuple[str, list[str]]:
    """Return the T-SQL text and the review reasons."""
    translator = Translator()
    return translator.translate(sql), translator.findings


MOCK_SQL = {
    "daily_sales.sql": """\
-- Daily sales per customer
SELECT customer_id,
       DATE_TRUNC(order_date, MONTH) AS month,
       SAFE_DIVIDE(SUM(amount), COUNT(*)) AS average_amount,
       COUNTIF(status = 'DATE_DIFF(') AS odd_rows
FROM `warehouse.orders`
WHERE DATE_DIFF(CURRENT_DATE(), order_date, DAY) <= 30
GROUP BY customer_id, DATE_TRUNC(order_date, MONTH);
""",
    "quantiles.sql": """\
SELECT APPROX_QUANTILES(amount, 100) AS percentiles
FROM `warehouse.orders`;
""",
}


def _build_parser():
    parser = cli.build_parser(
        "Translate BigQuery Standard SQL files to Fabric T-SQL.", live_path=False
    )
    parser.add_argument("--source-sql-folder", help="Folder of BigQuery .sql files.")
    parser.add_argument("--output-tsql-folder", default="./fabric-tsql/")
    parser.add_argument("--dialect", default="bigquery", choices=("bigquery",))
    parser.add_argument(
        "--target", default="fabric-warehouse", choices=("fabric-warehouse",)
    )
    return parser


def _run(args) -> int:
    cli.require_args(args, "source_sql_folder")
    if args.mock_mode:
        sources = MOCK_SQL
    else:
        root = Path(args.source_sql_folder)
        if not root.is_dir():
            raise cli.CliError(f"No such folder: {root}")
        sources = {
            path.relative_to(root).as_posix(): path.read_text(encoding="utf-8-sig")
            for path in sorted(root.rglob("*.sql"))
        }
        if not sources:
            raise cli.CliError(f"No .sql files in {root}")
    out = Path(args.output_tsql_folder)
    total = 0
    for name, sql in sources.items():
        result, findings = translate(sql)
        outputs.write_text(out / name, result)
        total += len(findings)
        print(f"{name}: {len(findings)} items to review")
    print(f"Translated {len(sources)} files to {out}; {total} REVIEW comments.")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
