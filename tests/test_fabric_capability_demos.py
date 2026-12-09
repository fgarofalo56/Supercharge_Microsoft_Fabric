"""Structure and zero-cloud safety contracts for the capability-refresh demo bundles.

Covers every demo group under ``scripts/demos/fabric-capability-refresh/<bundle>/<group>/``
and its walkthrough under ``docs/tutorials/capability-refresh/<bundle>/<NN>-<group>/``.

The checks are deliberately strict and use only the standard library, PyYAML and pytest:

* structure: every bundle has groups; every group has the four scripts, a README.md and a
  TEST_PLAN.md; code groups and walkthrough directories map one to one;
* walkthrough contract: required headings, a visible ``not executed in Fabric`` label and a
  preview label wherever the coverage matrix lists a ``public-preview`` row for the group;
* behaviour: sample inputs are deterministic and non-empty, ``local_validation.py`` passes on
  them, ``preflight.py`` fails with no configuration and ``cloud_smoke.py`` dry-runs cleanly;
* zero cloud: every script runs under a socket-blocking wrapper, and a blocked call fails the
  test with a clear message;
* static safety: no wildcard or name-match deletes, no unbounded polling, no hard-coded
  secrets, no ``dbutils`` and no local ``/tmp`` paths in demo code.

Run with ``pytest tests/test_fabric_capability_demos.py --noconftest``.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import yaml

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]
CODE_ROOT = REPO_ROOT / "scripts" / "demos" / "fabric-capability-refresh"
DOC_ROOT = REPO_ROOT / "docs" / "tutorials" / "capability-refresh"
MATRIX_PATH = REPO_ROOT / "docs" / "validation" / "fabric-capability-coverage.yaml"

BUNDLES = ("data-movement", "analytics", "intelligence", "operations")
REQUIRED_SCRIPTS = (
    "generate_sample_inputs.py",
    "local_validation.py",
    "preflight.py",
    "cloud_smoke.py",
)

# Headings shared by all 32 walkthrough READMEs / TEST_PLANs (matched case-insensitively
# as substrings of a heading line, so emoji prefixes and numbering do not matter).
README_HEADINGS = (
    "business use case",
    "prerequisites",
    "error recovery",
    "cost bounds",
    "cleanup",
    "related",
)
TEST_PLAN_HEADINGS = ("local", "portal", "cloud smoke")
# Contract topics that every README covers in its body (permissions and expected results are
# not headings on every page, so they are body-level checks).
README_BODY_TOPICS = ("permission", "expected", "local simulation", "portal")
NOT_EXECUTED_LABEL = "not executed in fabric"
# The label must be visible near the top of the page, not buried at the end.
LABEL_MAX_LINE = 60

WRAPPER = r"""
import os, runpy, socket, sys

def _blocked(*_a, **_k):
    sys.stderr.write("ZERO_CLOUD_VIOLATION: network access attempted while running a demo script\n")
    sys.stderr.flush()
    raise RuntimeError("ZERO_CLOUD_VIOLATION: network access is blocked in tests")

for _name in ("connect", "connect_ex"):
    setattr(socket.socket, _name, _blocked)
for _name in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex"):
    setattr(socket, _name, _blocked)

script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
runpy.run_path(script, run_name="__main__")
"""
VIOLATION_MARKER = "ZERO_CLOUD_VIOLATION"
DUMMY_SALT = "test-only-demo-salt"  # non-secret dummy value for the hash-salt env var
RUN_TIMEOUT = 120


@dataclass(frozen=True)
class Group:
    """One demo group: its code directory and (optional) matching walkthrough directory."""

    bundle: str
    name: str
    code_dir: Path
    doc_dir: Path | None

    @property
    def id(self) -> str:
        return f"{self.bundle}/{self.name}"


def _walkthrough_dirs(doc_root: Path, bundle: str) -> dict[str, Path]:
    """Map group name -> walkthrough directory for ``<NN>-<group>`` dirs of one bundle."""
    found: dict[str, Path] = {}
    bundle_dir = doc_root / bundle
    if bundle_dir.is_dir():
        for child in sorted(bundle_dir.iterdir()):
            match = re.fullmatch(r"(\d{2})-(.+)", child.name)
            if child.is_dir() and match:
                found[match.group(2)] = child
    return found


def discover_groups(
    code_root: Path = CODE_ROOT, doc_root: Path = DOC_ROOT
) -> list[Group]:
    """Discover code groups (and their walkthrough dir when one exists)."""
    groups: list[Group] = []
    for bundle in BUNDLES:
        bundle_dir = code_root / bundle
        docs = _walkthrough_dirs(doc_root, bundle)
        if not bundle_dir.is_dir():
            continue
        for child in sorted(bundle_dir.iterdir()):
            if child.is_dir() and not child.name.startswith((".", "__")):
                groups.append(Group(bundle, child.name, child, docs.get(child.name)))
    return groups


def structure_problems(
    code_root: Path = CODE_ROOT, doc_root: Path = DOC_ROOT
) -> list[str]:
    """Return one problem per structural contract violation (empty list means conforming)."""
    problems: list[str] = []
    for bundle in BUNDLES:
        bundle_dir = code_root / bundle
        groups = [g for g in discover_groups(code_root, doc_root) if g.bundle == bundle]
        if not groups:
            problems.append(f"{bundle}: bundle has no demo groups")
        if not (bundle_dir / "README.md").is_file():
            problems.append(f"{bundle}: missing bundle README.md in code directory")
        if not (doc_root / bundle / "index.md").is_file():
            problems.append(f"{bundle}: missing walkthrough index.md")
        code_names = {g.name for g in groups}
        for orphan in sorted(set(_walkthrough_dirs(doc_root, bundle)) - code_names):
            problems.append(
                f"{bundle}/{orphan}: walkthrough has no matching code group"
            )
        numbers = sorted(
            int(p.name[:2])
            for p in (doc_root / bundle).glob("[0-9][0-9]-*")
            if p.is_dir()
        )
        if numbers != sorted(set(numbers)):
            problems.append(f"{bundle}: duplicate walkthrough numbers {numbers}")
        for group in groups:
            for script in REQUIRED_SCRIPTS:
                if not (group.code_dir / script).is_file():
                    problems.append(f"{group.id}: missing {script}")
            if group.doc_dir is None:
                problems.append(
                    f"{group.id}: no walkthrough directory <NN>-{group.name}"
                )
                continue
            for page in ("README.md", "TEST_PLAN.md"):
                if not (group.doc_dir / page).is_file():
                    problems.append(f"{group.id}: walkthrough missing {page}")
    return problems


def _headings(text: str) -> str:
    return " ".join(re.findall(r"^#{1,6}\s+(.*)$", text, re.MULTILINE)).lower()


def page_problems(group: Group) -> list[str]:
    """Return walkthrough content problems for one group."""
    problems: list[str] = []
    if group.doc_dir is None:
        return [f"{group.id}: no walkthrough directory"]
    pages = (
        ("README.md", README_HEADINGS),
        ("TEST_PLAN.md", TEST_PLAN_HEADINGS),
    )
    for page, required in pages:
        path = group.doc_dir / page
        if not path.is_file():
            problems.append(f"{group.id}: {page} missing")
            continue
        text = path.read_text(encoding="utf-8")
        heads = _headings(text)
        problems += [
            f"{group.id}: {page} lacks a heading containing {h!r}"
            for h in required
            if h not in heads
        ]
        lines = text.lower().splitlines()
        first = next(
            (i for i, line in enumerate(lines, 1) if NOT_EXECUTED_LABEL in line), None
        )
        if first is None:
            problems.append(
                f"{group.id}: {page} lacks a visible 'not executed in Fabric' label"
            )
        elif first > LABEL_MAX_LINE:
            problems.append(
                f"{group.id}: {page} 'not executed in Fabric' label first appears at line {first} (> {LABEL_MAX_LINE})"
            )
        if page == "README.md":
            body = text.lower()
            problems += [
                f"{group.id}: README.md never covers {t!r}"
                for t in README_BODY_TOPICS
                if t not in body
            ]
    return problems


def _load_preview_groups() -> set[str]:
    """Groups with at least one public-preview matrix row."""
    data = yaml.safe_load(MATRIX_PATH.read_text(encoding="utf-8"))
    return {
        row["demo_group"]
        for row in data["capabilities"]
        if row.get("demo_group") and row.get("availability") == "public-preview"
    }


# --------------------------------------------------------------------------- static checks

_NAME_MATCH_CALLS = {"startswith", "endswith", "match", "search", "fullmatch"}
_WILDCARD_CALLS = {"fnmatch", "fnmatchcase", "glob", "iglob", "rglob"}
_EXACT_ID_SOURCES = ("created_item_ids", "ledger", "created_id")
_DELETE_OPT_INS = ("confirm-delete", "confirm_delete", "--cleanup")
_POLL_BOUND = re.compile(
    r"max|attempt|timeout|deadline|retries|budget|limit|remaining", re.IGNORECASE
)
_SECRET_VALUE_PATTERNS = (
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/-]{20,}"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}"),
    re.compile(r"SharedAccessSignature\s+sr="),
    re.compile(r"[?&]sig=[A-Za-z0-9%+/=]{20,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
)
_SECRET_NAME = re.compile(
    r"(secret|password|passwd|api_?key|access_?key|account_?key|sas_?token|bearer)",
    re.IGNORECASE,
)
_TMP_PATH = re.compile(r"^/tmp(/|$)")


def _strings(tree: ast.AST) -> Iterable[ast.Constant]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node


def _delete_nodes(tree: ast.AST) -> list[ast.AST]:
    """HTTP DELETE issuers: a ``"DELETE"`` method argument/value or a ``.delete(...)`` call.

    A ``"DELETE"`` inside a list/tuple/set/comparison is a data value (for example a SQL
    verb in synthetic audit rows), not an HTTP method, and is ignored.
    """
    parents = {
        child: parent
        for parent in ast.walk(tree)
        for child in ast.iter_child_nodes(parent)
    }
    found: list[ast.AST] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value == "DELETE":
            if isinstance(parents.get(node), (ast.Call, ast.keyword, ast.Dict)):
                found.append(node)
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "delete"
            and (node.args or node.keywords)
        ):
            found.append(node)
    return found


def _call_name(call: ast.Call) -> str:
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return call.func.id if isinstance(call.func, ast.Name) else ""


def static_problems(source: str, label: str) -> list[str]:
    """Return unsafe-side-effect findings for one Python source text."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [f"{label}: does not parse ({exc.msg})"]
    problems: list[str] = []

    # dbutils: any use as a name, attribute base or import (docstrings/comments are ignored).
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "dbutils":
            problems.append(
                f"{label}:{node.lineno}: uses dbutils (use notebookutils/mssparkutils)"
            )
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] + (
                [node.module]
                if isinstance(node, ast.ImportFrom) and node.module
                else []
            )
            if any("dbutils" in n for n in names):
                problems.append(f"{label}:{node.lineno}: imports dbutils")

    # local /tmp checkpoints
    for const in _strings(tree):
        if _TMP_PATH.match(str(const.value)):
            problems.append(
                f"{label}:{const.lineno}: local /tmp path {const.value[:40]!r} (use a OneLake path)"
            )

    # unbounded polling
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.While)
            and isinstance(node.test, ast.Constant)
            and node.test.value is True
        ):
            idents = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {
                n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)
            }
            if not any(_POLL_BOUND.search(i) for i in idents):
                problems.append(
                    f"{label}:{node.lineno}: 'while True' loop without a max-attempts/timeout bound"
                )

    # hard-coded secrets
    for const in _strings(tree):
        for pattern in _SECRET_VALUE_PATTERNS:
            if pattern.search(str(const.value)):
                problems.append(
                    f"{label}:{const.lineno}: hard-coded credential-shaped string"
                )
                break
    for node in ast.walk(tree):
        targets: list[ast.expr] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets, value = list(node.targets), node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        if not (isinstance(value, ast.Constant) and isinstance(value.value, str)):
            continue
        text = value.value
        if (
            len(text) < 12
            or " " in text
            or "<" in text
            or text.startswith(("http://", "https://", "/"))
        ):
            continue
        for target in targets:
            ident = (
                target.id
                if isinstance(target, ast.Name)
                else target.attr
                if isinstance(target, ast.Attribute)
                else ""
            )
            if (
                ident
                and _SECRET_NAME.search(ident)
                and not ident.upper().endswith(("_ENV", "_VAR"))
            ):
                problems.append(
                    f"{label}:{node.lineno}: '{ident}' assigned a literal that looks like a secret"
                )

    # deletes: exact-id gating, explicit opt-in, no wildcard / name-match selection
    deletes = _delete_nodes(tree)
    if deletes:
        if not any(token in source for token in _EXACT_ID_SOURCES):
            problems.append(
                f"{label}: issues DELETE without exact-id gating (scope 'created_item_ids' or a recorded ledger/created id)"
            )
        # Accepted opt-ins: an explicit flag, or the run-scoped lifecycle used by the create/verify/delete
        # smoke tests (an id the script created in this run, re-read and display-name checked before deletion).
        lifecycle = "created_id" in source and "displayName" in source
        if not lifecycle and not any(token in source for token in _DELETE_OPT_INS):
            problems.append(
                f"{label}: issues DELETE without an explicit opt-in (--confirm-delete or --cleanup)"
            )
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and node.value.startswith("/v1/")
                and "*" in node.value
            ):
                problems.append(
                    f"{label}:{node.lineno}: wildcard in API path {node.value[:50]!r} in a file that deletes"
                )
            if isinstance(node, ast.Call) and _call_name(node) in _WILDCARD_CALLS:
                problems.append(
                    f"{label}:{node.lineno}: wildcard selection ({_call_name(node)}) in a file that deletes"
                )
            if isinstance(node, (ast.If, ast.IfExp)):
                selector = [
                    c
                    for c in ast.walk(node.test)
                    if isinstance(c, ast.Call) and _call_name(c) in _NAME_MATCH_CALLS
                ]
                body = node.body if isinstance(node.body, list) else [node.body]
                if selector and any(
                    d in ast.walk(stmt) for stmt in body for d in deletes
                ):
                    problems.append(
                        f"{label}:{node.lineno}: delete selected by a name/pattern match ({_call_name(selector[0])}); use an exact recorded id"
                    )
    return problems


def demo_python_files(group: Group) -> list[Path]:
    """All demo code files for a group (sample_inputs data is excluded)."""
    return sorted(
        p
        for p in group.code_dir.rglob("*.py")
        if "sample_inputs" not in p.relative_to(group.code_dir).parts
    )


# --------------------------------------------------------------------------- script runner


def clean_env(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    """Environment with no cloud/demo configuration, plus ``extra``."""
    drop = (
        "FABRIC_",
        "DEMO_",
        "AZURE_",
        "AWS_",
        "GOOGLE_",
        "DATABRICKS_",
        "SNOWFLAKE_",
        "PURVIEW_",
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env.update(extra or {})
    return env


def run_blocked(
    script: Path, args: list[str], cwd: Path, env: Mapping[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run ``script`` with sockets blocked; a blocked call is reported in stderr."""
    return subprocess.run(
        [sys.executable, "-c", WRAPPER, str(script), *args],
        cwd=cwd,
        env=dict(env),
        capture_output=True,
        text=True,
        timeout=RUN_TIMEOUT,
        check=False,
    )


def assert_no_network(proc: subprocess.CompletedProcess[str], what: str) -> None:
    """Fail with a clear message when the socket guard fired."""
    if VIOLATION_MARKER in proc.stderr or VIOLATION_MARKER in proc.stdout:
        pytest.fail(
            f"{what} attempted a network/cloud call (blocked by the test guard).\n{proc.stderr[-800:]}"
        )


def tree_bytes(root: Path) -> dict[str, bytes]:
    """Relative path -> file bytes for every file under ``root``."""
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


# --------------------------------------------------------------------------- parametrization

GROUPS = discover_groups()
GROUP_PARAMS = [pytest.param(g, id=g.id) for g in GROUPS]
PREVIEW_GROUPS = _load_preview_groups()


def generate_twice(
    group: Group, base: Path
) -> tuple[Path, Path, subprocess.CompletedProcess[str]]:
    """Run the generator twice into two fresh directories."""
    script = group.code_dir / "generate_sample_inputs.py"
    env = clean_env({"FABRIC_POC_HASH_SALT": DUMMY_SALT})
    out_a, out_b = base / "a", base / "b"
    proc = run_blocked(script, ["--out", str(out_a)], base, env)
    assert_no_network(proc, f"{group.id} generate_sample_inputs.py")
    if proc.returncode == 0:
        proc_b = run_blocked(script, ["--out", str(out_b)], base, env)
        assert_no_network(proc_b, f"{group.id} generate_sample_inputs.py (second run)")
        if proc_b.returncode != 0:
            proc = proc_b
    return out_a, out_b, proc


# --------------------------------------------------------------------------- tests: structure


def test_demo_groups_discovered() -> None:
    assert len(GROUPS) >= 32, f"expected at least 32 demo groups, found {len(GROUPS)}"


def test_structure_has_no_problems() -> None:
    problems = structure_problems()
    assert not problems, "structure violations:\n" + "\n".join(problems)


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_walkthrough_pages_meet_contract(group: Group) -> None:
    problems = page_problems(group)
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_preview_groups_are_labelled(group: Group) -> None:
    if group.name not in PREVIEW_GROUPS:
        return  # nothing to label: the matrix lists no public-preview rows for this group
    assert group.doc_dir is not None
    text = (group.doc_dir / "README.md").read_text(encoding="utf-8")
    assert re.search(r"\bpreview\b", text, re.IGNORECASE), (
        f"{group.id}: matrix lists public-preview capabilities but README.md has no preview label"
    )


def test_every_matrix_preview_group_exists() -> None:
    names = {g.name for g in GROUPS}
    assert names >= PREVIEW_GROUPS, (
        f"matrix preview groups with no demo group: {sorted(PREVIEW_GROUPS - names)}"
    )


# --------------------------------------------------------------------------- tests: behaviour


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_sample_inputs_deterministic_and_validate(group: Group, tmp_path: Path) -> None:
    out_a, out_b, proc = generate_twice(group, tmp_path)
    assert proc.returncode == 0, (
        f"{group.id}: generator exited {proc.returncode}\n{proc.stderr[-800:]}"
    )
    first, second = tree_bytes(out_a), tree_bytes(out_b)
    assert first, f"{group.id}: generator produced no files"
    assert any(first.values()), f"{group.id}: generator produced only empty files"
    assert first == second, (
        f"{group.id}: generator output is not deterministic "
        f"(differing files: {sorted(k for k in first.keys() | second.keys() if first.get(k) != second.get(k))[:5]})"
    )
    env = clean_env({"FABRIC_POC_HASH_SALT": DUMMY_SALT})
    validation = run_blocked(
        group.code_dir / "local_validation.py", ["--inputs", str(out_a)], tmp_path, env
    )
    assert_no_network(validation, f"{group.id} local_validation.py")
    assert validation.returncode == 0, (
        f"{group.id}: local_validation.py exited {validation.returncode}\n{validation.stdout[-500:]}\n{validation.stderr[-800:]}"
    )


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_preflight_fails_without_configuration(group: Group, tmp_path: Path) -> None:
    proc = run_blocked(group.code_dir / "preflight.py", [], tmp_path, clean_env())
    assert_no_network(proc, f"{group.id} preflight.py")
    assert proc.returncode != 0, (
        f"{group.id}: preflight.py exited 0 with no configuration/scope"
    )


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_cloud_smoke_dry_run_default(group: Group, tmp_path: Path) -> None:
    proc = run_blocked(group.code_dir / "cloud_smoke.py", [], tmp_path, clean_env())
    assert_no_network(proc, f"{group.id} cloud_smoke.py")
    assert proc.returncode == 0, (
        f"{group.id}: cloud_smoke.py with no args exited {proc.returncode}\n{proc.stderr[-800:]}"
    )


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_cloud_smoke_execute_requires_scope(group: Group, tmp_path: Path) -> None:
    proc = run_blocked(
        group.code_dir / "cloud_smoke.py", ["--execute"], tmp_path, clean_env()
    )
    assert_no_network(proc, f"{group.id} cloud_smoke.py --execute")
    assert proc.returncode != 0, (
        f"{group.id}: cloud_smoke.py --execute without a scope file exited 0"
    )


# --------------------------------------------------------------------------- tests: static


@pytest.mark.parametrize("group", GROUP_PARAMS)
def test_demo_code_has_no_unsafe_side_effects(group: Group) -> None:
    problems: list[str] = []
    for path in demo_python_files(group):
        problems += static_problems(
            path.read_text(encoding="utf-8"), f"{group.id}/{path.name}"
        )
    assert not problems, "\n".join(problems)


# --------------------------------------------------------------------------- negative tests


def _make_fake_tree(tmp_path: Path, *, with_test_plan: bool) -> tuple[Path, Path]:
    code, docs = tmp_path / "code", tmp_path / "docs"
    for bundle in BUNDLES:
        (code / bundle).mkdir(parents=True)
        (code / bundle / "README.md").write_text("# bundle\n", encoding="utf-8")
        (docs / bundle).mkdir(parents=True)
        (docs / bundle / "index.md").write_text("# index\n", encoding="utf-8")
    for bundle in BUNDLES:
        group = code / bundle / "demo-group"
        group.mkdir()
        for script in REQUIRED_SCRIPTS:
            (group / script).write_text("", encoding="utf-8")
        walk = docs / bundle / "01-demo-group"
        walk.mkdir()
        (walk / "README.md").write_text("# readme\n", encoding="utf-8")
        if with_test_plan:
            (walk / "TEST_PLAN.md").write_text("# plan\n", encoding="utf-8")
    return code, docs


def test_negative_complete_fake_tree_passes_structure(tmp_path: Path) -> None:
    code, docs = _make_fake_tree(tmp_path, with_test_plan=True)
    assert structure_problems(code, docs) == []


def test_negative_missing_test_plan_is_caught(tmp_path: Path) -> None:
    code, docs = _make_fake_tree(tmp_path, with_test_plan=False)
    problems = structure_problems(code, docs)
    assert any("walkthrough missing TEST_PLAN.md" in p for p in problems)


def test_negative_missing_script_orphan_doc_and_empty_bundle_are_caught(
    tmp_path: Path,
) -> None:
    code, docs = _make_fake_tree(tmp_path, with_test_plan=True)
    (code / "analytics" / "demo-group" / "preflight.py").unlink()
    (docs / "operations" / "02-orphan").mkdir()
    for child in (code / "intelligence" / "demo-group").iterdir():
        child.unlink()
    (code / "intelligence" / "demo-group").rmdir()
    problems = structure_problems(code, docs)
    assert any("analytics/demo-group: missing preflight.py" in p for p in problems)
    assert any(
        "operations/orphan: walkthrough has no matching code group" in p
        for p in problems
    )
    assert any("intelligence: bundle has no demo groups" in p for p in problems)


def test_negative_socket_use_is_caught(tmp_path: Path) -> None:
    script = tmp_path / "phone_home.py"
    script.write_text(
        "import socket\n"
        "try:\n"
        "    socket.create_connection(('example.invalid', 443), timeout=1)\n"
        "except RuntimeError:\n"
        "    pass\n",
        encoding="utf-8",
    )
    proc = run_blocked(script, [], tmp_path, clean_env())
    with pytest.raises(pytest.fail.Exception, match="attempted a network/cloud call"):
        assert_no_network(proc, "fake script")


def test_negative_wrapper_passes_clean_script(tmp_path: Path) -> None:
    script = tmp_path / "quiet.py"
    script.write_text("import sys\nprint('hi', sys.argv[1:])\n", encoding="utf-8")
    proc = run_blocked(script, ["x"], tmp_path, clean_env())
    assert_no_network(proc, "quiet script")
    assert proc.returncode == 0
    assert "['x']" in proc.stdout


def test_negative_missing_not_executed_label_is_caught(tmp_path: Path) -> None:
    code, docs = _make_fake_tree(tmp_path, with_test_plan=True)
    group = Group(
        "data-movement",
        "demo-group",
        code / "data-movement" / "demo-group",
        docs / "data-movement" / "01-demo-group",
    )
    problems = page_problems(group)
    assert any("not executed in Fabric" in p for p in problems)
    assert any("lacks a heading containing 'prerequisites'" in p for p in problems)


WILDCARD_DELETE = """
import fnmatch
import requests

def cleanup(items, token):
    for item in items:
        if fnmatch.fnmatch(item["displayName"], "demo-*"):
            requests.delete("https://api.fabric.microsoft.com/v1/items/" + item["id"])
"""

NAME_MATCH_DELETE = """
def cleanup(items, call):
    for item in items:
        if item["displayName"].startswith("demo"):
            call("DELETE", "/v1/items/" + item["id"])
"""

UNBOUNDED_POLL = """
import time

def wait(get):
    while True:
        if get() == "Completed":
            return
        time.sleep(5)
"""

BOUNDED_POLL = """
import time

MAX_POLLS = 3

def wait(get):
    attempt = 0
    while True:
        attempt += 1
        if get() == "Completed" or attempt >= MAX_POLLS:
            return
        time.sleep(5)
"""

GATED_DELETE = """
def cleanup(scope, confirm_delete, call):
    created = set(scope["created_item_ids"])
    if not confirm_delete:
        return
    for item in scope["resources"]["ids"]:
        if item in created:
            call("DELETE", "/v1/items/" + item)
"""


@pytest.mark.parametrize(
    ("source", "needle"),
    [
        pytest.param(WILDCARD_DELETE, "wildcard selection", id="wildcard-delete"),
        pytest.param(WILDCARD_DELETE, "exact-id gating", id="ungated-delete"),
        pytest.param(NAME_MATCH_DELETE, "name/pattern match", id="name-match-delete"),
        pytest.param(UNBOUNDED_POLL, "while True", id="unbounded-poll"),
        pytest.param("x = dbutils.fs.ls('/')\n", "dbutils", id="dbutils"),
        pytest.param("CKPT = '/tmp/checkpoints/x'\n", "/tmp", id="tmp-checkpoint"),
        pytest.param(
            "API_KEY = 'abcd1234efgh5678ijkl'\n", "secret", id="secret-assignment"
        ),
        pytest.param(
            "H = 'Bearer abcdefghijklmnopqrstuvwxyz0123'\n",
            "credential-shaped",
            id="bearer-literal",
        ),
    ],
)
def test_negative_static_checker_catches(source: str, needle: str) -> None:
    problems = static_problems(source, "fake")
    assert any(needle in p for p in problems), problems


@pytest.mark.parametrize(
    "source",
    [
        BOUNDED_POLL,
        GATED_DELETE,
        "TOKEN_SCOPE = 'https://api.fabric.microsoft.com/.default'\n",
    ],
)
def test_negative_static_checker_allows_safe_code(source: str) -> None:
    assert static_problems(source, "fake") == []
