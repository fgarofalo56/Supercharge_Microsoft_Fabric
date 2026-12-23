"""Report tutorial commands that run a Python script which does not exist.

    python scripts/check_tutorial_commands.py docs/tutorials

Two things are checked in every Markdown file:

* a command in a fenced code block that runs a ``.py`` file (``python``, ``py``,
  ``spark-submit``, ``pytest`` or ``uv run``), including backslash continuations
  and blockquoted blocks;
* a ``.py`` path written in code or as a link in a Markdown table row. A bare
  file name with no folder is not treated as a path, and neither is the label of
  a link to a URL.

A path resolves from the page's own folder (or a ``cd`` target earlier in the same
block), then from the repository root. A path that starts ``tutorials/`` also
resolves from ``docs/``, which is how the Key Files tables write it. Nothing is
looked up by bare file name. A path the same page creates, on a line starting
``Create file:``, is accepted. Comment lines, such as a file name at the top of a
listing, are not commands.

Exits 1 when a script is missing.
"""

from __future__ import annotations

import posixpath
import re
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]

QUOTE = re.compile(r"^\s*(?:>[ \t]?)+")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
CREATE = re.compile(r"^\s*(?:>\s*)*(?:\*\*)?Create (?:a )?file:(?:\*\*)?\s*`([^`]+)`")
ASSIGNMENT = re.compile(r"^[A-Za-z_]\w*=")
PREFIXES = {"$", "!", "&", "-", "run:", "sudo"}
INTERPRETER = re.compile(r"^(?:python(?:\d(?:\.\d+)?)?(?:\.exe)?|py|spark-submit)$")
SEPARATORS = {"&&", "||", ";", "|", ">", ">>", "<", "2>", "2>&1", "&"}
LINK_TARGET = re.compile(r"\]\(([^)\s#]+\.py)(?:#[^)\s]*)?\)")
CODE_SPAN = re.compile(r"`([^`]+)`")
EXTERNAL_LINK = re.compile(r"\[[^\]]*\]\(\w+://[^)]*\)")


@dataclass(frozen=True)
class Command:
    """A script a page runs (``kind="run"``) or lists in a table (``"table"``)."""

    line: int
    script: str
    args: tuple[str, ...] = ()
    kind: str = "run"
    cwd: str = ""  # from a ``cd`` earlier in the same code block


def _tokens(text: str) -> list[str]:
    """Shell-style words. A ``#`` that starts a word begins a comment."""
    text = re.sub(r"(?<=[\w.])\\(?=[\w.])", "/", text)  # Windows path separators
    lexer = shlex.shlex(text, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:  # unbalanced quote
        words = text.split()
    for index, word in enumerate(words):
        if word.startswith("#"):
            return words[:index]
    return words


def _segments(words: list[str]) -> list[list[str]]:
    """Split a shell line at ``&&``, ``;``, pipes and redirections."""
    segments: list[list[str]] = [[]]
    for word in words:
        if word in SEPARATORS:
            segments.append([])
        elif word.endswith(";"):
            segments[-1].append(word[:-1])
            segments.append([])
        else:
            segments[-1].append(word)
    for segment in segments:
        while segment and (segment[0] in PREFIXES or ASSIGNMENT.match(segment[0])):
            segment.pop(0)
    return [s for s in segments if s]


def _pytest_files(words: list[str]) -> list[tuple[str, tuple[str, ...]]]:
    files = (w.split("::", 1)[0] for w in words if not w.startswith("-"))
    return [(f, ()) for f in files if f.endswith(".py")]


def _scripts(words: list[str]) -> list[tuple[str, tuple[str, ...]]]:
    """Return ``(script, arguments)`` for each script this command runs."""
    if words[:2] == ["uv", "run"]:
        words = words[2:]
        while words and words[0].startswith("-"):
            takes_value = words[0] in {"--with", "--with-requirements", "--group"}
            words = words[2 if takes_value else 1 :]
        if words and words[0].endswith(".py"):
            return [(words[0], tuple(words[1:]))]
    if not words:
        return []
    head, rest = words[0], words[1:]
    if head == "pytest":
        return _pytest_files(rest)
    if INTERPRETER.match(posixpath.basename(head)):
        while rest and rest[0].startswith("-"):
            if rest[0] == "-m":
                return _pytest_files(rest[2:]) if rest[1:2] == ["pytest"] else []
            if rest[0] == "-c":
                return []
            rest = rest[2 if rest[0] in {"-W", "-X"} else 1 :]
        if rest and rest[0].endswith(".py"):
            return [(rest[0], tuple(rest[1:]))]
        return []
    if head.startswith("./") and head.endswith(".py"):
        return [(head, tuple(rest))]
    return []


def _table_paths(line: str) -> list[str]:
    line = EXTERNAL_LINK.sub("", line)  # its label is not a path in this repo
    found: list[str] = LINK_TARGET.findall(line)
    for span in CODE_SPAN.findall(line):
        found.extend(
            word.split("::", 1)[0]
            for word in _tokens(span)
            if word.split("::", 1)[0].endswith(".py")
        )
    # A bare file name in a cell is a name, not a path, so only paths are checked.
    paths = (posixpath.normpath(p) for p in found if "/" in p)
    return list(dict.fromkeys(paths))


def _closes(line: str, fence: str) -> bool:
    match = FENCE.match(line)
    return bool(
        match
        and match.group(1)[0] == fence[0]
        and len(match.group(1)) >= len(fence)
        and not line.strip().lstrip(fence[0])
    )


def find_commands(markdown_path: Path) -> list[Command]:
    """Return every script the page runs or lists in a table, with its line."""
    text = Path(markdown_path).read_text(encoding="utf-8", errors="replace")
    found: list[Command] = []
    fence: str | None = None
    quoted = False
    buffer, start, cwd = "", 0, ""
    for number, line in enumerate(text.splitlines(), 1):
        if fence is None:
            bare = QUOTE.sub("", line)
            match = FENCE.match(bare)
            if match:
                fence, quoted, buffer, cwd = match.group(1), bare != line, "", ""
            elif bare.lstrip().startswith("|"):
                found.extend(
                    Command(number, path, kind="table") for path in _table_paths(bare)
                )
            continue
        if quoted:
            line = QUOTE.sub("", line)
        closing = _closes(line, fence)
        stripped = "" if closing else line.strip()
        if not buffer:
            start = number
            if stripped.startswith("#"):
                stripped = ""
        if stripped.endswith(("\\", " `")):  # bash or PowerShell continuation
            buffer += stripped[:-1] + " "
            continue
        command, buffer = buffer + stripped, ""
        if closing:
            fence = None
        for words in _segments(_tokens(command)):
            if words[0] == "cd" and len(words) > 1:
                cwd = posixpath.normpath(posixpath.join(cwd, words[1]))
                continue
            found.extend(
                Command(start, script, args, cwd=cwd)
                for script, args in _scripts(words)
            )
    return found


def created_paths(markdown_path: Path) -> set[str]:
    """Paths the page tells the reader to create."""
    text = Path(markdown_path).read_text(encoding="utf-8", errors="replace")
    return {
        posixpath.normpath(match.group(1))
        for line in text.splitlines()
        if (match := CREATE.match(line))
    }


def _exists(command: Command, page_dir: Path, root: Path) -> bool:
    script = command.script
    if any(mark in script for mark in "$<{"):
        return True  # a placeholder path cannot be checked
    bases = [page_dir]
    if command.cwd:
        bases += [page_dir / command.cwd, root / command.cwd]
    bases.append(root)
    if script.startswith("tutorials/"):
        bases.append(root / "docs")
    if "*" in script and not script.startswith("/"):
        return any(any(base.glob(script)) for base in bases)
    return any((base / script).is_file() for base in bases)


def missing_scripts(markdown_path: Path, root: Path = ROOT) -> list[Command]:
    """Commands on one page whose script is not there."""
    created = created_paths(markdown_path)
    return [
        command
        for command in find_commands(markdown_path)
        if posixpath.normpath(command.script) not in created
        and not _exists(command, Path(markdown_path).parent, root)
    ]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = ROOT
    if args[:1] == ["--root"] and len(args) > 1:
        root, args = Path(args[1]), args[2:]
    folders = [Path(a) for a in args] or [root / "docs" / "tutorials"]
    absent = [str(f) for f in folders if not f.exists()]
    if absent:
        print(f"No such folder: {', '.join(absent)}")
        return 1
    problems = 0
    for folder in folders:
        pages = [folder] if folder.is_file() else sorted(folder.rglob("*.md"))
        for page in pages:
            for command in missing_scripts(page, root):
                problems += 1
                where = f"{page.as_posix()}:{command.line}"
                print(f"{where}: missing script {command.script}")
    if problems:
        print(f"\nFound {problems} missing scripts")
        return 1
    print("No missing scripts found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
