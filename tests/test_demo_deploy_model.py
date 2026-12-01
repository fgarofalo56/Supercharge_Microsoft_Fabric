"""model.py: TMDL generation from a fake column list (no network, no pyodbc)."""

import json

import pytest

from scripts.demo_deploy import manifest, model

SQL = {"connectionString": "example.datawarehouse.invalid", "id": "sql-endpoint-id"}
COLUMNS = {
    "gold_slot_performance": [
        ("machine_id", "varchar"),
        ("zone", "varchar"),
        ("business_date", "date"),
        ("total_coin_in", "decimal"),
        ("net_win", "float"),
        ("jackpot_payouts", "decimal"),
        ("total_games", "bigint"),
        ("flag", "bit"),
    ],
    "gold_compliance_reporting": [("ctr_filed", "bigint")],
    "gold_financial_summary": [("total_volume", "decimal")],
}


@pytest.fixture
def files() -> dict[str, str]:
    uc = manifest.load_by_id("casino")
    return model.build_tmdl(uc, SQL, COLUMNS)


def test_expression_format(files) -> None:  # type: ignore[no-untyped-def]
    expr = files["definition/expressions.tmdl"]
    assert expr.startswith("expression DatabaseQuery =")
    assert 'Sql.Database("example.datawarehouse.invalid", "sql-endpoint-id")' in expr


def test_files_present(files) -> None:  # type: ignore[no-untyped-def]
    for key in (
        "definition.pbism",
        "definition/database.tmdl",
        "definition/model.tmdl",
        "definition/expressions.tmdl",
        "definition/tables/gold_slot_performance.tmdl",
    ):
        assert key in files
    assert json.loads(files["definition.pbism"])["version"] == "4.0"
    assert "ref table gold_slot_performance" in files["definition/model.tmdl"]


def test_directlake_partition_and_types(files) -> None:  # type: ignore[no-untyped-def]
    t = files["definition/tables/gold_slot_performance.tmdl"]
    assert "mode: directLake" in t
    assert "entityName: gold_slot_performance" in t
    assert "expressionSource: DatabaseQuery" in t
    assert "column total_games\n\t\tdataType: int64" in t
    assert "column business_date\n\t\tdataType: dateTime" in t
    assert "column net_win\n\t\tdataType: double" in t
    assert "column flag\n\t\tdataType: boolean" in t
    assert "column zone\n\t\tdataType: string" in t


def test_measures(files) -> None:  # type: ignore[no-untyped-def]
    t = files["definition/tables/gold_slot_performance.tmdl"]
    assert "measure 'Net Win' = SUM(gold_slot_performance[net_win])" in t
    assert "formatString: $#,0" in t
    assert "measure 'CTR Filed'" in files["definition/tables/gold_compliance_reporting.tmdl"]


def test_relationships() -> None:
    uc = manifest.load_by_id("casino")
    uc.relationships = [
        manifest.Relationship(
            "gold_slot_performance", "machine_id", "gold_financial_summary", "total_volume"
        )
    ]
    out = model.build_tmdl(uc, SQL, COLUMNS)["definition/relationships.tmdl"]
    assert "fromColumn: gold_slot_performance.machine_id" in out
    assert "toColumn: gold_financial_summary.total_volume" in out


def test_missing_columns_raise() -> None:
    uc = manifest.load_by_id("casino")
    with pytest.raises(ValueError, match="gold_financial_summary"):
        model.build_tmdl(uc, SQL, {k: v for k, v in COLUMNS.items() if k != "gold_financial_summary"})


def test_model_definition_parts(files) -> None:  # type: ignore[no-untyped-def]
    parts = model.model_definition(files)["parts"]
    assert all(p["payloadType"] == "InlineBase64" for p in parts)
