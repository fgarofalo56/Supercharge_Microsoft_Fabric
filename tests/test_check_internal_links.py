"""Tests for scripts/check_internal_links.py (the docs.yml internal link gate)."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "check_internal_links", ROOT / "scripts" / "check_internal_links.py"
)
assert _spec and _spec.loader
checker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checker)


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    root = tmp_path / "docs"
    (root / "guide").mkdir(parents=True)
    (root / "guide" / "real.md").write_text("# Real\n", encoding="utf-8")
    (root / "assets").mkdir()
    return root


def write(docs: Path, body: str) -> None:
    (docs / "guide" / "page.md").write_text(body, encoding="utf-8")


def test_reports_missing_relative_and_absolute_targets(docs: Path) -> None:
    write(docs, "[ok](real.md) [dir](../assets/) [bad](missing.md)\n[abs](/nope.md)\n")
    assert checker.broken_links(docs) == [
        "docs/guide/page.md:1: missing.md".replace("docs", docs.as_posix(), 1),
        "docs/guide/page.md:2: /nope.md".replace("docs", docs.as_posix(), 1),
    ]


def test_absolute_target_resolves_from_docs_root(docs: Path) -> None:
    write(docs, "[abs](/guide/real.md#top)\n")
    assert checker.broken_links(docs) == []


def test_skips_urls_schemes_anchors_and_mailto(docs: Path) -> None:
    write(
        docs,
        "[a](https://example.com/x) [b](#section) [c](mailto:a@example.com)\n"
        "[d](purview://glossary/player) [e](ftp://example.com/f)\n",
    )
    assert checker.broken_links(docs) == []


@pytest.mark.parametrize(
    "fence_open, fence_close",
    [
        ("```", "```"),
        ("~~~", "~~~"),
        ("````markdown", "````"),
        ("   ```html", "   ```"),
    ],
)
def test_skips_links_inside_fenced_code(
    docs: Path, fence_open: str, fence_close: str
) -> None:
    write(docs, f"{fence_open}\n[x](./missing.md)\n{fence_close}\n[y](gone.md)\n")
    problems = checker.broken_links(docs)
    assert len(problems) == 1 and problems[0].endswith(":4: gone.md")


def test_shorter_fence_does_not_close_longer_one(docs: Path) -> None:
    write(docs, "````markdown\n```python\n```\n[x](missing.md)\n````\n")
    assert checker.broken_links(docs) == []


def test_skips_inline_code_spans(docs: Path) -> None:
    write(docs, "Use `[text](./missing.md)` for links; ``SELECT x[0](:sid)``.\n")
    assert checker.broken_links(docs) == []


def test_title_after_target_is_ignored(docs: Path) -> None:
    write(docs, '[ok](real.md "Real page")\n')
    assert checker.broken_links(docs) == []


def test_main_exit_code(docs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(docs, "[ok](real.md)\n")
    assert checker.main(["prog", str(docs)]) == 0
    write(docs, "[bad](nope.md)\n")
    assert checker.main(["prog", str(docs)]) == 1
    assert "Found 1 broken internal links" in capsys.readouterr().out
