"""Regression checks for navigation and published sample documentation."""

import csv
import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def _load_script(name: str, path: Path) -> ModuleType:
    """Import a script by path. Dataclasses need it in ``sys.modules`` first."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader, path
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


CHECKER = _load_script(
    "contract_check_tutorial_commands", ROOT / "scripts/check_tutorial_commands.py"
)


def _missing_tutorial_scripts(folder: Path, root: Path) -> list[str]:
    return [
        f"{page.relative_to(root).as_posix()}:{command.line}: {command.script}"
        for page in sorted(folder.rglob("*.md"))
        for command in CHECKER.missing_scripts(page, root)
    ]


def test_tutorial_commands_name_existing_scripts() -> None:
    """A tutorial must not run a script that does not exist (#280)."""
    missing = _missing_tutorial_scripts(DOCS / "tutorials", ROOT)
    assert not missing, "Tutorials run missing scripts:\n" + "\n".join(missing)


def test_missing_tutorial_script_is_reported(tmp_path: Path) -> None:
    """The check above names the page and line of a missing script."""
    page = tmp_path / "docs/tutorials/99-sample/README.md"
    page.parent.mkdir(parents=True)
    page.write_text("# Sample\n\n```bash\npython 01_gone.py\n```\n", "utf-8")
    assert _missing_tutorial_scripts(tmp_path / "docs/tutorials", tmp_path) == [
        "docs/tutorials/99-sample/README.md:4: 01_gone.py"
    ]


@pytest.mark.parametrize("number", ["41", "42", "43", "44", "45"])
def test_migration_tutorial_commands_parse(number: str) -> None:
    """Each script's own parser accepts the README's command as written (#280)."""
    (page,) = (DOCS / "tutorials").glob(f"{number}-*/README.md")
    commands = [
        command
        for command in CHECKER.find_commands(page)
        if command.kind == "run" and re.match(r"\d{2}_\w+\.py$", command.script)
    ]
    assert commands, f"No script commands found in {page.relative_to(ROOT)}"
    rejected: list[str] = []
    for command in commands:
        where = f"{page.relative_to(ROOT).as_posix()}:{command.line}: {command.script}"
        script = page.parent / command.script
        if not script.is_file():
            rejected.append(f"{where} does not exist")
            continue
        module = _load_script(f"contract_{number}_{script.stem}", script)
        try:
            if hasattr(module, "_build_parser"):
                module._build_parser().parse_args(list(command.args))
            else:
                module._parse_args(list(command.args))
        except SystemExit:
            rejected.append(f"{where} rejects {' '.join(command.args)}")
    assert not rejected, "\n".join(rejected)


def test_use_case_depth() -> None:
    """Every substantive use case retains the agreed minimum depth."""
    pages = sorted((DOCS / "use-cases").glob("*.md"))
    pages = [page for page in pages if page.name != "index.md"]
    assert len(pages) == 19
    for page in pages:
        words = len(page.read_text(encoding="utf-8").split())
        assert words >= 5000, f"{page.name}: {words} words; expected at least 5000"


def _use_case_pages() -> list[Path]:
    return [
        page
        for page in sorted((DOCS / "use-cases").glob("*.md"))
        if page.name != "index.md"
    ]


def test_use_case_notebook_names_exist() -> None:
    """Notebook-style names on use-case pages must be real files.

    ``NN_layer_name`` names must exist under ``notebooks/``. Any other ``*.py``
    name must be a tracked file somewhere in the repository.
    """
    notebooks = {path.name for path in (ROOT / "notebooks").rglob("*.py")}
    repo_python = {
        path.name
        for path in ROOT.rglob("*.py")
        if not {".git", ".venv", "node_modules", "temp", ".claude"}
        & set(path.relative_to(ROOT).parts)
    }
    notebook_style = re.compile(r"\b(\d{2}_[a-z0-9_]+?)(?:\.py\b|\b(?!\.))")
    python_file = re.compile(r"\b([A-Za-z0-9_]+\.py)\b")
    missing: list[str] = []
    for page in _use_case_pages():
        text = page.read_text(encoding="utf-8")
        for name in sorted(set(python_file.findall(text))):
            known = notebooks if re.match(r"\d{2}_", name) else repo_python
            if name not in known:
                missing.append(f"{page.name}: {name}")
        for stem in sorted(set(notebook_style.findall(text))):
            if re.match(r"\d{2}_(bronze|silver|gold)_", stem) and (
                f"{stem}.py" not in notebooks
            ):
                missing.append(f"{page.name}: {stem}")
    assert not missing, (
        "Use-case pages name notebooks that do not exist:\n"
        + "\n".join(sorted(set(missing)))
    )


def test_use_case_gold_tables_are_written_by_notebooks() -> None:
    """Gold tables on use-case pages must be written by a notebook or manifest.

    A table counts as real when its name appears in a notebook under
    ``notebooks/`` or in a ``scripts/demo_deploy/usecases/*.yaml`` manifest.
    Names that end in an underscore are family prefixes, not table names.
    """
    gold = re.compile(r"\b(gold_[a-z][a-z0-9_]*)\b")
    sources = list((ROOT / "notebooks").rglob("*.py")) + list(
        (ROOT / "scripts" / "demo_deploy" / "usecases").glob("*.yaml")
    )
    real: set[str] = set()
    for source in sources:
        real.update(gold.findall(source.read_text(encoding="utf-8")))
    unknown: list[str] = []
    for page in _use_case_pages():
        text = page.read_text(encoding="utf-8")
        for name in sorted(set(gold.findall(text))):
            if name.endswith("_") or name in real:
                continue
            unknown.append(f"{page.name}: {name}")
    assert not unknown, "Use-case pages name gold tables nothing writes:\n" + "\n".join(
        unknown
    )


def test_notebook_related_document_destinations() -> None:
    """Related Docs sections must exist and name real documentation files."""
    notebooks = sorted((ROOT / "notebooks").rglob("*.py"))
    assert len(notebooks) >= 117
    for notebook in notebooks:
        text = notebook.read_text(encoding="utf-8")
        heading = re.search(
            r"^# MAGIC ## Related Doc(?:s|uments)\s*$", text, re.MULTILINE
        )
        assert heading, f"Missing Related Docs: {notebook.relative_to(ROOT)}"
        section = re.split(
            r"^# COMMAND|^# MAGIC ## ",
            text[heading.end() :],
            maxsplit=1,
            flags=re.MULTILINE,
        )[0]
        targets = re.findall(r"(?:\.\./)*docs/[\w./-]+\.md", section)
        assert targets, f"No documentation targets: {notebook.relative_to(ROOT)}"
        for target in targets:
            destination = (
                notebook.parent / target if target.startswith("../") else ROOT / target
            ).resolve()
            assert (
                destination.is_relative_to(DOCS.resolve()) and destination.is_file()
            ), f"{notebook.relative_to(ROOT)}: missing documentation {target}"


def test_runbooks_have_operational_sections() -> None:
    """Operational runbooks document triggers, response, verification, rollback, and escalation."""
    runbooks = sorted((DOCS / "runbooks").glob("*.md"))
    runbooks = [
        page
        for page in runbooks
        if page.name not in {"index.md", "incident-response-template.md"}
    ]
    assert len(runbooks) >= 10
    sections = {
        "trigger conditions": r"^##+\s+.*(trigger|symptom|pre-requisite|use case)",
        "response procedure": (
            r"^##+\s+.*(step-by-step procedure|diagnostic steps|"
            r"resolution procedures|failover procedure|promotion procedure)"
        ),
        "verification": r"^##+\s+.*(verification|verify|validation|validate)",
        "rollback": r"^##+\s+.*(rollback|failback|recovery)",
        "escalation": r"^##+\s+.*escalation",
    }
    for page in runbooks:
        headings = [
            line
            for line in page.read_text(encoding="utf-8").splitlines()
            if line.startswith("#")
        ]
        for section, pattern in sections.items():
            assert any(
                re.search(pattern, heading, re.IGNORECASE) for heading in headings
            ), f"{page.name}: missing {section} section"


def test_parent_navigation() -> None:
    """Parent labels resolve to existing parent pages, never themselves."""
    checked = 0
    errors: list[str] = []
    labels = {
        "Best Practices",
        "Security Index",
        "Parent",
        "Compliance Templates",
        "Compliance Overview",
    }
    for directory in (DOCS / "best-practices", DOCS / "compliance-templates"):
        for page in directory.rglob("*.md"):
            for label, target in re.findall(
                r"\[([^\]]+)\]\(([^)]+)\)", page.read_text(encoding="utf-8")
            ):
                label = label.removeprefix("📚 ")
                if label not in labels:
                    continue
                destination = (page.parent / target.split("#", 1)[0]).resolve()
                valid = destination.is_file() and destination != page.resolve()
                if label in {"Best Practices", "Security Index"}:
                    valid &= destination == (DOCS / "best-practices.md").resolve()
                if not valid:
                    errors.append(f"{page.relative_to(DOCS)}: [{label}]({target})")
                checked += 1
    assert not errors, "Invalid parent links:\n" + "\n".join(errors)
    assert checked >= 30


@pytest.mark.parametrize("published", [False, True])
def test_generator_samples(published: bool) -> None:
    """Both copies describe shipped CSV counts and source-directory paths."""
    page = ROOT / (
        "docs/data_generation/README.md" if published else "data_generation/README.md"
    )
    text = page.read_text(encoding="utf-8")
    rows = re.findall(r"^\| [^|]+ \| (\d+) \| CSV \| `([^`]+)` \|$", text, re.MULTILINE)
    assert len(rows) == 4
    working_directory = ROOT / "data_generation"
    for count, relative in rows:
        with (working_directory / relative).open(
            encoding="utf-8", newline=""
        ) as stream:
            reader = csv.reader(stream)
            header = next(reader)
            records = list(reader)
        assert len(records) == int(count)
        assert all(len(row) == len(header) for row in records)
    section = text.split("### Using Sample Data", 1)[1].split("### ", 1)[0]
    assert "data_generation directory" in section
    match = re.search(r'pd\.read_csv\("([^"]+)"\)', section)
    assert match and (working_directory / match.group(1)).is_file()
    assert "Schema definitions are available in `schemas/`" in text


@pytest.mark.parametrize(
    "relative",
    ["README.md", "TEST_PLAN.md", "notebooks/setup/01_load_sample_data.py"],
)
def test_tutorial_57_repository_references(relative: str) -> None:
    """Host commands and GitHub links resolve after relocation."""
    tutorial = DOCS / "tutorials/57-databricks-better-together"
    text = (tutorial / relative).read_text(encoding="utf-8")
    for old_path in (
        "tutorials/57-databricks-better-together/",
        "sample-data/57-better-together/",
    ):
        assert not re.search(r"(?<!docs/)" + re.escape(old_path), text)
    references = re.findall(
        r"docs/(?:tutorials/57-databricks-better-together|"
        r"sample-data/57-better-together)/[\w./*-]+",
        text,
    )
    assert references
    for reference in references:
        assert list(ROOT.glob(reference)), f"Missing documented path: {reference}"


@pytest.mark.parametrize("published", [False, True])
def test_generator_tutorial_links(published: bool) -> None:
    """Each README resolves tutorial links from its own location."""
    page = (DOCS if published else ROOT) / "data_generation/README.md"
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", page.read_text(encoding="utf-8"))
    tutorial_links = [link for link in links if "tutorials/" in link]
    assert tutorial_links
    for link in tutorial_links:
        assert (page.parent / link).exists(), f"Missing tutorial link: {link}"


@pytest.mark.parametrize(
    ("relative", "label", "target"),
    [
        ("disaster-recovery.md", "📚 Docs", "index.md"),
        ("features/prompt-engineering-fabric.md", "📚 Features Index", "index.md"),
    ],
)
def test_section_index_links(relative: str, label: str, target: str) -> None:
    """Index navigation leads to the parent index, not the current page."""
    page = DOCS / relative
    assert f"[{label}]({target})" in page.read_text(encoding="utf-8")
    destination = (page.parent / target).resolve()
    assert destination.is_file() and destination != page.resolve()


def test_root_readme_sample_counts() -> None:
    """The root README describes the actual shipped CSV datasets."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| [^|]+ \| (\d+) \| CSV \| `([^`]+)` \|$", text, re.MULTILINE)
    assert len(rows) == 4
    for count, relative in rows:
        with (ROOT / relative).open(encoding="utf-8", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader)
            records = list(reader)
        assert len(records) == int(count), relative
        assert all(len(row) == len(header) for row in records), relative


def test_react_app_documented_location() -> None:
    """Deployment instructions identify the directory containing the app."""
    page = DOCS / "sample-apps/react-graphql-consumer/README.md"
    match = re.search(
        r"App location:\*\*\s+`([^`]+)`", page.read_text(encoding="utf-8")
    )
    assert match
    assert (ROOT / match.group(1) / "package.json").is_file()


@pytest.mark.parametrize("tutorial", ["24-snowflake-to-fabric", "25-ibm-db2-source"])
def test_migration_tutorial_inline_resources(tutorial: str) -> None:
    """Resource tables reference real sections rather than nonexistent downloads."""
    page = DOCS / "tutorials" / tutorial / "README.md"
    text = page.read_text(encoding="utf-8")
    section = text.split("## 📁 Tutorial Resources\n", 1)[1].split("\n---", 1)[0]
    assert "not supplied with this tutorial" in section
    assert "not downloadable companion files" in section
    assert f"/tree/main/tutorials/{tutorial}" not in text
    assert "## 📁 Included Resources" not in text
    references = re.findall(
        r"^\| [^|]+ \| (Step \d+: [^|]+) \|$", section, re.MULTILINE
    )
    assert len(references) == 5
    headings = re.findall(r"^## 🛠️ (Step \d+: .+)$", text, re.MULTILINE)
    for reference in references:
        assert reference in headings, f"{tutorial}: missing section {reference}"


def test_published_gx_contracts() -> None:
    """Published compatibility and input contracts match the source."""
    source = (ROOT / "validation/great_expectations/README.md").read_text(
        encoding="utf-8"
    )
    published = (DOCS / "validation/great_expectations/README.md").read_text(
        encoding="utf-8"
    )
    for start, end in [
        ("### Prerequisites", "### Running Validations"),
        ("### Python Integration", "### Custom Validation"),
    ]:
        assert (
            source.split(start, 1)[1].split(end, 1)[0]
            == published.split(start, 1)[1].split(end, 1)[0]
        )
    assert (
        'pd.read_csv("docs/sample-data/bronze/slot_telemetry_sample.csv")' in published
    )


UNDOCUMENTED_SHARES_CALL = re.compile(
    r"""(?:api\.(?:fabric\.microsoft|powerbi)\.com/[^\s"'`]*|f?["'])/shares\b"""
)


def test_no_undocumented_item_share_endpoints() -> None:
    """Docs must not call a made-up ``…/shares`` REST path (#203, #205).

    Neither Fabric Core Items nor Power BI Reports has an operation that shares
    an item. The documented sharing APIs are ``externalDataShares`` (cross-tenant)
    and Power BI ``datasets/{id}/users`` (semantic models).
    """
    offenders = [
        f"{page.relative_to(ROOT)}:{line_no}"
        for page in sorted(DOCS.rglob("*.md"))
        for line_no, line in enumerate(
            page.read_text(encoding="utf-8").splitlines(), start=1
        )
        if UNDOCUMENTED_SHARES_CALL.search(line)
    ]
    assert not offenders, f"Undocumented /shares API call in: {offenders}"


def test_no_dfs_path_used_as_iceberg_catalog() -> None:
    """The OneLake Iceberg REST Catalog is onelake.table.fabric.microsoft.com/iceberg,
    not the onelake.dfs storage path; onelake-iceberg-support is a dead Learn URL (#215)."""
    claim = re.compile(
        r"CATALOG_URI\s*=\s*'https://onelake\.dfs"
        r"|format\(\"iceberg\"\)\.load\(\s*\"https://onelake\.dfs"
        r"|Iceberg endpoint URL format"
        r"|/onelake/onelake-iceberg-support\b",
        re.I,
    )
    offenders = [
        str(page.relative_to(ROOT))
        for page in sorted(DOCS.rglob("*.md"))
        if claim.search(page.read_text(encoding="utf-8"))
    ]
    assert not offenders, f"OneLake DFS path used as Iceberg catalog in: {offenders}"


def test_no_native_fabric_delta_sharing_provider_claim() -> None:
    """Fabric has no Delta Sharing server; docs must not configure one (#206)."""
    claim = re.compile(r"Delta Sharing (?:provider|server|share) in Fabric", re.I)
    offenders = [
        str(page.relative_to(ROOT))
        for page in sorted(DOCS.rglob("*.md"))
        if claim.search(page.read_text(encoding="utf-8"))
    ]
    assert not offenders, (
        f"Native Fabric Delta Sharing provider claimed in: {offenders}"
    )


def test_no_delta_sharing_shortcut_or_credential_claim() -> None:
    """OneLake shortcuts have no Delta Sharing source; the documented consumer
    route is the Dataflow Gen2 Delta Sharing connector (#214)."""
    claim = re.compile(
        r"Delta Sharing credential in Fabric"
        r"|shortcuts? (?:with|via|using) (?:a |the )?Delta Sharing",
        re.I,
    )
    offenders = [
        str(page.relative_to(ROOT))
        for page in sorted(DOCS.rglob("*.md"))
        if claim.search(page.read_text(encoding="utf-8"))
    ]
    assert not offenders, (
        f"Delta Sharing shortcut or Fabric credential claimed in: {offenders}"
    )
