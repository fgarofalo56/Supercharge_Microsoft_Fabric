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
_PLACEHOLDER = "hidden placeholder column of a measures-only table (no source data)"
_AUDIT = (
    "hidden ETL audit/flag column of a synthetic casino fact table (no personal data)"
)
_CASINO_PII = (
    "synthetic casino player table; name columns are hidden by design and hold "
    "synthetic values; the model is a repo sample and is never published to web"
)
_CASINO_KEY = "synthetic casino player key (hashed id) in a repo sample model, never published to web"
_TUT57_KEY = (
    "synthetic retail customer key in a tutorial sample model, never published to web"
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
        (_CASINO, t, c, "hidden-column"): _AUDIT
        for t, c in (
            ("fact_compliance", "compliance_alert_flags"),
            ("fact_compliance", "_gold_timestamp"),
            ("fact_compliance", "_batch_id"),
            ("fact_player_activity", "_gold_timestamp"),
            ("fact_player_activity", "_batch_id"),
            ("fact_slot_performance", "alert_flags"),
            ("fact_slot_performance", "_gold_timestamp"),
            ("fact_slot_performance", "_batch_id"),
            ("fact_slot_performance", "_theoretical_hold_used"),
            ("fact_table_performance", "performance_alerts"),
            ("fact_table_performance", "_gold_timestamp"),
            ("fact_table_performance", "_batch_id"),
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
