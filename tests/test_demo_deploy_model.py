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


def _manifest() -> manifest.UseCase:
    """Inline fixture manifest, independent of the shipped use-case YAMLs."""
    return manifest.parse(
        {
            "id": "casino",
            "title": "Casino Fixture",
            "generators": [{"key": "slot_telemetry", "records": 100}],
            "uploads": [{"source": "a.parquet", "target": "Files/output/a.parquet"}],
            "notebooks": {
                "bronze": ["notebooks/bronze/01_bronze_slot_telemetry.py"],
                "silver": ["notebooks/silver/01_silver_slot_cleansed.py"],
                "gold": ["notebooks/gold/01_gold_slot_performance.py"],
            },
            "gold_tables": [
                "gold_slot_performance",
                "gold_compliance_reporting",
                "gold_financial_summary",
            ],
            "measures": [
                {
                    "name": "Net Win",
                    "table": "gold_slot_performance",
                    "expression": "SUM(gold_slot_performance[net_win])",
                    "format": "$#,0",
                },
                {
                    "name": "CTR Filed",
                    "table": "gold_compliance_reporting",
                    "expression": "SUM(gold_compliance_reporting[ctr_filed])",
                },
            ],
            "dax_smoke": 'EVALUATE ROW("Net Win", [Net Win])',
            "agent": {
                "instructions": "You answer questions about a casino floor.",
                "fewshots": [
                    {
                        "question": f"Question {i}?",
                        "query": f"SELECT {i} FROM gold_slot_performance",
                    }
                    for i in range(3)
                ],
            },
        },
        "inline-casino",
    )


@pytest.fixture
def files() -> dict[str, str]:
    uc = _manifest()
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
    assert (
        "measure 'CTR Filed'"
        in files["definition/tables/gold_compliance_reporting.tmdl"]
    )


def test_relationships() -> None:
    uc = _manifest()
    uc.relationships = [
        manifest.Relationship(
            "gold_slot_performance",
            "machine_id",
            "gold_financial_summary",
            "total_volume",
        )
    ]
    out = model.build_tmdl(uc, SQL, COLUMNS)["definition/relationships.tmdl"]
    assert "fromColumn: gold_slot_performance.machine_id" in out
    assert "toColumn: gold_financial_summary.total_volume" in out


def test_missing_columns_raise() -> None:
    uc = _manifest()
    with pytest.raises(ValueError, match="gold_financial_summary"):
        model.build_tmdl(
            uc, SQL, {k: v for k, v in COLUMNS.items() if k != "gold_financial_summary"}
        )


def test_model_definition_parts(files) -> None:  # type: ignore[no-untyped-def]
    parts = model.model_definition(files)["parts"]
    assert all(p["payloadType"] == "InlineBase64" for p in parts)


def test_state_columns_get_geography_category() -> None:
    uc = _manifest()
    cols = [
        ("state", "varchar"),
        ("primary_state", "varchar"),
        ("home_state", "varchar"),
        ("statement", "varchar"),
    ]
    text = model._table_tmdl(uc, uc.gold_tables[0], cols)
    assert text.count("dataCategory: StateOrProvince") == 3
    expected = (
        "\t\tdataType: string\n\t\tdataCategory: StateOrProvince\n\t\tsummarizeBy: none"
    )
    assert expected in text


# ------------------------------------------------------ object-level security
def _with_governance(block: dict | None) -> manifest.UseCase:
    uc = _manifest()
    if block is None:
        return uc
    spec = manifest._parse_governance(block, "t", uc.gold_tables)
    return manifest.UseCase(**{**uc.__dict__, "governance": spec})


def test_no_governance_lists_means_unchanged_output() -> None:
    plain = model.build_tmdl(_manifest(), SQL, COLUMNS)
    for block in (
        None,
        {},
        {"tags": ["a"], "label": "General"},
        {"restricted_tables": ["lakehouse_only"]},
    ):
        assert model.build_tmdl(_with_governance(block), SQL, COLUMNS) == plain
    assert not any("roles/" in p for p in plain)
    assert "ref role" not in plain["definition/model.tmdl"]


def test_restricted_columns_emit_an_ols_role() -> None:
    uc = _with_governance(
        {
            "restricted_columns": {"gold_slot_performance": ["net_win"]},
            "restricted_tables": ["gold_financial_summary"],
        }
    )
    out = model.build_tmdl(uc, SQL, COLUMNS)
    role = out["definition/roles/GovernedViewers.tmdl"]
    assert "role GovernedViewers" in role
    assert "modelPermission: read" in role
    assert "tablePermission gold_financial_summary" in role
    assert "columnPermission net_win" in role
    assert role.count("metadataPermission: none") == 2
    assert "ref role GovernedViewers" in out["definition/model.tmdl"]
    base = model.build_tmdl(_manifest(), SQL, COLUMNS)
    skip = {"definition/roles/GovernedViewers.tmdl", "definition/model.tmdl"}
    assert {k: v for k, v in out.items() if k not in skip} == {
        k: v for k, v in base.items() if k != "definition/model.tmdl"
    }


def test_role_hidden_columns_also_count() -> None:
    uc = _with_governance(
        {
            "roles": [
                {
                    "name": "R",
                    "tables": ["gold_slot_performance"],
                    "hidden_columns": {"gold_slot_performance": ["zone"]},
                }
            ]
        }
    )
    role = model.build_tmdl(uc, SQL, COLUMNS)["definition/roles/GovernedViewers.tmdl"]
    assert "columnPermission zone" in role


def test_allow_missing_columns_is_opt_in() -> None:
    with pytest.raises(ValueError):
        model.build_tmdl(_manifest(), SQL, {})
    files = model.build_tmdl(_manifest(), SQL, {}, allow_missing_columns=True)
    assert "definition/tables/gold_slot_performance.tmdl" in files


def test_state_code_and_name_get_geography_category() -> None:
    uc = _manifest()
    cols = [
        ("state_code", "varchar"),
        ("state_name", "varchar"),
        ("statement_code", "varchar"),
        ("state_count", "bigint"),
    ]
    text = model._table_tmdl(uc, uc.gold_tables[0], cols)
    assert text.count("dataCategory: StateOrProvince") == 2
    assert model._is_state_column("State_Code")
    assert not model._is_state_column("statement_code")
    assert not model._is_state_column("state_count")
