"""Report Markdown links under docs/ that point at files which do not exist.

Used by the "Validate internal links" step of .github/workflows/docs.yml and
runnable locally:

    python scripts/check_internal_links.py            # checks docs/
    python scripts/check_internal_links.py some/dir   # checks another tree

Rules (kept from the inline bash check this replaces):

* ``[text](target)`` links only; ``http*``, ``mailto:`` and ``#anchor`` targets
  are skipped, and a ``#fragment`` is dropped before the file check.
* A target starting with ``/`` resolves from the docs root; anything else
  resolves from the linking file's directory. A file or a directory passes.

Links inside fenced code blocks (``` or ~~~) and inline code spans are not
checked: they render as code, not links. The style guide and the data-product
template use them for examples. Any other ``scheme:`` target (for example
``purview://``) is skipped for the same reason ``http*`` is.

Exits 1 when any link is broken, so the CI step fails.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LINK = re.compile(r"\[.*?\]\(([^)]+)\)")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def strip_code(text: str) -> list[tuple[int, str]]:
    """Return (line number, line) pairs with fenced blocks and code spans removed."""
    out: list[tuple[int, str]] = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence is None:
            if match:
                fence = match.group(1)
                continue
            out.append((number, INLINE_CODE.sub("", line)))
        elif (
            match
            and match.group(1)[0] == fence[0]
            and len(match.group(1)) >= len(fence)
        ):
            if not line.strip().lstrip(fence[0]):
                fence = None
    return out


def broken_links(docs: Path) -> list[str]:
    problems: list[str] = []
    for path in sorted(docs.rglob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in strip_code(text):
            for target in LINK.findall(line):
                target = target.strip().split(" ", 1)[0].strip("<>")
                if target.startswith("#") or SCHEME.match(target):
                    continue
                link_path = target.split("#", 1)[0]
                if not link_path:
                    continue
                if link_path.startswith("/"):
                    resolved = docs / link_path.lstrip("/")
                else:
                    resolved = path.parent / link_path
                if not resolved.exists():
                    problems.append(f"{path.as_posix()}:{number}: {target}")
    return problems


def main(argv: list[str]) -> int:
    docs = Path(argv[1]) if len(argv) > 1 else Path("docs")
    problems = broken_links(docs)
    for problem in problems:
        print(f"Broken link in {problem}")
    if problems:
        print(f"\nFound {len(problems)} broken internal links")
        return 1
    print("No broken internal links found")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
