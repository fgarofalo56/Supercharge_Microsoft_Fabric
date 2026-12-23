"""CSV, Markdown, JSON and HTML writers. All create parent folders and use UTF-8."""

from __future__ import annotations

import csv
import dataclasses
import html
import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence


def generated_line(now: datetime | None = None) -> str:
    """The one line in an output that changes between runs."""
    moment = now or datetime.now(timezone.utc)
    return f"Generated {moment.strftime('%Y-%m-%dT%H:%M:%SZ')}"


def write_text(path: str | Path, text: str) -> Path:
    """Write UTF-8 text with ``\\n`` line endings."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    return target


def write_csv(
    path: str | Path,
    rows: Iterable[Mapping[str, Any]],
    fieldnames: Sequence[str] | None = None,
) -> Path:
    """Write every field quoted. Without ``fieldnames``, use the keys as first seen.

    Pass ``fieldnames`` when ``rows`` can be empty, so the header is still written.
    """
    data = list(rows)
    names = list(fieldnames or dict.fromkeys(key for row in data for key in row))
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        if names:
            writer = csv.DictWriter(handle, fieldnames=names, quoting=csv.QUOTE_ALL)
            writer.writeheader()
            writer.writerows(data)
    return target


def read_csv(path: str | Path) -> list[dict[str, str]]:
    """Read a CSV into dictionaries. Accepts a byte order mark."""
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _json_default(value: Any) -> Any:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return dataclasses.asdict(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Decimal | Path):
        return str(value)
    if isinstance(value, set | frozenset):
        return sorted(value)
    raise TypeError(f"Cannot write {type(value).__name__} to JSON")


def write_json(path: str | Path, data: Any) -> Path:
    """Write indented JSON. Handles dataclasses, dates, decimals, paths and sets."""
    text = json.dumps(data, indent=2, ensure_ascii=False, default=_json_default)
    return write_text(path, text + "\n")


def markdown_table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    """Render a Markdown table. Pipes and newlines in cells are escaped."""

    def line(cells: Iterable[Any]) -> str:
        clean = (str(c).replace("|", "\\|").replace("\n", " ") for c in cells)
        return "| " + " | ".join(clean) + " |"

    body = [line(headers), line("---" for _ in headers)]
    body.extend(line(row) for row in rows)
    return "\n".join(body)


def write_markdown(path: str | Path, content: str | Iterable[str]) -> Path:
    """Write a Markdown string, or a sequence of lines."""
    text = content if isinstance(content, str) else "\n".join(content)
    return write_text(path, text.rstrip("\n") + "\n")


@dataclass
class HtmlTable:
    """A table for ``write_html``. Cells are escaped when rendered."""

    headers: Sequence[str]
    rows: Sequence[Sequence[Any]]


def _escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


def html_table(table: HtmlTable) -> str:
    """Render an ``HtmlTable`` with every header and cell escaped."""
    head = "".join(f"<th>{_escape(h)}</th>" for h in table.headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{_escape(c)}</td>" for c in row) + "</tr>"
        for row in table.rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


_STYLE = (
    "body{font-family:sans-serif;margin:2rem}"
    "table{border-collapse:collapse;margin-bottom:1.5rem}"
    "th,td{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}"
)


def write_html(
    path: str | Path,
    title: str,
    sections: Sequence[tuple[str, str | HtmlTable]],
) -> Path:
    """Write a self-contained page. Each section is ``(heading, text or table)``.

    Plain strings become escaped paragraphs; there is no way to pass raw HTML.
    """
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        f"<title>{_escape(title)}</title><style>{_STYLE}</style></head><body>",
        f"<h1>{_escape(title)}</h1>",
    ]
    for heading, content in sections:
        parts.append(f"<h2>{_escape(heading)}</h2>")
        if isinstance(content, HtmlTable):
            parts.append(html_table(content))
        else:
            parts.append(f"<p>{_escape(content)}</p>")
    parts.append("</body></html>")
    return write_text(path, "\n".join(parts) + "\n")
