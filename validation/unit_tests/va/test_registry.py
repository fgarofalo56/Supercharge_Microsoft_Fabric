"""Tests for the VA auto-registry and the no-real-data guard."""

from __future__ import annotations

import ast
import shutil
import sys
import uuid
from pathlib import Path

import pytest

from generators import va
from generators.dataset_catalog import DATASET_OUTPUTS, DEFAULT_COUNTS

HERE = Path(__file__).resolve().parent
VA_PACKAGE_DIR = HERE.parents[2] / "data_generation" / "generators" / "va"
FORBIDDEN_MODULES = {"requests", "urllib", "httpx", "aiohttp", "socket"}


def _make_package(tmp_path: Path, files: dict[str, str]) -> str:
    """Create a throwaway package on sys.path and return its (unique) name."""
    name = f"va_tmp_{uuid.uuid4().hex[:8]}"
    pkg = tmp_path / name
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    for fname, text in files.items():
        (pkg / fname).write_text(text, encoding="utf-8")
    sys.path.insert(0, str(tmp_path))
    return name


@pytest.fixture
def cleanup_path():
    before = list(sys.path)
    yield
    sys.path[:] = before


def test_registry_shapes_are_consistent() -> None:
    assert set(va.VA_BUILDERS) == set(va.VA_STEMS) == set(va.VA_DEFAULT_COUNTS)
    for key, stems in va.VA_STEMS.items():
        assert DATASET_OUTPUTS[key] == [f"{s}.parquet" for s in stems]
        assert DEFAULT_COUNTS[key] == va.VA_DEFAULT_COUNTS[key]


def test_every_default_count_is_bounded() -> None:
    for key, count in va.VA_DEFAULT_COUNTS.items():
        assert 0 < count <= 500_000, key


def test_discovery_with_valid_module(tmp_path: Path, cleanup_path) -> None:
    fixture = HERE / "_fake_va_module.py"
    name = _make_package(tmp_path, {})
    shutil.copy(fixture, tmp_path / name / "fake.py")
    (tmp_path / name / "_private.py").write_text("raise RuntimeError", encoding="utf-8")
    modules = va.discover(name, [str(tmp_path / name)])
    assert list(modules) == ["va_fake"]
    builders, stems, counts, env = va.build_registry(modules)
    assert stems == {"va_fake": ["bronze_va_fake_rows"]}
    assert counts == {"va_fake": 10}
    assert env == {"va_fake": ("VA_FAKE_ENV",)}
    frames = builders["va_fake"](5, 42, None, None)
    assert list(frames) == ["bronze_va_fake_rows"]
    assert len(frames["bronze_va_fake_rows"]) == 5


def test_malformed_module_raises_clear_error(tmp_path: Path, cleanup_path) -> None:
    name = _make_package(tmp_path, {"bad.py": 'KEY = "va_bad"\nSTEMS = ["x"]\n'})
    with pytest.raises(
        va.VaModuleError, match=r"missing required attribute.*DEFAULT_COUNT"
    ):
        va.discover(name, [str(tmp_path / name)])


def test_bad_attr_types_raise(tmp_path: Path, cleanup_path) -> None:
    src = (
        'KEY = "va_bad"\nSTEMS = "not-a-list"\nDEFAULT_COUNT = 5\n'
        "def build(output_dir, seed, records):\n    return {}\n"
    )
    name = _make_package(tmp_path, {"bad.py": src})
    with pytest.raises(va.VaModuleError, match="STEMS"):
        va.discover(name, [str(tmp_path / name)])


def test_duplicate_key_raises(tmp_path: Path, cleanup_path) -> None:
    fixture = (HERE / "_fake_va_module.py").read_text(encoding="utf-8")
    name = _make_package(tmp_path, {"one.py": fixture, "two.py": fixture})
    with pytest.raises(va.VaModuleError, match="duplicate"):
        va.discover(name, [str(tmp_path / name)])


def test_adapter_rejects_wrong_stems(tmp_path: Path, cleanup_path) -> None:
    src = (
        'KEY = "va_wrong"\nSTEMS = ["bronze_va_wrong_a"]\nDEFAULT_COUNT = 5\n'
        "def build(output_dir, seed, records):\n    return {'other': None}\n"
    )
    name = _make_package(tmp_path, {"wrong.py": src})
    modules = va.discover(name, [str(tmp_path / name)])
    builders, *_ = va.build_registry(modules)
    with pytest.raises(va.VaModuleError, match="expected exactly"):
        builders["va_wrong"](5, 42, None, None)


def _imported_names(tree: ast.AST) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level == 0:
                names.append(base)
                names.extend(f"{base}.{a.name}" for a in node.names)
    return names


def test_va_package_has_no_network_or_real_data_imports() -> None:
    files = sorted(VA_PACKAGE_DIR.glob("*.py"))
    assert files, "va package not found"
    problems: list[str] = []
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for name in _imported_names(tree):
            root = name.split(".")[0]
            if root in FORBIDDEN_MODULES or "open_data" in name.split("."):
                problems.append(f"{path.name}: imports {name}")
    assert not problems, "\n".join(problems)


def test_guard_detects_forbidden_import() -> None:
    tree = ast.parse("import requests\nfrom urllib.request import urlopen\n")
    roots = {n.split(".")[0] for n in _imported_names(tree)}
    assert roots & FORBIDDEN_MODULES == {"requests", "urllib"}
