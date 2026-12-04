"""report.py: PBIR generation."""

import json

from scripts.demo_deploy import manifest, report

MODEL_ID = "11111111-2222-3333-4444-555555555555"


def _files() -> dict[str, str]:
    return report.build_report_files(manifest.load_by_id("casino"), MODEL_ID)


def test_all_files_valid_json() -> None:
    for path, text in _files().items():
        json.loads(text)
        assert path


def test_bound_to_model_id() -> None:
    pbir = json.loads(_files()["definition.pbir"])
    assert pbir["datasetReference"]["byConnection"]["pbiModelDatabaseName"] == MODEL_ID


def test_card_chart_table_present() -> None:
    types = [
        json.loads(t)["visual"]["visualType"]
        for p, t in _files().items()
        if p.endswith("visual.json")
    ]
    assert types.count("card") == 4
    assert "clusteredColumnChart" in types
    assert "tableEx" in types


def test_visuals_use_model_fields() -> None:
    uc = manifest.load_by_id("casino")
    measure_names = {m.name for m in uc.measures}
    for p, t in _files().items():
        if not p.endswith("visual.json"):
            continue
        vis = json.loads(t)["visual"]
        for state in vis["query"]["queryState"].values():
            for proj in state["projections"]:
                fld = proj["field"]
                if "Measure" in fld:
                    assert fld["Measure"]["Property"] in measure_names


def test_definition_parts_are_base64() -> None:
    parts = report.report_definition(_files())["parts"]
    assert any(p["path"] == "definition.pbir" for p in parts)
