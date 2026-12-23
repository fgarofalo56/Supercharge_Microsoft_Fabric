"""Tests for scripts/check_tutorial_commands.py (missing tutorial scripts)."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "check_tutorial_commands", ROOT / "scripts" / "check_tutorial_commands.py"
)
assert _spec and _spec.loader
checker = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = checker  # dataclasses resolve annotations through this
_spec.loader.exec_module(checker)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    page_dir = tmp_path / "docs" / "tutorials" / "41-demo"
    page_dir.mkdir(parents=True)
    (page_dir / "01_here.py").write_text("", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "root_tool.py").write_text("", encoding="utf-8")
    return tmp_path


def page(repo: Path, body: str) -> Path:
    path = repo / "docs" / "tutorials" / "41-demo" / "README.md"
    path.write_text(body, encoding="utf-8")
    return path


def missing(repo: Path, body: str) -> list[tuple[int, str]]:
    found = checker.missing_scripts(page(repo, body), repo)
    return [(c.line, c.script) for c in found]


def test_find_commands_joins_continuations_and_keeps_arguments(repo: Path) -> None:
    body = (
        "text\n\n```bash\n"
        "python 01_here.py inventory \\\n"
        '    --host "https://x" \\\n'
        '    --token-env "$NAME"  # comment\n'
        "```\n"
    )
    assert checker.find_commands(page(repo, body)) == [
        checker.Command(
            4,
            "01_here.py",
            ("inventory", "--host", "https://x", "--token-env", "$NAME"),
        )
    ]


def test_powershell_continuation_and_backslash_path(repo: Path) -> None:
    body = "```powershell\npython .\\sub\\a.py `\n    --x 1\n```\n"
    command = checker.find_commands(page(repo, body))[0]
    assert (command.script, command.args) == ("./sub/a.py", ("--x", "1"))


def test_command_inside_a_blockquote(repo: Path) -> None:
    body = "> ```bash\n> python 02_gone.py \\\n>     --apply-shim\n> ```\n"
    command = checker.find_commands(page(repo, body))[0]
    assert (command.line, command.args) == (2, ("--apply-shim",))
    assert missing(repo, body) == [(2, "02_gone.py")]


@pytest.mark.parametrize(
    "command",
    [
        "python3 gone.py",
        "py -3 gone.py",
        "spark-submit gone.py",
        "pytest gone.py -v",
        "pytest gone.py::test_one",
        "python -m pytest gone.py",
        "uv run python gone.py",
        "uv run pytest gone.py",
        "uv run --with x gone.py",
        "  run: python gone.py",
        "  - run: python gone.py",
        "MODE=x python gone.py",
        "$ python -u gone.py",
        "echo start && python gone.py",
    ],
)
def test_interpreter_forms(repo: Path, command: str) -> None:
    assert missing(repo, f"```bash\n{command}\n```\n") == [(2, "gone.py")]


@pytest.mark.parametrize(
    "command",
    [
        "# python gone.py",
        "# data_generation/generators/simulator_config.py",
        "python -m json.tool file.json",
        'python -c "print(1)" gone.py',
        "pytest tests/ -v",
        "cat gone.py",
        'echo "python gone.py"',
        "python $SCRIPT_DIR/gone.py",
        "exec(open('/lakehouse/default/Files/gone.py').read())",
    ],
)
def test_lines_that_are_not_checked(repo: Path, command: str) -> None:
    assert missing(repo, f"```bash\n{command}\n```\n") == []


def test_prose_and_other_folders_listings_are_ignored(repo: Path) -> None:
    body = "Run python gone.py later.\n\n```text\n| `a/gone.py` |\n```\n"
    assert missing(repo, body) == []


def test_resolves_from_page_folder_then_root_never_by_name(repo: Path) -> None:
    body = (
        "```bash\n"
        "python 01_here.py\n"
        "python scripts/root_tool.py\n"
        "python root_tool.py\n"
        "python other/01_here.py\n"
        "```\n"
    )
    assert missing(repo, body) == [(4, "root_tool.py"), (5, "other/01_here.py")]


def test_cd_in_the_same_block_is_followed(repo: Path) -> None:
    body = "```bash\ncd scripts\npython root_tool.py\n```\n```bash\npython root_tool.py\n```\n"
    assert missing(repo, body) == [(6, "root_tool.py")]


@pytest.mark.parametrize(
    "prefix", ["Create file:", "**Create file:**", "> Create a file:"]
)
def test_a_path_the_page_creates_is_accepted(repo: Path, prefix: str) -> None:
    body = (
        f"{prefix} `gen/new.py`\n\n```bash\npython gen/new.py\npython gen/x.py\n```\n"
    )
    assert missing(repo, body) == [(5, "gen/x.py")]


def test_table_rows(repo: Path) -> None:
    body = (
        "| Step | File |\n"
        "|---|---|\n"
        "| 1 | `tutorials/41-demo/01_here.py` |\n"
        "| 2 | `tutorials/41-demo/04_gone.py` (planned) |\n"
        "| 3 | [`scripts/t.py`](./scripts/t.py) |\n"
        "| 4 | `bare_name.py` and `.py` |\n"
        "| 5 | [`n/label.py`](https://example.com/n/label.py) |\n"
        "| 6 | run `python scripts/root_tool.py --x` |\n"
    )
    assert missing(repo, body) == [
        (4, "tutorials/41-demo/04_gone.py"),
        (5, "scripts/t.py"),
    ]
    assert {c.kind for c in checker.find_commands(page(repo, body))} == {"table"}


def test_main_reports_file_line_and_exit_code(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = str(repo / "docs")
    page(repo, "```bash\npython 01_here.py\n```\n")
    assert checker.main(["--root", str(repo), folder]) == 0
    path = page(repo, "```bash\npython gone.py\n```\n")
    assert checker.main(["--root", str(repo), folder]) == 1
    assert f"{path.as_posix()}:2: missing script gone.py" in capsys.readouterr().out


def test_main_fails_on_a_folder_that_is_not_there(tmp_path: Path) -> None:
    assert checker.main([str(tmp_path / "nope")]) == 1
