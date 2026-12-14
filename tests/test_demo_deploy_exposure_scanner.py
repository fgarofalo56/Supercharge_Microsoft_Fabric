"""Tests for the safe-public-sharing exposure scanner and estate sweep.

The scanner lives in the demo group (``scripts/demos/fabric-capability-refresh/operations/
safe-public-sharing/``) and is loaded here by file path, the same way the demo deployer's
governance step loads it. Covered: both TMDL fixtures, parsing edge cases, false positives,
inputs that must never read as clean, the three sweep outcomes and AC25 (every committed
TMDL model in the repository, with a reasoned allow-list).

Run with ``python -m pytest tests/test_demo_deploy_exposure_scanner.py --noconftest -q``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GROUP = (
    REPO_ROOT
    / "scripts"
    / "demos"
    / "fabric-capability-refresh"
    / "operations"
    / "safe-public-sharing"
)
OVER_WIDE = GROUP / "fixtures" / "over_wide"
GOVERNED = GROUP / "fixtures" / "governed"
SWEEP_FIXTURES = GROUP / "fixtures" / "sweep"


def _load(name: str, *, register: bool = True) -> Any:
    spec = importlib.util.spec_from_file_location(f"_t_{name}", GROUP / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    if register:
        sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


scanner = _load("exposure_scanner")
sweep_mod = _load("exposure_sweep")


def read_dir(directory: Path) -> dict[str, str]:
    return {
        p.relative_to(directory).as_posix(): p.read_text(encoding="utf-8")
        for p in sorted(directory.rglob("*.tmdl"))
    }


# Every planted blocking finding in the over-wide fixture: (table, column, kind).
PLANTED = {
    ("person_detail", "person_id", "detail-grain"),
    ("person_detail", "first_name", "sensitive-name"),
    ("person_detail", "first_name", "hidden-column"),
    ("person_detail", "last_name", "sensitive-name"),
    ("person_detail", "Date Of Birth", "sensitive-name"),
    ("person_detail", "Date Of Birth", "hidden-column"),
    ("person_detail", "ssn", "sensitive-name"),
    ("person_detail", "ssn", "hidden-column"),
    ("person_detail", "email_address", "sensitive-name"),
    ("person_detail", "phoneNumber", "sensitive-name"),
    ("person_detail", "Street Address", "sensitive-name"),
    ("person_detail", "zip_code", "sensitive-name"),
    ("person_detail", "full_name", "sensitive-name"),
    ("person_detail", "internal_notes", "hidden-column"),
    ("claim_line", "patientId", "detail-grain"),
    ("claim_line", "diagnosis_code", "sensitive-name"),
    ("claim_line", "Icd10Code", "sensitive-name"),
    ("claim_line", "Icd10Code", "hidden-column"),
}


def keys(findings: list[Any]) -> set[tuple[str, str | None, str]]:
    return {(f.table, f.column, f.kind) for f in findings}


# --------------------------------------------------------------------------- fixtures


def test_fixtures() -> None:
    over = scanner.scan(read_dir(OVER_WIDE))
    assert over.ok is False
    assert keys(over.blocking) == PLANTED
    governed = scanner.scan(read_dir(GOVERNED))
    assert governed.ok is True
    assert governed.blocking == []


def test_governed_hidden_columns_are_reported_but_structural() -> None:
    result = scanner.scan(read_dir(GOVERNED))
    hidden = {(f.table, f.column) for f in result.findings if f.kind == "hidden-column"}
    assert ("program_summary", "period_key") in hidden  # relationship key
    assert ("program_summary", "age_band_sort") in hidden  # sort-by column
    assert ("Reporting Period", "period_key") in hidden  # isKey column
    assert all(f.detail.startswith("structural") for f in result.findings)


def test_governed_model_carries_object_level_security_role() -> None:
    text = "\n".join(read_dir(GOVERNED).values())
    assert "role 'Public Viewers'" in text
    assert "columnPermission review_status" in text
    assert "metadataPermission: none" in text
    assert "person_id" not in text


def test_governed_aggregate_has_no_person_level_table() -> None:
    model = scanner.parse_model(read_dir(GOVERNED))
    assert set(model.tables) == {"program_summary", "Reporting Period"}


def test_hidden_non_structural_column_fails_on_its_own() -> None:
    text = "table t\n    column amount\n        dataType: int64\n    column memo\n        isHidden\n"
    result = scanner.scan({"t.tmdl": text})
    assert not result.ok
    assert keys(result.blocking) == {("t", "memo", "hidden-column")}


def test_hidden_sort_by_column_alone_passes() -> None:
    text = (
        "table t\n"
        "    column band\n        sortByColumn: band_order\n"
        "    column band_order\n        isHidden: true\n"
    )
    result = scanner.scan({"t.tmdl": text})
    assert result.ok
    assert keys(result.findings) == {("t", "band_order", "hidden-column")}


# --------------------------------------------------------------------------- parsing


def test_quoted_names_and_escaped_quote() -> None:
    text = "table 'Patient''s Data'\n    column 'Social Security Number'\n        dataType: string\n"
    result = scanner.scan({"a.tmdl": text})
    assert keys(result.blocking) == {
        ("Patient's Data", "Social Security Number", "sensitive-name")
    }


def test_camel_and_pascal_case_and_acronyms() -> None:
    names = [
        "emailAddress",
        "PhoneNumber",
        "SSNValue",
        "FirstName",
        "memberId",
        "PatientID",
    ]
    text = "table t\n" + "".join(
        f"    column {n}\n        dataType: string\n" for n in names
    )
    flagged = {f.column for f in scanner.scan({"t.tmdl": text}).blocking}
    assert flagged == set(names)


def test_is_hidden_both_spellings_and_false_is_not_hidden() -> None:
    text = (
        "table t\n"
        "    column a\n        isHidden\n"
        "    column b\n        isHidden: true\n"
        "    column c\n        isHidden: false\n"
        "    column d\n        dataType: string\n"
    )
    model = scanner.parse_model({"t.tmdl": text})
    cols = model.tables["t"].columns
    assert (cols["a"].hidden, cols["b"].hidden, cols["c"].hidden, cols["d"].hidden) == (
        True,
        True,
        False,
        False,
    )


def test_tabs_and_spaces_and_description_lines() -> None:
    text = (
        "/// table description\n"
        "table t\n"
        "\t/// column description\n"
        "\tcolumn first_name\n"
        "\t\tdataType: string\n"
        "\t\tisHidden\n"
        "    column last_name\n"  # 4 spaces: same level as one tab after expandtabs(4)
        "        dataType: string\n"
    )
    result = scanner.scan({"t.tmdl": text})
    assert {f.column for f in result.blocking} == {"first_name", "last_name"}


def test_calculated_column_is_a_column_and_measure_is_not() -> None:
    text = (
        "table t\n"
        "    measure 'Email Count' = COUNTROWS(t)\n"
        "        formatString: 0\n"
        "    column full_name = [a] & [b]\n"
        "        dataType: string\n"
    )
    model = scanner.parse_model({"t.tmdl": text})
    assert model.tables["t"].columns["full_name"].calculated is True
    assert model.tables["t"].measures == ["Email Count"]
    result = scanner.score_model(model)
    assert keys(result.blocking) == {("t", "full_name", "sensitive-name")}


def test_multiline_measure_and_fenced_expression_do_not_leak_columns() -> None:
    text = (
        "table t\n"
        "    measure 'Total' =\n"
        "            SUM(t[amount])\n"
        "        formatString: 0\n"
        "    column amount\n"
        "        dataType: double\n"
        "role r\n"
        "    modelPermission: read\n"
        "    tablePermission t\n"
        "        filterExpression:\n"
        "            ```\n"
        "            column ssn = 1\n"
        "            ```\n"
    )
    result = scanner.scan({"t.tmdl": text})
    assert result.ok and result.findings == []


def test_old_style_relationship_with_from_table() -> None:
    text = (
        "table a\n    column k\n        isHidden\n"
        "table b\n    column k\n        isHidden\n"
        "relationship r\n    fromTable: a\n    fromColumn: k\n    toTable: b\n    toColumn: k\n"
    )
    result = scanner.scan({"m.tmdl": text})
    assert result.ok
    assert len(result.findings) == 2


def test_build_tmdl_style_output_parses() -> None:
    files = {
        "definition/database.tmdl": "database\n\tcompatibilityLevel: 1604\n",
        "definition/model.tmdl": (
            "model Model\n\tculture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\n"
            "ref table gold_summary\n"
        ),
        "definition/expressions.tmdl": (
            "expression DatabaseQuery =\n\t\tlet\n"
            '\t\t    database = Sql.Database("server", "db")\n'
            "\t\tin\n\t\t    database\n\tannotation PBI_IncludeFutureArtifacts = False\n"
        ),
        "definition/tables/gold_summary.tmdl": (
            "table gold_summary\n\n"
            "\tmeasure 'Total' = SUM(gold_summary[n])\n\t\tformatString: #,0\n\n"
            "\tcolumn state\n\t\tdataType: string\n\t\tdataCategory: StateOrProvince\n"
            "\t\tsummarizeBy: none\n\t\tsourceColumn: state\n\n"
            "\tpartition gold_summary = entity\n\t\tmode: directLake\n\t\tsource\n"
            "\t\t\tentityName: gold_summary\n\t\t\tschemaName: dbo\n"
            "\t\t\texpressionSource: DatabaseQuery\n"
        ),
        "definition/relationships.tmdl": (
            "relationship a_b_c\n\tfromColumn: gold_summary.state\n\ttoColumn: gold_summary.state\n\n"
        ),
        "definition.pbism": '{"version": "4.0", "settings": {}}',
    }
    result = scanner.scan(files)
    assert result.ok
    assert result.findings == []


def test_docs_report_model_parses() -> None:
    files = read_dir(REPO_ROOT / "docs" / "reports" / "semantic-model")
    model = scanner.parse_model(files)
    assert "dim_player" in model.tables
    assert "Player Name" in model.tables["dim_player"].columns


# --------------------------------------------------------------------------- false positives


BENIGN = [
    "classname",
    "shipping",
    "shipping_cost",
    "mapping",
    "spinning_reels",
    "session_count",
    "assignment",
    "message_count",
    "ClassName",
    "pinned_item",
    "dispatch_id",
    "transaction_id",
    "service_category",
    "age_band",
    "reporting_month",
    "region_group",
    "period_key",
    "service_count",
    "state_name",
    "Total Coin In",
    "icecream",
    "zipper_type",
    "emailing_cost_center",
]


@pytest.mark.parametrize("name", BENIGN)
def test_benign_names_do_not_trip_patterns(name: str) -> None:
    text = f"table t\n    column '{name}'\n        dataType: string\n"
    result = scanner.scan({"t.tmdl": text})
    assert result.findings == [], (name, result.findings)


def test_custom_patterns_replace_defaults() -> None:
    text = "table t\n    column ssn\n        dataType: string\n    column widget_code\n"
    result = scanner.scan({"t.tmdl": text}, {"custom": ["widget code"]})
    assert keys(result.blocking) == {("t", "widget_code", "sensitive-name")}


# --------------------------------------------------------------------------- never clean


@pytest.mark.parametrize(
    ("files", "why"),
    [
        ({}, "empty mapping"),
        ({"a.tmdl": ""}, "empty file"),
        ({"a.tmdl": "   \n\n// only a comment\n"}, "comment only"),
        ({"a.tmdl": "model Model\n    culture: en-US\n"}, "no tables"),
        ({"a.tmdl": '{ "not": "tmdl" }'}, "json in a tmdl file"),
        ({"a.tmdl": "just some prose\n"}, "prose"),
        ({"a.tmdl": "table 'Broken\n    column x\n"}, "unterminated quote"),
        ({"a.tmdl": "table t\n    column 'oops\n"}, "unterminated column quote"),
        ({"a.pbism": "{}"}, "only a non-tmdl file"),
    ],
)
def test_unusable_input_never_reads_as_clean(files: dict[str, str], why: str) -> None:
    with pytest.raises(scanner.TmdlParseError):
        scanner.scan(files)


def test_cli_exit_codes(tmp_path: Path) -> None:
    script = GROUP / "exposure_scanner.py"

    def run(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )

    assert run(str(OVER_WIDE)).returncode == 1
    assert run(str(GOVERNED)).returncode == 0
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run(str(empty)).returncode == 2
    (empty / "x.tmdl").write_text("garbage line\n", encoding="utf-8")
    assert run(str(empty)).returncode == 2
    assert run(str(tmp_path / "missing")).returncode == 2
    payload = json.loads(run(str(OVER_WIDE), "--json").stdout)
    assert payload["ok"] is False
    assert {
        (f["table"], f["column"], f["kind"])
        for f in payload["findings"]
        if f["blocking"]
    } == PLANTED


def test_module_loads_without_sys_modules_registration() -> None:
    module = _load("exposure_scanner", register=False)
    assert module.scan(read_dir(GOVERNED)).ok


def test_scanner_imports_no_demo_deploy_and_no_network() -> None:
    source = (GROUP / "exposure_scanner.py").read_text(encoding="utf-8")
    for forbidden in ("demo_deploy", "urllib", "socket", "requests", "http.client"):
        assert forbidden not in source, forbidden


# --------------------------------------------------------------------------- sweep


def _load_json(name: str) -> Any:
    return json.loads((SWEEP_FIXTURES / name).read_text(encoding="utf-8"))


def test_sweep_three_outcomes_offline() -> None:
    codes = _load_json("embed_codes.json")["embed_codes"]
    rows = sweep_mod.sweep(codes, _load_json("scan_result.json"))
    by_name = {r.name: r for r in rows}
    exposed = by_name["Program overview (over-wide model)"]
    assert exposed.status == sweep_mod.EXPOSED
    assert any("ssn" in b for b in exposed.blocking)
    assert by_name["Program summary (governed model)"].status == sweep_mod.CLEAN
    for name in (
        "Regional view (object-level security model)",
        "Monthly trend (never refreshed)",
        "Archived report (not in the scan)",
    ):
        assert by_name[name].status == sweep_mod.UNAVAILABLE
    assert sweep_mod.summarize(rows) == {
        "total": 5,
        "exposed": 1,
        "clean": 1,
        "schema unavailable": 3,
    }


def test_sweep_exit_codes_and_unavailable_is_never_clean() -> None:
    codes = _load_json("embed_codes.json")["embed_codes"]
    scan = _load_json("scan_result.json")
    all_rows = sweep_mod.sweep(codes, scan)
    assert sweep_mod.exit_code(all_rows) == 1
    unavailable = [r for r in all_rows if r.status == sweep_mod.UNAVAILABLE]
    assert sweep_mod.exit_code(unavailable) == 3
    clean = [r for r in all_rows if r.status == sweep_mod.CLEAN]
    assert sweep_mod.exit_code(clean) == 0
    text = sweep_mod.render(all_rows)
    assert "schema unavailable" in text
    assert "do not read them as clean" in text


def test_sweep_no_schema_means_unavailable_not_clean() -> None:
    scan = {
        "workspaces": [
            {
                "id": "00000000-0000-0000-0000-000000000001",
                "reports": [{"id": "r1", "datasetId": "d1"}],
                "datasets": [{"id": "d1", "tables": [{"name": "t", "columns": []}]}],
            }
        ]
    }
    rows = sweep_mod.sweep([{"artifactId": "r1", "displayName": "R"}], scan)
    assert [r.status for r in rows] == [sweep_mod.UNAVAILABLE]


def test_sweep_live_mode_needs_both_flags() -> None:
    assert sweep_mod.main(["--assess"]) == 2
    assert sweep_mod.main(["--admin"]) == 2


def test_sweep_cli_offline_default_exit_code() -> None:
    assert sweep_mod.main([]) == 1


def test_cloud_smoke_has_no_mutations() -> None:
    smoke = _load("cloud_smoke")
    assert smoke.MUTATIONS == []
    assert all(op["method"] == "GET" for op in smoke.OPERATIONS)


# --------------------------------------------------------------------------- AC25: own surface

SKIP_DIRS = {"site", "temp", ".claude", ".git", "node_modules", ".venv", "__pycache__"}

# (model root relative to the repo, table, column, kind) -> reason. Every entry must be used.
_CASINO = "docs/reports/semantic-model"
_TUT57 = "docs/tutorials/57-databricks-better-together/semantic-model"
_PLACEHOLDER = (
    "hidden constant placeholder column (expression 'Measures Table') of a "
    "measures-only table; it holds no source data"
)
_ETL = (
    "hidden ETL audit column (load timestamp or batch id) of a synthetic casino fact "
    "table; no personal data"
)
_ALERTS = (
    "hidden JSON alert-flag column of a synthetic casino fact table; no personal data"
)
_HELPER = (
    "hidden helper column holding the theoretical hold percentage used by measures; "
    "no personal data"
)
_CASINO_PII = (
    "player name column, hidden (not removed) in the casino sample model; the data "
    "comes from the synthetic generators. Accepted for this repo sample only: hiding "
    "does not protect it, so the model must not be published to the web as it is"
)
_CASINO_KEY = (
    "player identifier of the casino sample model (synthetic generator data). Accepted "
    "for this repo sample only: a model with a player-level key must not be published"
)
_TUT57_KEY = (
    "customer identifier of the tutorial sample model (rows come from "
    "generate_sample_data.py). Accepted for the tutorial sample only: a model with a "
    "customer-level key must not be published"
)
ALLOW: dict[tuple[str, str, str, str], str] = {
    **{
        (_CASINO, t, "_placeholder", "hidden-column"): _PLACEHOLDER
        for t in (
            "_Casino KPIs",
            "_Compliance Metrics",
            "_Player Analytics",
            "_Time Intelligence",
        )
    },
    (_CASINO, "dim_player", "player_id", "detail-grain"): _CASINO_KEY,
    (_CASINO, "fact_player_activity", "player_id", "detail-grain"): _CASINO_KEY,
    **{
        (_CASINO, t, c, k): _CASINO_PII
        for t, cols in (
            ("dim_player", ("First Name", "Last Name")),
            ("fact_player_activity", ("first_name", "last_name")),
        )
        for c in cols
        for k in ("sensitive-name", "hidden-column")
    },
    **{
        (_CASINO, t, c, "hidden-column"): why
        for why, t, c in (
            (_ALERTS, "fact_compliance", "compliance_alert_flags"),
            (_ETL, "fact_compliance", "_gold_timestamp"),
            (_ETL, "fact_compliance", "_batch_id"),
            (_ETL, "fact_player_activity", "_gold_timestamp"),
            (_ETL, "fact_player_activity", "_batch_id"),
            (_ALERTS, "fact_slot_performance", "alert_flags"),
            (_ETL, "fact_slot_performance", "_gold_timestamp"),
            (_ETL, "fact_slot_performance", "_batch_id"),
            (_HELPER, "fact_slot_performance", "_theoretical_hold_used"),
            (_ALERTS, "fact_table_performance", "performance_alerts"),
            (_ETL, "fact_table_performance", "_gold_timestamp"),
            (_ETL, "fact_table_performance", "_batch_id"),
        )
    },
    (_TUT57, "dim_customer", "customer_id", "detail-grain"): _TUT57_KEY,
    (_TUT57, "fact_sales", "customer_id", "detail-grain"): _TUT57_KEY,
    (_TUT57, "fact_returns", "customer_id", "detail-grain"): _TUT57_KEY,
    (_TUT57, "fact_sales", "order_line_id", "hidden-column"): (
        "hidden synthetic order-line surrogate key in a tutorial sample model"
    ),
}


def committed_tmdl_files() -> list[Path]:
    """Every .tmdl under the repo root outside SKIP_DIRS (relative to the root, so a
    checkout that itself lives under .claude/worktrees is still scanned) and outside the
    deliberately over-wide fixture."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(".tmdl"):
                path = Path(dirpath) / name
                if OVER_WIDE not in path.parents:
                    found.append(path)
    return sorted(found)


def model_groups(files: list[Path]) -> dict[str, dict[str, str]]:
    """Group files by model root: the nearest ancestor holding model.tmdl, else the file's dir."""
    roots = {p.parent for p in files if p.name == "model.tmdl"}
    groups: dict[str, dict[str, str]] = {}
    for path in files:
        root = next(
            (r for r in [path.parent, *path.parents] if r in roots), path.parent
        )
        key = root.relative_to(REPO_ROOT).as_posix()
        groups.setdefault(key, {})[path.relative_to(root).as_posix()] = path.read_text(
            encoding="utf-8-sig"
        )
    return groups


def test_repo_wide_scan_of_committed_models() -> None:
    groups = model_groups(committed_tmdl_files())
    assert "docs/reports/semantic-model" in groups
    assert GOVERNED.relative_to(REPO_ROOT).as_posix() in groups
    assert OVER_WIDE.relative_to(REPO_ROOT).as_posix() not in groups
    unexplained: list[str] = []
    used: set[tuple[str, str, str, str]] = set()
    for root, files in groups.items():
        result = scanner.scan(files)  # raises on an unparseable committed model
        for f in result.blocking:
            entry = (root, f.table, f.column or "", f.kind)
            if entry in ALLOW:
                used.add(entry)
            else:
                unexplained.append(
                    f"{root}: {f.table}.{f.column} [{f.kind}] {f.detail}"
                )
    assert not unexplained, (
        "unexplained findings (fix the model or add a reasoned allow-list entry):\n"
        + "\n".join(unexplained)
    )
    unused = sorted(set(ALLOW) - used)
    assert not unused, f"unused allow-list entries (remove them): {unused}"
    assert all(reason.strip() for reason in ALLOW.values())


# --------------------------------------------------------------------------- review fixes: scanner


def _table(name: str, *cols: str, extra: str = "") -> str:
    body = "".join(f"    column '{c}'\n        dataType: string\n" for c in cols)
    return f"table {name}\n{body}{extra}"


def test_source_column_is_matched_as_well_as_the_display_name() -> None:
    for source in ("SSN", "[SSN]", "Orders[SSN]", "'SSN'", '"SSN"'):
        text = f"table t\n    column Harmless\n        dataType: string\n        sourceColumn: {source}\n"
        result = scanner.scan({"t.tmdl": text})
        assert keys(result.blocking) == {("t", "Harmless", "sensitive-name")}, source
        detail = result.blocking[0].detail
        assert "Harmless" in detail and "SSN" in detail, detail


def test_source_column_person_key_is_detail_grain() -> None:
    text = "table t\n    column Harmless\n        sourceColumn: patient_id\n"
    assert keys(scanner.scan({"t.tmdl": text}).blocking) == {
        ("t", "Harmless", "detail-grain")
    }


def test_table_without_columns_or_measures_is_unscannable_and_blocks() -> None:
    text = 'table t\n    partition t = calculated\n        source = ROW("a", 1)\n'
    result = scanner.scan({"t.tmdl": text})
    assert not result.ok
    assert keys(result.blocking) == {("t", None, "unscannable-table")}


def test_measures_only_table_is_fine_and_a_partition_adds_a_note() -> None:
    plain = "table t\n    measure m = 1\n"
    assert scanner.scan({"t.tmdl": plain}).findings == []
    with_partition = plain + "    partition t = m\n        mode: import\n"
    result = scanner.scan({"t.tmdl": with_partition})
    assert result.ok
    assert keys(result.findings) == {("t", None, "unscannable-table")}


def test_block_comments_are_stripped_but_not_inside_names_or_strings() -> None:
    text = (
        "/* leading\n   comment */\n"
        "table t\n"
        "    /* column ssn\n    column phone */\n"
        "    column 'a/*b'\n        dataType: string\n"
        "    column 'c*/d'\n        dataType: string\n"
        '    measure m = "x /* not a comment */ y"\n'
        "    column amount /* trailing */\n        dataType: double\n"
    )
    model = scanner.parse_model({"t.tmdl": text})
    assert set(model.tables["t"].columns) == {"a/*b", "c*/d", "amount"}
    assert scanner.scan({"t.tmdl": text}).ok


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("BeneID", "detail-grain"),
        ("PatId", "detail-grain"),
        ("SubscriberId", "detail-grain"),
        ("MemberId", "detail-grain"),
        ("FName", "sensitive-name"),
        ("LName", "sensitive-name"),
        ("FirstNm", "sensitive-name"),
        ("HICN", "sensitive-name"),
        ("DLNumber", "sensitive-name"),
        ("Addr1", "sensitive-name"),
        ("E-mail", "sensitive-name"),
        ("Cell", "sensitive-name"),
        ("CellPhone", "sensitive-name"),
        ("Birth_Dt", "sensitive-name"),
        ("Birthday", "sensitive-name"),
        ("BirthDay", "sensitive-name"),
        ("DiagCode", "sensitive-name"),
        ("Dx", "sensitive-name"),
        ("PatientNotes", "sensitive-name"),
        ("ssn_count", "sensitive-name"),
        ("SsnTotal", "sensitive-name"),
        ("FirstNameCount", "sensitive-name"),
    ],
)
def test_names_that_must_block(name: str, kind: str) -> None:
    result = scanner.scan({"t.tmdl": _table("t", name)})
    assert ("t", name, kind) in keys(result.blocking), (name, result.findings)


@pytest.mark.parametrize(
    "name",
    [
        "DiagnosisCount",
        "EmailOpenRate",
        "PhoneCalls",
        "ZipCount",
        "IcdChapter",
        "TotalSalary",
        "AvgSalary",
    ],
)
def test_aggregate_names_pass_but_are_listed_as_notes(name: str) -> None:
    result = scanner.scan({"t.tmdl": _table("t", name)})
    assert result.ok, (name, result.blocking)
    assert [f.kind for f in result.findings] == ["suppressed-match"], name


def test_quasi_identifiers_are_non_blocking_notes() -> None:
    names = ["Age", "Gender", "Sex", "Race", "Ethnicity", "Latitude", "Longitude"]
    names += ["BirthYear", "Notes"]
    for name in names:
        result = scanner.scan({"t.tmdl": _table("t", name, "visit_count")})
        assert result.ok, name
        assert keys(result.findings) == {("t", name, "quasi-identifier")}, name
    assert scanner.scan({"t.tmdl": _table("t", "Name", "visit_count")}).ok


def test_age_band_and_state_name_are_not_quasi_identifiers() -> None:
    assert (
        scanner.scan({"t.tmdl": _table("t", "age_band", "State Name")}).findings == []
    )


def test_three_quasi_identifiers_without_an_aggregate_column_block() -> None:
    result = scanner.scan({"t.tmdl": _table("t", "Age", "Gender", "Race")})
    assert ("t", None, "possible-person-table") in keys(result.blocking)


def test_three_quasi_identifiers_with_a_bare_name_block_even_with_a_count() -> None:
    text = _table("t", "Name", "Age", "Sex", "visit_count")
    result = scanner.scan({"t.tmdl": text})
    assert ("t", None, "possible-person-table") in keys(result.blocking)


def test_quasi_identifiers_beside_a_numeric_aggregate_do_not_block() -> None:
    text = _table("t", "Age", "Gender", "Race") + (
        "    column visits\n        dataType: int64\n        summarizeBy: sum\n"
    )
    assert scanner.scan({"t.tmdl": text}).ok
    two = _table("t", "Age", "Gender")
    assert scanner.scan({"t.tmdl": two}).ok


# --------------------------------------------------------------------------- review fixes: sweep

ZERO = "00000000-0000-0000-0000-0000000000"


def _scan_with(dataset_extra: dict[str, Any]) -> dict[str, Any]:
    return {
        "workspaces": [
            {
                "id": ZERO + "b1",
                "reports": [{"id": ZERO + "a1", "datasetId": ZERO + "d1"}],
                "datasets": [{"id": ZERO + "d1", **dataset_extra}],
            }
        ]
    }


CODE = [{"artifactId": ZERO + "a1", "artifactType": "Report", "displayName": "R"}]
GOOD_TABLE = {"name": "good", "columns": [{"name": "region_group"}]}


@pytest.mark.parametrize(
    "bad",
    [
        {"name": "partial_one"},
        {"name": "partial_two", "columns": []},
        {"name": "partial_three", "columns": None},
        {"name": "partial_four", "columns": [], "measures": [{"name": "m"}]},
    ],
)
def test_sweep_partial_schema_is_never_clean(bad: dict[str, Any]) -> None:
    rows = sweep_mod.sweep(CODE, _scan_with({"tables": [GOOD_TABLE, bad]}))
    assert rows[0].status == sweep_mod.UNAVAILABLE
    assert any(bad["name"] in n for n in rows[0].notes), rows[0].notes
    assert sweep_mod.exit_code(rows) == 3


def test_sweep_partial_schema_with_visible_exposure_is_exposed() -> None:
    leaky = {"name": "leaky", "columns": [{"name": "ssn"}]}
    rows = sweep_mod.sweep(CODE, _scan_with({"tables": [leaky, {"name": "gap"}]}))
    assert rows[0].status == sweep_mod.EXPOSED
    assert any("gap" in n for n in rows[0].notes)


def test_sweep_complete_schema_is_still_clean() -> None:
    rows = sweep_mod.sweep(CODE, _scan_with({"tables": [GOOD_TABLE]}))
    assert rows[0].status == sweep_mod.CLEAN


@pytest.mark.parametrize(
    "flag",
    [
        {"schemaRetrievalError": "boom: secret detail"},
        {"schemaMayNotBeUpToDate": True},
    ],
)
def test_sweep_schema_flags_stop_clean_without_echoing_raw_text(
    flag: dict[str, Any],
) -> None:
    rows = sweep_mod.sweep(CODE, _scan_with({"tables": [GOOD_TABLE], **flag}))
    assert rows[0].status == sweep_mod.UNAVAILABLE
    assert "secret detail" not in " ".join(rows[0].notes)
    assert rows[0].notes


def test_sweep_non_report_artifact_stays_unavailable_with_a_reason() -> None:
    code = [{"artifactId": ZERO + "a1", "artifactType": "Dashboard"}]
    rows = sweep_mod.sweep(code, _scan_with({"tables": [GOOD_TABLE]}))
    assert rows[0].status == sweep_mod.UNAVAILABLE
    assert "not a report" in rows[0].notes[0]


def test_sweep_missing_report_mentions_truncation_when_truncated() -> None:
    code = [{"artifactId": ZERO + "ff", "artifactType": "Report"}]
    rows = sweep_mod.sweep(code, _scan_with({"tables": [GOOD_TABLE]}), truncated=True)
    assert rows[0].status == sweep_mod.UNAVAILABLE
    assert "truncated" in rows[0].notes[0]
    assert sweep_mod.exit_code(rows) != 0


class FakeApi:
    """Records calls; serves canned pages for the embed-code listing."""

    def __init__(self, pages: list[tuple[int, dict[str, Any]]]) -> None:
        self.pages = pages
        self.urls: list[str] = []

    def __call__(
        self, method: str, url: str, token: str, body: Any = None
    ) -> tuple[int, dict[str, Any]]:
        self.urls.append(url)
        return self.pages[min(len(self.urls), len(self.pages)) - 1]


BASE = "https://api.powerbi.com/v1.0/myorg/admin"


def test_embed_code_paging_follows_the_token_without_double_encoding() -> None:
    token = "abc%2Bdef%3D%3D"  # already percent-encoded, as Learn returns it
    api = FakeApi(
        [
            (
                200,
                {
                    "artifactAccessEntities": [{"artifactId": "1"}],
                    "continuationToken": token,
                    "continuationUri": "https://evil.example/next",
                },
            ),
            (200, {"artifactAccessEntities": [{"artifactId": "2"}]}),
        ]
    )
    codes = sweep_mod.fetch_embed_codes(api, BASE, "t")
    assert [c["artifactId"] for c in codes] == ["1", "2"]
    assert (
        api.urls[1]
        == f"{BASE}/widelySharedArtifacts/publishedToWeb?continuationToken={token}"
    )
    assert "evil.example" not in api.urls[1]


def test_embed_code_token_survives_the_url_guard_unchanged() -> None:
    smoke = _load("cloud_smoke")
    url = (
        f"{BASE}/widelySharedArtifacts/publishedToWeb?continuationToken=LDEs%2BMA%3D%3D"
    )
    assert smoke.safe_url(url) == url


def test_embed_code_paging_is_bounded() -> None:
    api = FakeApi([(200, {"continuationToken": "t0"})])
    # the same token forever must stop, not loop
    with pytest.raises(sweep_mod.SweepError):
        sweep_mod.fetch_embed_codes(api, BASE, "t")
    endless = [(200, {"continuationToken": f"t{i}"}) for i in range(10)]
    api = FakeApi(endless)
    with pytest.raises(sweep_mod.SweepError, match="more pages"):
        sweep_mod.fetch_embed_codes(api, BASE, "t", max_pages=3)
    assert len(api.urls) == 3


def test_embed_code_failed_page_is_an_error_not_a_short_list() -> None:
    api = FakeApi([(200, {"continuationToken": "t1"}), (500, {"error": "HTTP 500"})])
    with pytest.raises(sweep_mod.SweepError, match="page 2"):
        sweep_mod.fetch_embed_codes(api, BASE, "t")


def test_main_exits_non_zero_when_paging_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(_max: int) -> Any:
        raise sweep_mod.SweepError("incomplete")

    monkeypatch.setattr(sweep_mod, "live_inputs", boom)
    assert sweep_mod.main(["--assess", "--admin"]) == 2


def test_live_inputs_includes_personal_workspaces_and_reports_truncation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, str, Any]] = []

    class FakeSmoke:
        POWERBI_HOST = "api.powerbi.com"

        @staticmethod
        def get_token(_host: str) -> str:
            return "t"

        @staticmethod
        def call(
            method: str, url: str, _token: str, body: Any = None
        ) -> tuple[int, dict[str, Any]]:
            calls.append((method, url, body))
            if "publishedToWeb" in url:
                return 200, {"artifactAccessEntities": []}
            if "workspaces/modified" in url:
                return 200, {"value": [{"id": ZERO + "b1"}, {"id": ZERO + "b2"}]}
            if method == "POST":
                return 202, {"id": ZERO + "c1"}
            if "scanStatus" in url:
                return 200, {"status": "Succeeded"}
            return 200, {"workspaces": []}

    monkeypatch.setattr(sweep_mod, "_load_sibling", lambda _name: FakeSmoke)
    _codes, scan_result = sweep_mod.live_inputs(1)
    listing = next(u for _m, u, _b in calls if "workspaces/modified" in u)
    assert "excludePersonalWorkspaces=False" in listing
    assert scan_result["truncated"] is True
    posted = next(b for m, _u, b in calls if m == "POST")
    assert posted == {"workspaces": [ZERO + "b1"]}
    _codes, whole = sweep_mod.live_inputs(5)
    assert whole["truncated"] is False
