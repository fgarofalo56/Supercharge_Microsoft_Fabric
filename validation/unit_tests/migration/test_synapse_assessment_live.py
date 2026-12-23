"""Tests for the live pipeline and notebook inventory in Tutorial 41's 01_assessment.py.

The Azure SDK is not a repo dependency, so these use stand-ins with the same
attribute names as the ``azure-synapse-artifacts`` models.
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[3]
    / "docs/tutorials/41-synapse-to-fabric/01_assessment.py"
)


@pytest.fixture(scope="module")
def assessment() -> ModuleType:
    spec = importlib.util.spec_from_file_location("synapse_assessment_t41", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses resolve annotations through this
    spec.loader.exec_module(module)
    return module


def _act(kind: str, **extra: Any) -> SimpleNamespace:
    return SimpleNamespace(type=kind, **extra)


def _call(name: str) -> SimpleNamespace:
    return _act("ExecutePipeline", pipeline=SimpleNamespace(reference_name=name))


def _notebook(name: str, cells: Any, language: str | None) -> SimpleNamespace:
    info = SimpleNamespace(name=language) if language else None
    return SimpleNamespace(
        name=name,
        properties=SimpleNamespace(
            cells=cells, metadata=SimpleNamespace(language_info=info)
        ),
    )


def test_pipeline_counts_nested_activities(assessment: ModuleType) -> None:
    pipeline = SimpleNamespace(
        name="pl_load",
        activities=[
            _act("ForEach", activities=[_act("Copy"), _act("ExecuteDataFlow")]),
            _act(
                "IfCondition",
                if_true_activities=[_call("pl_a")],
                if_false_activities=None,
            ),
            _act(
                "Switch",
                cases=[SimpleNamespace(activities=[_call("pl_a")])],
                default_activities=[_call("pl_b")],
            ),
        ],
    )
    entry = assessment._pipeline_entry(pipeline)
    assert entry.activity_count == 8
    assert entry.has_data_flow is True
    assert entry.dependency_count == 2  # pl_a is called twice


def test_empty_pipeline(assessment: ModuleType) -> None:
    entry = assessment._pipeline_entry(
        SimpleNamespace(name="pl_empty", activities=None)
    )
    assert (entry.activity_count, entry.has_data_flow, entry.dependency_count) == (
        0,
        False,
        0,
    )


def test_notebook_counts_magics_in_code_cells_only(assessment: ModuleType) -> None:
    cells = [
        SimpleNamespace(cell_type="code", source=["%%sql\n", "SELECT 5 % 2\n"]),
        SimpleNamespace(cell_type="code", source=["%run nb_common\n", "x = 1"]),
        SimpleNamespace(cell_type="markdown", source=["%not a magic"]),
    ]
    entry = assessment._notebook_entry(_notebook("nb_load", cells, "Scala"))
    assert (entry.cell_count, entry.magic_command_count, entry.language) == (
        3,
        2,
        "scala",
    )


def test_notebook_without_language(assessment: ModuleType) -> None:
    entry = assessment._notebook_entry(_notebook("nb_blank", None, None))
    assert (entry.cell_count, entry.language) == (0, "unknown")


def _patch_azure(
    assessment: ModuleType, monkeypatch: pytest.MonkeyPatch, artifacts: Any
) -> list[str]:
    endpoints: list[str] = []

    def make_client(_credential: Any, endpoint: str) -> Any:
        endpoints.append(endpoint)
        return artifacts

    pools = SimpleNamespace(
        list_by_workspace=lambda _rg, _ws: [SimpleNamespace(name="dw1")]
    )
    monkeypatch.setenv("AZURE_SUBSCRIPTION_ID", "00000000-0000-0000-0000-000000000000")
    monkeypatch.setattr(assessment, "_AZURE_SDK_AVAILABLE", True)
    monkeypatch.setattr(assessment, "DefaultAzureCredential", lambda: None)
    monkeypatch.setattr(
        assessment,
        "SynapseManagementClient",
        lambda _c, _s: SimpleNamespace(sql_pools=pools),
    )
    monkeypatch.setattr(assessment, "ArtifactsClient", make_client)
    return endpoints


LIVE_ARGS = ["inventory", "--synapse-workspace", "syn1", "--resource-group", "rg1"]


def test_live_inventory_reaches_the_csv(
    assessment: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    artifacts = SimpleNamespace(
        pipeline=SimpleNamespace(
            get_pipelines_by_workspace=lambda: [
                SimpleNamespace(name="pl_one", activities=[_act("Copy")])
            ]
        ),
        notebook=SimpleNamespace(
            get_notebooks_by_workspace=lambda: [_notebook("nb_one", [], "python")]
        ),
    )
    endpoints = _patch_azure(assessment, monkeypatch, artifacts)
    assert assessment.main([*LIVE_ARGS, "--output-dir", str(tmp_path)]) == 0
    assert endpoints == ["https://syn1.dev.azuresynapse.net"]
    text = (tmp_path / "inventory.csv").read_text(encoding="utf-8")
    assert all(name in text for name in ("dw1", "pl_one", "nb_one"))


def test_artifact_access_failure_is_an_error(
    assessment: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def denied() -> None:
        raise PermissionError("403 Forbidden")

    artifacts = SimpleNamespace(
        pipeline=SimpleNamespace(get_pipelines_by_workspace=denied)
    )
    _patch_azure(assessment, monkeypatch, artifacts)
    assert assessment.main([*LIVE_ARGS, "--output-dir", str(tmp_path)]) == 1
    assert "Synapse Artifact User" in caplog.text
    assert not (tmp_path / "inventory.csv").exists()
