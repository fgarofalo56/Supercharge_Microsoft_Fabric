# Operations 10: Recovery windows (what can still be recovered after an incident)

!!! warning "Not executed in Fabric (rules read 2026-12-19)"
    Nothing on this page was executed in Fabric. The local steps run a simulation in plain Python over one fixture file, and the simulation never contacts Fabric. The rules it applies are either cited to a Microsoft Learn article with the date read, or listed as demo assumptions. A demo assumption is the demo's choice. It is not Fabric behaviour.

> Bundle: [Operations](../index.md) | Rows covered: 4 (0 public preview) | Verified against official docs: 2026-12-19 | Execution evidence: not-executed-in-fabric

---

## Business use case

A fictional regional benefits office has an incident at 2026-12-20 09:30 UTC. A batch job damaged a SQL database, a mirror is falling behind, a planning workspace was deleted and a notebook went with it. At 12:00 UTC the responder asks five questions for each asset: can it still be recovered, until when, who can do it, how, and what is lost.

Four Fabric features answer those questions, each with its own limit:

| Asset | Feature | Window |
|---|---|---|
| SQL database | automatic backups and point-in-time restore | 7 days by default, 1 to 35 |
| Mirrored database | automatic reseed | no time window; three conditions |
| Deleted workspace | workspace retention | 7 days by default, 7 to 90; My workspace 30 days |
| Deleted item | item recovery | 3 days by default, 3 to 90 |

The demo reads one timeline and prints one table. Cases sit one hour inside and one hour outside each limit, so you can see where a rule flips. The exact boundary instant is not documented by Learn, and the table says so.

This page covers recovery windows only. For a dropped warehouse see [walkthrough 06 in the analytics bundle](../../analytics/06-warehouse-development-recovery/README.md). For regional failover and sovereign clouds see [walkthrough 08](../08-resilience-and-government-clouds/README.md). For the broader disaster recovery guidance see [Disaster recovery and BCDR](../../../../best-practices/disaster-recovery-bcdr.md).

## Capabilities covered

All four rows are GA. The articles named below carry no preview banner. No row in this group is public preview.

| Row id | Capability | Availability (read 2026-12-19) | Official source |
|---|---|---|---|
| `dm-sqldb-backup-restore` | SQL database in Fabric: automatic backups and point-in-time restore | GA | [Backup](https://learn.microsoft.com/fabric/database/sql/backup), [Restore](https://learn.microsoft.com/fabric/database/sql/restore) |
| `dm-mirror-automatic-reseed` | Automatic reseed for mirrored Azure SQL Database, SQL Managed Instance and SQL Server | GA | [Azure SQL Database](https://learn.microsoft.com/fabric/mirroring/azure-sql-database-automatic-reseed), [SQL Server](https://learn.microsoft.com/fabric/mirroring/sql-server-configure-automatic-reseed) |
| `ops-workspace-retention-recovery` | Workspace retention and recovery | GA | [Workspace retention](https://learn.microsoft.com/fabric/admin/workspace-retention), [Retention and recovery](https://learn.microsoft.com/fabric/admin/retention-recovery) |
| `ops-item-recovery-recycle-bin` | Item soft delete and recovery | GA | [Item recovery](https://learn.microsoft.com/fabric/admin/item-recovery) |

## Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | None for Part A. Part B reads settings in a sandbox you already have. |
| Region | Any. |
| License | None for the local steps. |
| Tenant settings | Read only. This demo never changes a retention setting. Workspace retention and item recovery are tenant settings that only a tenant admin sets. |
| Permissions | Part A needs none. Restoring a SQL database needs Admin, Contributor or Member on the workspace. Restoring a deleted workspace needs a tenant admin. Recovering an item needs Contributor, Member or Admin. Grant nothing to make a step pass. |
| Local tools | Python 3.11.5 or later. Standard library only. |

## How this walkthrough is organised

1. Part A (local simulation, your laptop). Print the table, then run the assertions.
2. Part B (Fabric portal, manual). One section per matrix row, each with the documented limit, the steps and what you should observe. Not executed in Fabric.
3. Part C (cloud smoke test). A dry run that prints a plan. It has no mutating operation.

Approval rule. This group changes nothing. `MUTATIONS` in `cloud_smoke.py` is empty, and `--execute` only refuses. Restoring or recovering anything is a portal action with its own approval.

---

## Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    A pass here shows what the demo's rules produce. It is not evidence that Fabric behaves this way.

Step A1: generate the synthetic backup catalog. Working directory: repository root. The repo's `temp/` folder is git-ignored, for example `temp/operations-10`.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/generate_sample_inputs.py --out <out-dir>
```

Expected: `backup_catalog.csv` and `manifest.json`, identical on every run.

Step A2: print the table.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/recovery_windows.py
```

Expected: the incident time, "now", a status legend, one table with 37 rows, and the list of rules used.

Step A3: run the assertions.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/local_validation.py --inputs <out-dir>
```

Expected: `PASS` for the four row ids, two further `PASS` lines for the walkthrough, exit 0.

Step A4: preflight and dry run. With nothing configured, preflight exits 2 and the smoke script prints its plan.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/preflight.py
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/cloud_smoke.py
```

### How to read the table

Each row has seven columns: asset, recoverable, until, by whom, how, lost and basis. The `Recoverable` column takes four values.

| Value | Meaning |
|---|---|
| yes | Recoverable. For a mirror, the reseed fires. |
| no | Not recoverable. For a mirror, no reseed. |
| blocked | The window is open but this path fails: a Viewer, or a REST call that hits a name conflict. |
| unknown | Learn gives two statements that conflict, and the demo does not choose. |

`Until` shows the end of the window and the time left, or the time since it closed. `Basis` lists rule ids. An id that starts with `L` is cited to Learn, and one that starts with `A` is a demo assumption. The table is printed with the rule text and URL underneath.

### The cases, one hour either side of each limit

"Now" is 2026-12-20 12:00 UTC. Each case sits exactly 1 hour inside or 1 hour outside its limit.

| Asset | Limit | Inside (1 hour) | Outside (1 hour) |
|---|---|---|---|
| SQL database restore point | 1 day | yes, 1h 0m left | no, closed 1h 0m ago |
| SQL database restore point | 7 days | yes, 1h 0m left | no, closed 1h 0m ago |
| SQL database restore point | 35 days | yes, 1h 0m left | no, closed 1h 0m ago |
| Collaborative workspace | 7 days | yes, 1h 0m left | no, closed 1h 0m ago |
| Collaborative workspace | 90 days | yes, 1h 0m left | no, closed 1h 0m ago |
| My workspace | 30 days (the tenant setting of 90 is ignored) | yes, 1h 0m left | no, closed 1h 0m ago |
| Item | 3 days | yes, 1h 0m left | no, closed 1h 0m ago |
| Item | 90 days | yes, 1h 0m left | no, closed 1h 0m ago |

The exact boundary is not documented. Learn says what the period is and how remaining time is computed for workspaces. It does not say whether the last moment is still inside. Demo assumption A1 picks one answer: a window ends when the remaining time reaches zero, so zero is outside. A2 measures elapsed time as an exact duration. Learn counts "days", and the demo does not know how Fabric rounds them.

### Other cases in the table

| Case | Result | Why |
|---|---|---|
| Restore point after creation but before the first log backup | no | Point-in-time restore starts when the first log backup exists |
| Deleted SQL database | unknown | Two statements in the backup article point opposite ways; see below |
| Mirror with all three reseed conditions | yes | Log use above the threshold, wait `REPLICATION`, flag 1 |
| Mirror with two of three conditions (three variants) | no | All three are needed |
| Log use exactly at the threshold | no | Learn says "more than" the threshold |
| SQL Server 2025 mirror, default setting | no | Autoreseed is off by default there |
| SQL Server 2025 mirror, autoreseed enabled | yes | Enabled with `sys.sp_change_feed_configure_parameters` |
| Workspace deleted 30 days ago, setting cut from 30 to 7 | no | Remaining retention uses the current setting, with no grace period |
| Workspace deleted 10 days ago, setting raised from 30 to 60 | yes, 50 days left | The example in the Learn article |
| Item type not on the supported list | no | Deleted at once, irreversibly |
| Name conflict, recycle bin | yes | Restored and renamed with an underscore and a numeric suffix |
| Name conflict, REST API | blocked | `409 Conflict`, `ItemDisplayNameAlreadyInUse` |
| Caller is a Viewer | blocked | Only Contributor, Member and Admin recover items |
| Item Recovery setting off | no | Deleted items are not retained |

### Two statements about a deleted SQL database

The backup article says both of these, in different places. The demo prints both and does not pick one.

> If you delete a database, the system keeps backups in the same way for an online database, until the retention period expires.

> You can only restore database backups from the live SQL databases.

The first reads as if a deleted database stays restorable for its retention period. The second says only a live database can be restored. The restore article adds that deleting a database during a restore cancels the restore and the data cannot be recovered. A third item is in the item recovery article: its supported list names SQL database and marks it preview. Learn does not say how that relates to the two statements above, so the table reports `unknown` and does not pick a reading.

### What Microsoft Learn does not say

| Question | What the demo does |
|---|---|
| Is the last day or the last moment of a window inside it? | Prints "not documented"; assumption A1 ends the window at zero remaining |
| How Fabric counts days (calendar days or 24 hour blocks) | Assumption A2: exact duration |
| Whether SQL restore points older than the retention period can be chosen, given that weekly backup sets are kept up to a week longer | Assumption A4: they cannot |
| Whether a deleted SQL database can be restored | Reported as unknown (A5) |
| The default autoreseed threshold. The articles give 70 percent only as an example | The fixture sets 70 for each database (A3); the demo does not call it a default |
| What changing the item retention does to items already deleted. Learn says this for workspaces, not for items | Not simulated; the case is left out |
| What happens to soft-deleted items when their workspace is deleted | Not simulated; the case is left out |
| What a restored workspace loses beyond the name and the roles you assign | The table says Learn lists nothing else |
| How soon Fabric removes an expired workspace. Learn says it checks periodically | Assumption A6: treated as gone when the window closes |
| How closely log backups follow the 10 minute figure | Learn says "approximately"; the sample catalog uses seeded jitter (A7) |

### Demo assumptions

| Id | Assumption |
|---|---|
| A1 | A window ends when the remaining time reaches zero. |
| A2 | Elapsed time is an exact duration, not a count of calendar days. |
| A3 | The reseed threshold of 70 comes from the example in the articles. The fixture sets it for each database. |
| A4 | Restore points older than the retention period are not offered. |
| A5 | A deleted SQL database is `unknown` because two statements conflict. |
| A6 | A closed window means the data is gone, although Fabric removes expired workspaces on a periodic check. |
| A7 | Log backups in the sample catalog are spaced about 10 minutes apart with seeded jitter. |

The rule module (`recovery_windows.py`), the fixture (`incident_timeline.json`) and this page all state the same limits. `local_validation.py` asserts that the module and the fixture agree and that this page states each limit.

---

## Part B: Fabric portal walkthrough (manual, not executed)

### P-01. SQL database backup and point-in-time restore (`dm-sqldb-backup-restore`)

Availability: GA, read 2026-12-19 ([backup](https://learn.microsoft.com/fabric/database/sql/backup), [restore](https://learn.microsoft.com/fabric/database/sql/restore)). Execution: not executed in Fabric. Minimum role: Admin, Contributor or Member on the workspace.

Documented limits. Backups are kept 7 days by default. The retention setting runs from 1 to 35 days (the backup article says "from 1 to 35 days" in the portal steps and "up to 35 days" in the retention section). The service takes a full backup weekly, a differential every 12 hours and a log backup about every 10 minutes, and you cannot change the schedule or turn it off. Point-in-time restore becomes available when the first log backup exists. A restore creates a new database in the same workspace and cannot overwrite. There is no cross-workspace or cross-region restore, no long-term retention, and no REST API, PowerShell or CLI for restore. Deleting the workspace deletes its databases, and they cannot be recovered.

Steps (read only until you choose to restore):

1. Open the database settings and choose Restore Points. Write down the earliest and latest restore point. The portal shows local time, not UTC.
2. Optionally run `SELECT * FROM sys.dm_database_backups WHERE in_retention = 1 ORDER BY backup_finish_date DESC;` in the query editor and compare.
3. To restore, right-click the database, choose Restore database, name the new database and pick a time.

Expected observations: a window that matches the retention setting. The restored copy appears as a new item beside the original.

Lost: changes made after the restore point are not in the new database.

Rollback: delete the new database you created, if you no longer want it. Do this by hand, with an approval.

Verification: local, Step A3 prints `PASS  dm-sqldb-backup-restore`. Portal: tick P-01 in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Automatic reseed for mirrored databases (`dm-mirror-automatic-reseed`)

Availability: GA, read 2026-12-19 ([Azure SQL Database](https://learn.microsoft.com/fabric/mirroring/azure-sql-database-automatic-reseed), [SQL Server](https://learn.microsoft.com/fabric/mirroring/sql-server-configure-automatic-reseed)). Execution: not executed in Fabric. Minimum role: read access to the source database for the checks.

Documented rules. A reseed fires only when all three hold: the log is more than the threshold percent full (the articles say "for example, 70"), the log reuse wait is `REPLICATION`, and `sys.databases.is_data_lake_replication_enabled` is 1. On Azure SQL Database and SQL Managed Instance the feature is always on. On SQL Server 2025 it is off by default and you enable it with `sys.sp_change_feed_configure_parameters @autoreseed = 1, @autoreseedthreshold = 70`. During a reseed the mirrored item is available but gets no incremental changes until it finishes. A reseed can be at database level or table level. The demo models the database level. The same Learn page lists user-assigned managed identity support as preview. It is a separate matter from the reseed rules and is not simulated.

Steps (read only):

1. On the source database run `SELECT [name], log_reuse_wait_desc FROM sys.databases WHERE is_data_lake_replication_enabled = 1;` and note whether the wait is `REPLICATION`.
2. Check log use with the script in the article.
3. During a reseed, read `reseed_state` from `sys.sp_help_change_feed_settings`.

Expected observations: a wait reason and a log percentage you can compare with the three conditions.

Rollback: none for the reads. Enabling autoreseed on SQL Server 2025 is a change to a source database. This demo does not make it.

Verification: local, Step A3 prints `PASS  dm-mirror-automatic-reseed`. Portal: tick P-02.

### P-03. Workspace retention and recovery (`ops-workspace-retention-recovery`)

Availability: GA, read 2026-12-19 ([workspace retention](https://learn.microsoft.com/fabric/admin/workspace-retention), [overview](https://learn.microsoft.com/fabric/admin/retention-recovery)). Execution: not executed in Fabric. Minimum role: tenant admin.

Documented limits. A deleted collaborative workspace is kept 7 days by default. The Define workspace retention period setting runs from 7 to 90 days, and with the setting off the period is still 7 days. My workspace is fixed at 30 days and the setting does not touch it. Remaining retention is the current period minus the days since deletion. A shorter setting therefore applies to workspaces already deleted, and a workspace past the new period becomes eligible for permanent deletion at the next check, with no extra grace period. Fabric checks periodically, so a raised setting still extends a workspace that shows the status Deleted, but not one whose permanent deletion has started.

Steps (read only until you choose to restore):

1. Open OneLake catalog, then Govern, then Workspaces. Write down the deleted workspaces and their status.
2. Open the tenant setting and write down the retention period. Do not change it.
3. To restore, select the workspace, choose Restore, enter a new name and assign at least one Admin.

Expected observations: a list of deleted workspaces. Compute each remaining period by hand from the setting and compare with the demo table.

Rollback: none for the reads. Before anyone shortens the period, restore the deleted workspaces that are still needed.

Verification: local, Step A3 prints `PASS  ops-workspace-retention-recovery`. Portal: tick P-03.

### P-04. Item recovery and the recycle bin (`ops-item-recovery-recycle-bin`)

Availability: GA, read 2026-12-19 ([item recovery](https://learn.microsoft.com/fabric/admin/item-recovery), [supported types](https://learn.microsoft.com/fabric/admin/retention-recovery)). Execution: not executed in Fabric. Minimum role: Contributor to recover; Admin to delete permanently.

Documented limits. Item recovery is on by default with 3 days. The Item Recovery setting runs from 3 to 90 days and can be turned off, and then deleted items are not retained. Only the listed item types are recoverable, and the list marks some types preview (data agent, graph index, graph queryset, map, ontology and SQL database). Other types are deleted at once. Shared permissions are not restored. If the name conflicts with an active item, the recycle bin restores the item under a new name with an underscore and a numeric suffix, and the REST Recover Item call fails with `409 Conflict` and the code `ItemDisplayNameAlreadyInUse`. After a permanent delete, OneLake keeps the data seven more days, and you cannot restore it. Soft-deleted items still incur OneLake storage cost.

Steps (read only until you choose to recover):

1. Open the workspace and choose Recycle bin. Write down the items and their deletion dates.
2. Recover one item you created for the test and note any rename.
3. Re-share it with the people who had access, because shared permissions do not come back.

Expected observations: the item returns to its workspace with its properties. A name conflict shows a renamed item in the portal and `409` in REST.

Rollback: delete the test item again. A permanent delete is final, so do it only for an item you created for this test.

Verification: local, Step A3 prints `PASS  ops-item-recovery-recycle-bin`. Portal: tick P-04.

---

## Part C: Cloud smoke test

`cloud_smoke.py` has no mutating operation and no network call in any mode. With no arguments it prints a plan: two read-only T-SQL checks for a person to run and the portal steps above. `--execute` needs `--scope-file` and then refuses, because there is nothing to execute.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/cloud_smoke.py
```

Expected: `DRY RUN - not executed in Fabric. No network calls are made.` and the plan, exit 0.

## Error recovery

| Symptom | Likely cause | Action |
|---|---|---|
| `local_validation.py` exits 2 | The sample inputs are missing | Run Step A1 and pass its output folder as `--inputs` |
| `preflight.py` exits 2 | A required variable is not set | Read the message; it names the variable and never prints a value |
| Restore database is greyed out | No role on the workspace, or the database is deleted | Check your role; for a deleted database see the two statements above |
| Restore from the recycle bin renamed the item | A name conflict | Rename it after the restore |
| REST recover returns 409 | A name conflict | Rename the active item and retry, or use the recycle bin |

## Cost bounds

Part A costs nothing. In the portal, a restore creates a new SQL database, and starting a point-in-time restore can bring a paused database online, which can use capacity units. Longer SQL backup retention raises the storage used in your capacity. Soft-deleted items still incur OneLake storage cost until they are permanently deleted. This demo creates nothing.

## Cleanup

Part A leaves only the folder you passed to `--out`; delete it. Part B leaves a restored database or a recovered item if you ran those steps. Remove those by hand, with approval, and only the ones you created.

## Sample inputs

The recipe is in `scripts/demos/fabric-capability-refresh/operations/recovery-windows/sample_inputs/README.md`. The timeline fixture is `fixtures/incident_timeline.json` in the same code folder.

## Related

- [Analytics walkthrough 06: warehouse development and recovery](../../analytics/06-warehouse-development-recovery/README.md)
- [Operations walkthrough 08: resilience and government clouds](../08-resilience-and-government-clouds/README.md)
- [Disaster recovery and BCDR](../../../../best-practices/disaster-recovery-bcdr.md)
- [Test plan](TEST_PLAN.md)
