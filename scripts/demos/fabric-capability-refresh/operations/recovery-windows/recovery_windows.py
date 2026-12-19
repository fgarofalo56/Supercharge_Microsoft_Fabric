"""Rule module for operations group 10 (Recovery windows). Not executed in Fabric.

Four calculators read one timeline fixture (``fixtures/incident_timeline.json``):

* SQL database point-in-time restore,
* mirrored database automatic reseed,
* deleted workspace retention (collaborative workspaces and My workspace),
* deleted item recovery (workspace recycle bin and the Recover Item REST API).

Each calculator returns a ``Result`` and the module prints one table: asset,
recoverable, until when, by whom, how, what is lost. "Now" and the incident time
come from the fixture. The module never reads the clock, so the output is
byte-identical on every run.

Every rule carries an id in the ``Basis`` column. ``L`` ids are cited to a
Microsoft Learn article read on ``DATE_READ``. ``A`` ids are demo assumptions:
they are the demo's choice, not documented Fabric behaviour.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/recovery-windows/recovery_windows.py
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_TIMELINE = HERE / "fixtures" / "incident_timeline.json"
DATE_READ = "2026-12-19"
BOUNDARY = "not documented"

# Documented limits (rules L1, L10, L13). The fixture repeats them and
# local_validation.py asserts that the two agree.
SQL_RETENTION_MIN, SQL_RETENTION_DEFAULT, SQL_RETENTION_MAX = 1, 7, 35
WS_RETENTION_MIN, WS_RETENTION_DEFAULT, WS_RETENTION_MAX = 7, 7, 90
MY_WORKSPACE_RETENTION = 30
ITEM_RETENTION_MIN, ITEM_RETENTION_DEFAULT, ITEM_RETENTION_MAX = 3, 3, 90
SQL_RESTORE_ROLES = ("Admin", "Contributor", "Member")
ITEM_RECOVER_ROLES = ("Contributor", "Member", "Admin")

BASE = "https://learn.microsoft.com/fabric/"
SOURCES: dict[str, str] = {
    "backup": BASE + "database/sql/backup",
    "restore": BASE + "database/sql/restore",
    "reseed": BASE + "mirroring/azure-sql-database-automatic-reseed",
    "reseed-sql-server": BASE + "mirroring/sql-server-configure-automatic-reseed",
    "workspace-retention": BASE + "admin/workspace-retention",
    "retention-recovery": BASE + "admin/retention-recovery",
    "item-recovery": BASE + "admin/item-recovery",
}

RULES: dict[str, tuple[str, str]] = {
    "L1": (
        "SQL database backups are kept 7 days by default; the setting runs from 1 to 35 days.",
        "backup",
    ),
    "L2": (
        "Point-in-time restore exists from the first log backup; a restore point inside the retention period can be chosen.",
        "backup",
    ),
    "L3": (
        "Restore creates a new database in the same workspace and never overwrites; Admin, Contributor or Member can do it.",
        "restore",
    ),
    "L4": ("Backups can be restored only from live SQL databases.", "backup"),
    "L5": (
        "If you delete a database, the system keeps backups until the retention period expires.",
        "backup",
    ),
    "L6": (
        "Restore works only in the Fabric portal; there is no REST API or CLI.",
        "backup",
    ),
    "L7": (
        "Automatic reseed fires only when log use is more than the threshold, the log reuse wait is REPLICATION and is_data_lake_replication_enabled = 1.",
        "reseed",
    ),
    "L8": (
        "Reseed is always on for Azure SQL Database and SQL Managed Instance; on SQL Server 2025 it is off by default.",
        "reseed-sql-server",
    ),
    "L9": (
        "During a reseed the mirrored item stays available but gets no incremental changes until the reseed finishes.",
        "reseed",
    ),
    "L10": (
        "Collaborative workspaces are kept 7 days by default (setting off still means 7); the setting runs from 7 to 90. My workspace is fixed at 30.",
        "workspace-retention",
    ),
    "L11": (
        "Remaining retention = current retention period - days since deletion, so a shorter setting applies to workspaces already deleted, with no grace period.",
        "workspace-retention",
    ),
    "L12": (
        "A tenant admin restores a deleted workspace under a new name and assigns at least one Admin.",
        "workspace-retention",
    ),
    "L13": (
        "Item recovery is on by default with 3 days; the setting runs from 3 to 90 days; when it is off, deleted items are not retained.",
        "item-recovery",
    ),
    "L14": (
        "Contributor, Member and Admin can recover an item; only Admin deletes permanently; Viewer can do neither.",
        "retention-recovery",
    ),
    "L15": (
        "Only listed item types support recovery; other types are irreversibly deleted at once.",
        "retention-recovery",
    ),
    "L16": ("Shared item permissions are not restored.", "retention-recovery"),
    "L17": (
        "Name conflict: the recycle bin restores and renames with an underscore and numeric suffix; the REST API fails with 409 ItemDisplayNameAlreadyInUse.",
        "item-recovery",
    ),
    "A1": (
        "A window ends when the remaining time reaches zero: remaining above zero is recoverable, zero or less is not.",
        "",
    ),
    "A2": (
        "Elapsed time is an exact duration (days and hours), not a count of calendar days.",
        "",
    ),
    "A3": (
        "The reseed threshold (70) is the value Learn uses as an example; the fixture sets it per database, and the demo does not call it a default.",
        "",
    ),
    "A4": (
        "Restore points older than the retention period are not offered, even though weekly backup sets are kept up to a week longer.",
        "",
    ),
    "A5": (
        "A deleted SQL database is reported as unknown because two Learn statements conflict; the demo does not choose.",
        "",
    ),
    "A6": (
        "A workspace or item whose window has closed is treated as gone, although Learn says Fabric checks for expired workspaces periodically.",
        "",
    ),
    "A7": (
        "Log backups in the generated backup catalog are spaced about 10 minutes apart with seeded jitter; Learn gives only an approximate frequency.",
        "",
    ),
}

STATUS_YES = "yes"
STATUS_NO = "no"
STATUS_UNKNOWN = "unknown"
STATUS_BLOCKED = "blocked"
STATUS_LEGEND = (
    "yes = recoverable (for a mirror: the reseed fires); no = not recoverable "
    "(for a mirror: no reseed); blocked = window open, this path fails; "
    "unknown = Learn gives conflicting statements"
)


@dataclass(frozen=True)
class Result:
    """One row of the output table."""

    asset: str
    kind: str
    recoverable: str
    until: str
    by_whom: str
    how: str
    lost: str
    rules: tuple[str, ...]
    boundary: str


def parse_time(text: str) -> datetime:
    """Parse an ISO timestamp that carries an explicit offset (use +00:00, not Z)."""
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError(f"timestamp without an offset: {text!r}")
    return value


def fmt_time(value: datetime) -> str:
    """Fixed-format UTC text for one instant."""
    return value.strftime("%Y-%m-%d %H:%M UTC")


def fmt_span(span: timedelta) -> str:
    """Days, hours and minutes of a non-negative duration."""
    total = int(abs(span).total_seconds()) // 60
    days, rest = divmod(total, 1440)
    hours, minutes = divmod(rest, 60)
    return f"{days}d {hours}h {minutes}m"


def window_text(until: datetime, now: datetime) -> tuple[bool, str]:
    """Return (open, text) for a window ending at ``until`` (rule A1)."""
    remaining = until - now
    if remaining > timedelta(0):
        return True, f"{fmt_time(until)} ({fmt_span(remaining)} left)"
    return False, f"closed {fmt_time(until)} ({fmt_span(remaining)} ago)"


def sql_restore(db: dict[str, Any], now: datetime) -> Result:
    """SQL database point-in-time restore."""
    asset = f"sql: {db['id']}"
    days = int(db["retention_days"])
    if not SQL_RETENTION_MIN <= days <= SQL_RETENTION_MAX:
        return Result(
            asset, "sql", STATUS_NO, "n/a (invalid setting)", "n/a",
            f"retention {days} is outside {SQL_RETENTION_MIN} to {SQL_RETENTION_MAX} days",
            "n/a", ("L1",), "n/a",
        )  # fmt: skip
    if db["state"] == "deleted":
        return Result(
            asset, "sql", STATUS_UNKNOWN, "not decided", "not decided",
            "backup article: backups are kept until retention expires; same article and restore article: restore works only from live databases",
            "not decided", ("L4", "L5", "A5"), BOUNDARY,
        )  # fmt: skip
    target = parse_time(db["restore_point"])
    first_log = parse_time(db["first_log_backup_at"])
    roles = ", ".join(SQL_RESTORE_ROLES)
    if target > now:
        return Result(
            asset, "sql", STATUS_NO, "n/a", "n/a", "restore point is in the future",
            "n/a", ("L2",), "n/a",
        )  # fmt: skip
    if target < first_log:
        return Result(
            asset, "sql", STATUS_NO, f"never (first log backup {fmt_time(first_log)})",
            "n/a", "point-in-time restore starts at the first log backup",
            "the data at this point cannot be restored", ("L2",), "n/a",
        )  # fmt: skip
    until = target + timedelta(days=days)
    is_open, text = window_text(until, now)
    if not is_open:
        return Result(
            asset, "sql", STATUS_NO, text, "n/a", "restore point has left the retention period",
            "the data at this point cannot be restored", ("L1", "L2", "A1", "A2", "A4"), BOUNDARY,
        )  # fmt: skip
    return Result(
        asset, "sql", STATUS_YES, text, roles,
        "portal Restore database: new database in the same workspace, no overwrite, no REST or CLI",
        "changes made after the restore point are not in the new database",
        ("L1", "L2", "L3", "L6", "A1", "A2", "A4"), BOUNDARY,
    )  # fmt: skip


def mirror_reseed(m: dict[str, Any]) -> Result:
    """Automatic reseed decision for one mirrored source database."""
    asset = f"mirror: {m['id']}"
    source = m["source"]
    if source == "sql-server-2025":
        enabled = bool(m["autoreseed_enabled"])
    else:
        enabled = True
    pct = float(m["log_used_percent"])
    threshold = float(m["threshold_percent"])
    met = {
        "log use above threshold": pct > threshold,
        "log reuse wait is REPLICATION": m["log_reuse_wait_desc"] == "REPLICATION",
        "replication flag is 1": int(m["is_data_lake_replication_enabled"]) == 1,
    }
    count = sum(met.values())
    rules = ("L7", "L8", "A3")
    if enabled and count == 3:
        return Result(
            asset, "mirror", STATUS_YES, "n/a (no time window)", "automatic, no user action",
            f"reseed fires: log {pct:g}% > {threshold:g}%, wait REPLICATION, flag 1",
            "no incremental changes until the new snapshot lands; the item stays available",
            (*rules, "L9"), "n/a",
        )  # fmt: skip
    if not enabled:
        how = "autoreseed is off on SQL Server 2025 by default; enable it with sys.sp_change_feed_configure_parameters"
    else:
        failed = ", ".join(k for k, ok in met.items() if not ok)
        how = f"{count} of 3 conditions met; not met: {failed}"
    return Result(
        asset, "mirror", STATUS_NO, "n/a (no time window)", "n/a", how,
        "no reseed; the log is not released by mirroring, and writes fail when the log reaches its maximum size",
        rules, "n/a",
    )  # fmt: skip


def workspace_retention(ws: dict[str, Any], now: datetime) -> Result:
    """Deleted workspace: restore window from the current retention setting."""
    asset = f"workspace: {ws['id']}"
    rules = ["L10", "L11", "L12", "A1", "A2", "A6"]
    if ws["kind"] == "my-workspace":
        days = MY_WORKSPACE_RETENTION
        how = "OneLake catalog > Govern > Workspaces > Restore, as an app workspace; the tenant setting does not apply"
    elif ws["retention_setting_on"]:
        days = int(ws["retention_days_current"])
        if not WS_RETENTION_MIN <= days <= WS_RETENTION_MAX:
            return Result(
                asset, "workspace", STATUS_NO, "n/a (invalid setting)", "n/a",
                f"retention {days} is outside {WS_RETENTION_MIN} to {WS_RETENTION_MAX} days",
                "n/a", ("L10",), "n/a",
            )  # fmt: skip
        how = "OneLake catalog > Govern > Workspaces > Restore"
    else:
        days = WS_RETENTION_DEFAULT
        how = "OneLake catalog > Govern > Workspaces > Restore; setting off, so the 7 day default applies"
    at_deletion = ws.get("retention_days_at_deletion")
    changed = ""
    if ws["kind"] == "collaborative" and at_deletion not in (None, days):
        changed = f"setting was {at_deletion} days at deletion, now {days}"
        how += "; " + changed
    until = parse_time(ws["deleted_at"]) + timedelta(days=days)
    is_open, text = window_text(until, now)
    if not is_open:
        over = "retention period over" + ("; " + changed if changed else "")
        return Result(
            asset, "workspace", STATUS_NO, text, "n/a", over,
            "the workspace and its contents, irreversibly", tuple(rules), BOUNDARY,
        )  # fmt: skip
    return Result(
        asset, "workspace", STATUS_YES, text, "tenant admin", how,
        "nothing listed by Learn beyond the name: a new name and at least one Admin are set at restore",
        tuple(rules), BOUNDARY,
    )  # fmt: skip


def item_recovery(
    item: dict[str, Any], now: datetime, supported: dict[str, bool]
) -> Result:
    """Deleted item: recycle bin or REST recovery."""
    asset = f"item: {item['id']}"
    typ = item["item_type"]
    if typ not in supported:
        return Result(
            asset, "item", STATUS_NO, "n/a (deleted at once)", "n/a",
            f"{typ} is not on the supported list", f"the {typ} and its data, irreversibly",
            ("L15",), "n/a",
        )  # fmt: skip
    days = item["retention_days"]
    if days is None:
        return Result(
            asset, "item", STATUS_NO, "n/a (setting off)", "n/a",
            "Item Recovery is off, so deleted items are not retained",
            "the item, irreversibly", ("L13",), "n/a",
        )  # fmt: skip
    days = int(days)
    if not ITEM_RETENTION_MIN <= days <= ITEM_RETENTION_MAX:
        return Result(
            asset, "item", STATUS_NO, "n/a (invalid setting)", "n/a",
            f"retention {days} is outside {ITEM_RETENTION_MIN} to {ITEM_RETENTION_MAX} days",
            "n/a", ("L13",), "n/a",
        )  # fmt: skip
    until = parse_time(item["deleted_at"]) + timedelta(days=days)
    is_open, text = window_text(until, now)
    preview = " (type is labelled preview)" if supported[typ] else ""
    base_rules = ("L13", "L14", "L15", "A1", "A2", "A6")
    if not is_open:
        return Result(
            asset, "item", STATUS_NO, text, "n/a", "retention period over",
            "the item, irreversibly", base_rules, BOUNDARY,
        )  # fmt: skip
    roles = ", ".join(ITEM_RECOVER_ROLES)
    if item["caller_role"] not in ITEM_RECOVER_ROLES:
        return Result(
            asset, "item", STATUS_BLOCKED, text, roles,
            f"caller is a {item['caller_role']}, which cannot recover items",
            "nothing yet; ask a Contributor, Member or Admin", base_rules, BOUNDARY,
        )  # fmt: skip
    if item["path"] == "rest-api":
        if item["name_conflict"]:
            return Result(
                asset, "item", STATUS_BLOCKED, text, roles,
                "REST Recover Item fails with 409 ItemDisplayNameAlreadyInUse; rename the active item and retry, or use the recycle bin",
                "nothing yet; the item stays soft-deleted", (*base_rules, "L17"), BOUNDARY,
            )  # fmt: skip
        how = "REST Recover Item" + preview
    else:
        how = "workspace recycle bin > Restore" + preview
    lost = "shared permissions (re-share the item)"
    if item["name_conflict"]:
        how += "; name conflict: restored with an underscore and numeric suffix"
        lost += "; the original name"
    extra = ("L16", "L17") if item["name_conflict"] else ("L16",)
    return Result(
        asset, "item", STATUS_YES, text, roles, how, lost,
        (*base_rules, *extra), BOUNDARY,
    )  # fmt: skip


def load_timeline(path: Path = DEFAULT_TIMELINE) -> dict[str, Any]:
    """Read the timeline fixture."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("timeline must be a JSON object")
    return data


def run_timeline(timeline: dict[str, Any]) -> list[Result]:
    """Run all four calculators over one timeline, in a fixed order."""
    now = parse_time(timeline["now"])
    supported = {
        s["type"]: bool(s["preview"]) for s in timeline["supported_item_types"]
    }
    results = [sql_restore(d, now) for d in timeline["sql_databases"]]
    results += [mirror_reseed(m) for m in timeline["mirrors"]]
    results += [workspace_retention(w, now) for w in timeline["workspaces"]]
    results += [item_recovery(i, now, supported) for i in timeline["items"]]
    return results


def render(timeline: dict[str, Any], results: list[Result]) -> str:
    """The one output table plus the rule legend, as text."""
    lines = [
        f"incident time: {fmt_time(parse_time(timeline['incident_time']))}",
        f"now (fixture value, no clock read): {fmt_time(parse_time(timeline['now']))}",
        f"status legend: {STATUS_LEGEND}",
        f"exact window boundary: {BOUNDARY} (Learn does not say whether the last moment is inside)",
        "",
        "| Asset | Recoverable | Until | By whom | How | Lost | Basis |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        cells = (
            r.asset,
            r.recoverable,
            r.until,
            r.by_whom,
            r.how,
            r.lost,
            ",".join(r.rules),
        )
        lines.append("| " + " | ".join(cells) + " |")
    used = sorted(
        {x for r in results for x in r.rules}, key=lambda x: (x[0], int(x[1:]))
    )
    lines += ["", f"Rules used (Learn articles read {DATE_READ}):"]
    for rule in used:
        text, source = RULES[rule]
        tail = (
            f" [{SOURCES[source]}]"
            if source
            else " [demo assumption, not Fabric behaviour]"
        )
        lines.append(f"  {rule}: {text}{tail}")
    return "\n".join(lines) + "\n"


def by_id(results: list[Result]) -> dict[str, Result]:
    """Index results by the asset id (the part after the kind prefix)."""
    return {r.asset.split(": ", 1)[1]: r for r in results}


def main(argv: list[str] | None = None) -> int:
    """Print the table for a timeline."""
    parser = argparse.ArgumentParser(
        description="Recovery window calculators (local simulation)."
    )
    parser.add_argument("--timeline", type=Path, default=DEFAULT_TIMELINE)
    args = parser.parse_args(argv)
    timeline = load_timeline(args.timeline)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("LOCAL SIMULATION - not executed in Fabric")
    sys.stdout.write(render(timeline, run_timeline(timeline)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
