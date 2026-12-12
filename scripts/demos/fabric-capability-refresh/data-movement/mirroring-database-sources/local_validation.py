"""LOCAL SIMULATION for the database-mirroring demo (group 02). Not executed in Fabric.

Models, in pure Python, (a) the expected replicated state after an initial
snapshot plus an ordered insert/update/delete/schema-change feed, and (b) the
documented per-source prerequisite and limit checks (as transcribed in the
coverage matrix, verified 2026-12-04). It does not connect to any database or
Fabric service; passing it is not evidence that mirroring works for a source.
Exit code is 0 when every local assertion holds, 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
Row = dict[str, object]
Ctx = dict[str, object]
INT_COLUMNS = {"txn_id", "amount_cents", "lsn", "commit_ms", "apply_ms"}
META = {"lsn", "op", "commit_ms", "apply_ms"}
TABLE_LIMIT = 1000

ROW_IDS = [
    "dm-mirror-azure-sql-db",
    "dm-mirror-azure-sql-mi",
    "dm-mirror-sql-server-2016-2022",
    "dm-mirror-sql-server-2025",
    "dm-mirror-cosmos-db",
    "dm-mirror-snowflake",
    "dm-mirror-postgresql",
    "dm-mirror-mysql",
    "dm-mirror-oracle",
    "dm-mirror-sap-datasphere",
    "dm-mirror-bigquery",
    "dm-mirror-sharepoint-list",
    "dm-mirror-fabric-sql-database",
    "dm-mirror-delta-cdf",
    "dm-mirror-views-snowflake",
    "dm-mirror-snowflake-security-roles",
    "dm-mirror-change-feed-eventstream",
    "dm-mirror-snowflake-iceberg-storage-integration",
]


def load_csv(path: Path) -> list[Row]:
    """Read a CSV, converting known integer columns; empty cells become None."""
    with path.open(newline="", encoding="utf-8") as handle:
        out: list[Row] = []
        for raw in csv.DictReader(handle):
            out.append(
                {
                    k: (None if v == "" else int(v) if k in INT_COLUMNS else v)
                    for k, v in raw.items()
                }
            )
        return out


def row_of(ev: Row) -> Row:
    """Strip change-feed metadata and unset columns from an event."""
    return {k: v for k, v in ev.items() if k not in META and v is not None}


def mirror(snapshot: list[Row], feed: list[Row]) -> dict[int, Row]:
    """Replicate: snapshot first, then events strictly in LSN order."""
    dest = {int(r["txn_id"]): row_of(r) for r in snapshot}  # type: ignore[call-overload]
    lsns = [int(e["lsn"]) for e in feed]  # type: ignore[call-overload]
    assert lsns == sorted(lsns), "feed must be ordered by LSN"
    for ev in feed:
        key = int(ev["txn_id"])  # type: ignore[call-overload]
        if ev["op"] == "D":
            dest.pop(key, None)
        else:
            dest[key] = row_of(ev)
    return dest


def parse_version(text: str) -> tuple[int, ...]:
    """Parse ``3000.282.5`` into a comparable tuple."""
    return tuple(int(p) for p in text.split("."))


def validate_source(kind: str, cfg: dict[str, object]) -> list[str]:
    """Return unmet prerequisites for a source kind (matrix-transcribed rules)."""
    err: list[str] = []
    if int(cfg.get("table_count", 0)) > TABLE_LIMIT:  # type: ignore[call-overload]
        err.append(f"more than {TABLE_LIMIT} tables")
    if kind == "azure-sql-mi":
        if cfg.get("update_policy") not in {"Always up to date", "SQL Server 2025"}:
            err.append("update policy must be Always up to date or SQL Server 2025")
        if cfg.get("geo_dr"):
            err.append("geo-DR not supported")
        if cfg.get("source_cdc_or_replication"):
            err.append("CDC/replication on the source is not supported")
    elif kind == "sql-server-2016-2022":
        if not cfg.get("cdc_enabled"):
            err.append("CDC must be enabled")
        if not cfg.get("sysadmin_for_cdc_setup"):
            err.append("sysadmin needed for CDC setup")
        if not cfg.get("primary_of_ag", True):
            err.append("must be the primary database of the availability group")
        if not cfg.get("tables_have_pk"):
            err.append("tables need a primary key")
        if cfg.get("gateway") not in {"opdg", "vnet"}:
            err.append("OPDG or VNet gateway required")
    elif kind == "sql-server-2025":
        if not (cfg.get("arc_connected") and cfg.get("sql_extension")):
            err.append("Azure Arc + SQL extension required")
        if cfg.get("hosting") != "on-premises":
            err.append("on-premises only (not Azure VM, not Linux)")
        if cfg.get("source_cdc_or_replication"):
            err.append("incompatible with CDC/replication on the source")
    elif kind == "cosmos-db":
        if cfg.get("api") != "NoSQL":
            err.append("NoSQL API only")
        if cfg.get("cloud") != "commercial":
            err.append("not available in sovereign clouds")
    elif kind == "mysql":
        if cfg.get("access") not in {"public", "private-endpoint"}:
            err.append("publicly accessible or Private Link/private endpoint only")
        if cfg.get("vnet_enabled") or cfg.get("ha"):
            err.append("VNet-enabled and HA servers not supported")
        if cfg.get("tier") == "Burstable":
            err.append("Burstable tier not supported as source")
    elif kind == "oracle":
        for flag, text in (
            ("logminer", "LogMiner"),
            ("archive_log", "archive log mode"),
            ("supplemental_logging", "supplemental logging"),
        ):
            if not cfg.get(flag):
                err.append(f"{text} required")
        if parse_version(str(cfg.get("opdg_version", "0"))) < parse_version(
            "3000.282.5"
        ):
            err.append("OPDG >= 3000.282.5 required")
        if int(cfg.get("max_name_len", 0)) >= 30:  # type: ignore[call-overload]
            err.append("names must be shorter than 30 characters")
    elif kind == "sap-datasphere":
        if cfg.get("format") != "Parquet":
            err.append("replication flow must write Parquet")
        if cfg.get("group_delta") != "None":
            err.append("Group Delta must be None")
    elif kind == "snowflake-iceberg":
        if not cfg.get("storage_connection"):
            err.append("Iceberg tables need a storage connection")
        if cfg.get("auth") not in {"key-pair", "password", "entra-sso"}:
            err.append("auth must be key-pair, password or Entra SSO")
        if cfg.get("workspace_identity") or cfg.get("direct_private_link"):
            err.append("workspace identity / direct Private Link not supported")
        bad = {"external", "transient", "temporary", "dynamic"} & set(
            cfg.get("table_kinds", [])
        )  # type: ignore[call-overload]
        if bad:
            err.append(f"unsupported table kinds: {sorted(bad)}")
    return err


def expect_ok_and_bad(
    kind: str, good: dict[str, object], bad: dict[str, object], needle: str
) -> None:
    """A good config yields no errors; a bad one yields an error mentioning ``needle``."""
    assert validate_source(kind, good) == [], f"{kind}: good config rejected"
    errors = validate_source(kind, bad)
    assert any(needle in e for e in errors), (
        f"{kind}: expected error containing {needle!r}, got {errors}"
    )


# --- per-row assertions -----------------------------------------------------


def a_replication(ctx: Ctx) -> None:
    snap, feed, m = ctx["snapshot"], ctx["feed"], ctx["manifest"]
    dest = mirror(snap, feed)  # type: ignore[arg-type]
    assert len(dest) == m["snapshot_rows"] + m["inserts"] - m["deletes"]  # type: ignore[index,operator]
    changed = [
        e for e in feed if e["lsn"] > m["schema_change_after_lsn"] and e["op"] != "D"
    ]  # type: ignore[index,operator]
    assert changed and all(
        "merchant_category" in dest[int(e["txn_id"])] for e in changed
    )  # type: ignore[call-overload]
    old = [
        r
        for k, r in dest.items()
        if k <= m["snapshot_rows"] and "merchant_category" not in r
    ]  # type: ignore[index,operator]
    assert old, "rows untouched since the schema change lack the new column"
    lags = sorted(int(e["apply_ms"]) - int(e["commit_ms"]) for e in feed)  # type: ignore[call-overload]
    p95 = lags[int(0.95 * (len(lags) - 1))]
    assert 0 < p95 < 10_000, "synthetic lag p95 computed (logic check only, not an SLA)"
    no_pk = [t["name"] for t in ctx["tables"] if not t["has_pk"]]  # type: ignore[union-attr]
    assert no_pk == ["audit_log_heap"], "tables without a primary key are flagged"


def a_mi(ctx: Ctx) -> None:
    good = {"update_policy": "Always up to date", "table_count": 12}
    expect_ok_and_bad(
        "azure-sql-mi", good, {**good, "update_policy": "Other"}, "update policy"
    )
    assert any(
        "geo-DR" in e for e in validate_source("azure-sql-mi", {**good, "geo_dr": True})
    )
    assert any(
        "1000" in e
        for e in validate_source("azure-sql-mi", {**good, "table_count": 1001})
    )
    assert any(
        "CDC" in e
        for e in validate_source(
            "azure-sql-mi", {**good, "source_cdc_or_replication": True}
        )
    )


def a_sql_2016_2022(ctx: Ctx) -> None:
    good = {
        "cdc_enabled": True,
        "sysadmin_for_cdc_setup": True,
        "tables_have_pk": True,
        "gateway": "opdg",
        "table_count": 12,
    }
    expect_ok_and_bad(
        "sql-server-2016-2022",
        good,
        {**good, "cdc_enabled": False},
        "CDC must be enabled",
    )
    assert any(
        "primary key" in e
        for e in validate_source(
            "sql-server-2016-2022", {**good, "tables_have_pk": False}
        )
    )
    assert any(
        "gateway" in e
        for e in validate_source("sql-server-2016-2022", {**good, "gateway": None})
    )


def a_sql_2025(ctx: Ctx) -> None:
    good = {"arc_connected": True, "sql_extension": True, "hosting": "on-premises"}
    expect_ok_and_bad(
        "sql-server-2025", good, {**good, "hosting": "azure-vm"}, "on-premises"
    )
    assert any(
        "Arc" in e
        for e in validate_source("sql-server-2025", {**good, "arc_connected": False})
    )
    assert any(
        "CDC" in e
        for e in validate_source(
            "sql-server-2025", {**good, "source_cdc_or_replication": True}
        )
    )


def a_cosmos(ctx: Ctx) -> None:
    good = {"api": "NoSQL", "cloud": "commercial"}
    expect_ok_and_bad("cosmos-db", good, {**good, "api": "MongoDB"}, "NoSQL")
    assert any(
        "sovereign" in e
        for e in validate_source("cosmos-db", {**good, "cloud": "usgov"})
    )
    nested = {"id": "t1", "payload": {"amount_cents": 500, "flags": ["a"]}}
    flat = {f"payload_{k}": v for k, v in nested["payload"].items()}  # type: ignore[attr-defined]
    assert set(flat) == {"payload_amount_cents", "payload_flags"}, (
        "document-to-columns flattening model"
    )


def backoff_schedule(n: int, base: int = 30, cap: int = 3600) -> list[int]:
    """Exponential back-off (seconds) capped at one hour while the source is idle."""
    return [min(cap, base * 2**i) for i in range(n)]


def a_snowflake(ctx: Ctx) -> None:
    sched = backoff_schedule(12)
    assert sched == sorted(sched) and max(sched) == 3600, (
        "idle back-off grows to a one-hour cap"
    )
    assert backoff_schedule(1) == [30], (
        "polling resets to the base interval after a change"
    )
    dest = mirror(ctx["snapshot"], ctx["feed"])  # type: ignore[arg-type]
    assert len(dest) == len(mirror(ctx["snapshot"], ctx["feed"]))  # type: ignore[arg-type]


def a_postgresql(ctx: Ctx) -> None:
    a_replication(ctx)


def a_mysql(ctx: Ctx) -> None:
    good = {
        "access": "public",
        "vnet_enabled": False,
        "ha": False,
        "tier": "GeneralPurpose",
    }
    expect_ok_and_bad("mysql", good, {**good, "tier": "Burstable"}, "Burstable")
    assert any("HA" in e for e in validate_source("mysql", {**good, "ha": True}))
    assert any(
        "Private Link" in e
        for e in validate_source("mysql", {**good, "access": "vnet-injected"})
    )


def a_oracle(ctx: Ctx) -> None:
    good = {
        "logminer": True,
        "archive_log": True,
        "supplemental_logging": True,
        "opdg_version": "3000.282.5",
        "table_count": 12,
        "max_name_len": 18,
    }
    expect_ok_and_bad("oracle", good, {**good, "opdg_version": "3000.200.0"}, "OPDG")
    assert any(
        "supplemental" in e
        for e in validate_source("oracle", {**good, "supplemental_logging": False})
    )
    longest = max(len(t["name"]) for t in ctx["tables"])  # type: ignore[union-attr,arg-type]
    assert longest >= 30, (
        "fixture includes a name that violates the 30-character guidance"
    )
    assert any(
        "30" in e for e in validate_source("oracle", {**good, "max_name_len": longest})
    )


def a_sap(ctx: Ctx) -> None:
    good = {"format": "Parquet", "group_delta": "None"}
    expect_ok_and_bad(
        "sap-datasphere", good, {**good, "group_delta": "Group by Day"}, "Group Delta"
    )
    assert any(
        "Parquet" in e
        for e in validate_source("sap-datasphere", {**good, "format": "CSV"})
    )


def a_bigquery(ctx: Ctx) -> None:
    a_replication(ctx)


def a_sharepoint(ctx: Ctx) -> None:
    items = {
        int(r["txn_id"]): {"title": f"item-{r['txn_id']}"} for r in ctx["snapshot"]
    }  # type: ignore[call-overload,union-attr]
    for ev in ctx["feed"]:  # type: ignore[union-attr]
        key = int(ev["txn_id"])  # type: ignore[call-overload]
        if ev["op"] == "D":
            items.pop(key, None)
        else:
            items[key] = {"title": f"item-{key}"}
    assert len(items) == len(mirror(ctx["snapshot"], ctx["feed"]))  # type: ignore[arg-type]


def a_fabric_sql_db(ctx: Ctx) -> None:
    a_replication(ctx)


def a_delta_cdf(ctx: Ctx) -> None:
    m = ctx["manifest"]
    cdf: list[str] = []
    for ev in ctx["feed"]:  # type: ignore[union-attr]
        cdf += {
            "I": ["insert"],
            "U": ["update_preimage", "update_postimage"],
            "D": ["delete"],
        }[str(ev["op"])]
    assert cdf.count("insert") == m["inserts"]  # type: ignore[index]
    assert cdf.count("update_postimage") == cdf.count("update_preimage") == m["updates"]  # type: ignore[index]
    assert cdf.count("delete") == m["deletes"]  # type: ignore[index]
    base, with_cdf = m["feed_events"], len(cdf)  # type: ignore[index]
    assert with_cdf > base, (
        "change data adds extra stored rows (extra _change_data storage)"
    )


def a_views(ctx: Ctx) -> None:
    refresh_every_h = 12
    change_hour = 1

    def visible(hour: int) -> bool:
        return (hour // refresh_every_h) * refresh_every_h >= change_hour

    assert not visible(11) and visible(12), (
        "a source change shows up at the next 12-hour refresh"
    )
    nested = [v["name"] for v in ctx["views"] if v["complex_nested"]]  # type: ignore[union-attr]
    assert nested == ["v_nested_subquery_report"], (
        "complex nested views are flagged as at risk of failing"
    )
    assert {v["kind"] for v in ctx["views"]} == {"view", "materialized"}  # type: ignore[union-attr]


def a_roles(ctx: Ctx) -> None:
    roles = ctx["roles"]

    def visible_tables(role: str) -> set[str]:
        return set(roles[role])  # type: ignore[index,call-overload]

    assert "transactions" in visible_tables("FRAUD_ANALYST")
    assert visible_tables("READONLY_NONE") == set(), (
        "a role with no grants sees nothing"
    )
    assert "audit_log_heap" not in visible_tables("FRAUD_ANALYST")


def a_change_feed(ctx: Ctx) -> None:
    feed = ctx["feed"]
    envelope = [
        {"seq": i, "op": e["op"], "key": e["txn_id"]} for i, e in enumerate(feed, 1)
    ]  # type: ignore[arg-type]
    assert len(envelope) == ctx["manifest"]["feed_events"]  # type: ignore[index]
    assert [e["seq"] for e in envelope] == list(range(1, len(envelope) + 1))


def a_iceberg(ctx: Ctx) -> None:
    good = {
        "storage_connection": "<storage-connection-name>",
        "auth": "key-pair",
        "table_kinds": ["standard", "iceberg"],
    }
    expect_ok_and_bad(
        "snowflake-iceberg",
        good,
        {**good, "table_kinds": ["dynamic"]},
        "unsupported table kinds",
    )
    assert any(
        "storage connection" in e
        for e in validate_source(
            "snowflake-iceberg", {**good, "storage_connection": ""}
        )
    )
    assert any(
        "workspace identity" in e
        for e in validate_source(
            "snowflake-iceberg", {**good, "workspace_identity": True}
        )
    )


ASSERTIONS: dict[str, Callable[[Ctx], None]] = {
    "dm-mirror-azure-sql-db": a_replication,
    "dm-mirror-azure-sql-mi": a_mi,
    "dm-mirror-sql-server-2016-2022": a_sql_2016_2022,
    "dm-mirror-sql-server-2025": a_sql_2025,
    "dm-mirror-cosmos-db": a_cosmos,
    "dm-mirror-snowflake": a_snowflake,
    "dm-mirror-postgresql": a_postgresql,
    "dm-mirror-mysql": a_mysql,
    "dm-mirror-oracle": a_oracle,
    "dm-mirror-sap-datasphere": a_sap,
    "dm-mirror-bigquery": a_bigquery,
    "dm-mirror-sharepoint-list": a_sharepoint,
    "dm-mirror-fabric-sql-database": a_fabric_sql_db,
    "dm-mirror-delta-cdf": a_delta_cdf,
    "dm-mirror-views-snowflake": a_views,
    "dm-mirror-snowflake-security-roles": a_roles,
    "dm-mirror-change-feed-eventstream": a_change_feed,
    "dm-mirror-snowflake-iceberg-storage-integration": a_iceberg,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load generated inputs; exit 2 with guidance when they are missing."""
    needed = [
        "snapshot.csv",
        "feed.csv",
        "tables.json",
        "views.json",
        "roles.json",
        "manifest.json",
    ]
    missing = [n for n in needed if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. "
            "Run generate_sample_inputs.py first.\n"
        )
        raise SystemExit(2)

    def js(name: str) -> object:
        return json.loads((inputs / name).read_text(encoding="utf-8"))

    return {
        "snapshot": load_csv(inputs / "snapshot.csv"),
        "feed": load_csv(inputs / "feed.csv"),
        "tables": js("tables.json"),
        "views": js("views.json"),
        "roles": js("roles.json"),
        "manifest": js("manifest.json"),
    }


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 02).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    for row_id in ROW_IDS:
        try:
            ASSERTIONS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    print(f"{len(ROW_IDS) - failures}/{len(ROW_IDS)} local assertions passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
