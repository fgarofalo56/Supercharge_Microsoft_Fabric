"""Databricks + Fabric zero-copy segment: manifest, SQL and deploy script (offline)."""

from pathlib import Path

from scripts.demo_deploy import manifest, report
from scripts.va_platform import deploy_dbx_appeals as dbx

DISCLAIMER = (
    "Not an official U.S. Department of Veterans Affairs system and not endorsed by VA."
)
SQL = Path(dbx.__file__).resolve().parent / "databricks" / "va_appeals.sql"


def test_manifest_parses_and_covers_every_shortcut_table() -> None:
    uc = manifest.load(dbx.MANIFEST)
    assert uc.workspace_name == "VA - Benefits"
    assert set(uc.gold_tables) <= set(dbx.SHORTCUTS)
    assert DISCLAIMER in uc.agent_instructions
    assert len(uc.report.pages) == 3


def test_report_builds_with_disclaimer_footer() -> None:
    uc = manifest.load(dbx.MANIFEST)
    files = report.build_report_files(uc, "11111111-2222-3333-4444-555555555555")
    assert any(DISCLAIMER in text for text in files.values())


def test_shortcut_points_at_mirrored_schema() -> None:
    body = dbx.shortcut_body("dbx_appeals", "appeals", "ws", "mirror")
    assert body["path"] == "Tables"
    assert body["target"]["oneLake"] == {
        "workspaceId": "ws",
        "itemId": "mirror",
        "path": "Tables/appeals/appeals",
    }


def test_sql_builds_every_mirrored_table_and_keeps_no_identity() -> None:
    sql = SQL.read_text(encoding="utf-8")
    for source in dbx.SHORTCUTS.values():
        assert (
            f"va_showcase.appeals.{source} " in sql
            or f"va_showcase.appeals.{source}\n" in sql
        )
    assert "<fabric-connection-principal>" in sql
    assert "@" not in sql.replace("<fabric-connection-principal>", "")


def test_dry_run_sends_nothing(capsys) -> None:
    assert dbx.main([]) == 0
    out = capsys.readouterr().out
    assert "nothing was sent" in out
    assert out.count("[dry-run] shortcut") == len(dbx.SHORTCUTS)
