"""In-Fabric Document Intelligence extraction notebook: offline checks (no network, no Fabric)."""

import importlib.util
from pathlib import Path

import pytest

from data_generation.generators.va.claims_forms import FIELDS

NOTEBOOK = (
    Path(__file__).resolve().parents[3]
    / "notebooks"
    / "bronze"
    / "62_va_claimsdi_extract.py"
)
MANIFEST = (
    Path(__file__).resolve().parents[3]
    / "scripts"
    / "demo_deploy"
    / "usecases"
    / "va-claims-document-intelligence.yaml"
)


@pytest.fixture(scope="module")
def nb():
    spec = importlib.util.spec_from_file_location("claimsdi_extract_nb", NOTEBOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # no config under /lakehouse/default, so it skips
    return module


def test_without_config_it_skips_and_keeps_the_existing_extraction(nb) -> None:
    assert nb.RESULT.startswith("skipped: no config")
    assert "keeping the existing extraction" in nb.RESULT


def test_field_map_matches_the_generator(nb) -> None:
    assert nb.FIELDS == FIELDS


def test_best_confidence_pair_wins_per_field(nb) -> None:
    body = {
        "analyzeResult": {
            "keyValuePairs": [
                {
                    "key": {"content": "Claim ID:"},
                    "value": {
                        "content": "CLM-1",
                        "boundingRegions": [{"pageNumber": 1}],
                    },
                    "confidence": 0.7,
                },
                {
                    "key": {"content": "claim id"},
                    "value": {"content": "CLM-2"},
                    "confidence": 0.9,
                },
                {
                    "key": {"content": "Conditions Claimed"},
                    "value": {"content": "Tinnitus,  Migraine"},
                    "confidence": 0.8,
                },
                {
                    "key": {"content": "Unrelated"},
                    "value": {"content": "x"},
                    "confidence": 1.0,
                },
            ]
        }
    }
    rows = nb.normalise_result("doc_0001", body)
    assert [r["field_name"] for r in rows] == ["claim_id", "conditions_claimed"]
    assert rows[0]["value"] == "CLM-2"
    assert rows[1] == {
        "doc_id": "doc_0001",
        "field_name": "conditions_claimed",
        "value": "Tinnitus, Migraine",
        "confidence": 0.8,
        "page": 2,
    }


def test_non_cognitive_endpoint_is_refused(nb, tmp_path, monkeypatch) -> None:
    cfg = tmp_path / "Files" / "config"
    cfg.mkdir(parents=True)
    (cfg / "va_claimsdi.json").write_text(
        '{"endpoint": "https://example.com", "key_vault_uri": "https://kv"}',
        encoding="utf-8",
    )
    monkeypatch.setattr(nb, "LAKEHOUSE_ROOT", str(tmp_path))
    with pytest.raises(nb.ExtractionSkippedError, match="cognitiveservices"):
        nb.load_settings()


def test_extraction_runs_first_in_the_pipeline() -> None:
    text = MANIFEST.read_text(encoding="utf-8")
    assert text.index("62_va_claimsdi_extract.py") < text.index(
        "notebooks/bronze/62_va_claimsdi.py"
    )


def test_lakehouse_path_refuses_escape(nb) -> None:
    with pytest.raises(ValueError):
        nb.lakehouse_path("../../etc/passwd")
    assert nb.lakehouse_path("Files/config/x.json").endswith("x.json")
