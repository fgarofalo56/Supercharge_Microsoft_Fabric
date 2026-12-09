---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Warehouse Recovery, Clone Table and Time Travel
type: feature
---
# 🛟 Warehouse Recovery, Clone Table and Time Travel

<div align="center" markdown>

**Point-in-Time Queries, Zero-Copy Clones, Restore Points, Snapshots and Dropped-Warehouse Recovery**

![Category](https://img.shields.io/badge/Category-Data_Warehouse-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric Data Warehouse keeps prior versions of table data (as Delta Lake history in OneLake) for a configurable retention period. Four recovery features sit on that history: **time travel** (`OPTION (FOR TIMESTAMP AS OF ...)`), **table clone** (`CREATE TABLE ... AS CLONE OF`), **restore points** with **restore in-place**, and **warehouse snapshots**. A fifth, **dropped item recovery**, restores a deleted warehouse from the workspace recycle bin.

The page is a **documentation deliverable**. Nothing here has been executed against a Fabric tenant by this repository; the capability matrix records every row as `not-executed-in-fabric`.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability. Availability is per capability:

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| Warehouse time travel (`FOR TIMESTAMP AS OF`) | **GA** (no stage label on the warehouse behaviour) | UTC only; max 3 fractional-second digits; one hint per `SELECT`; not in view definitions; not in Power BI Desktop DirectQuery or *Explore this data* | [Query data as it existed in the past](https://learn.microsoft.com/fabric/data-warehouse/time-travel) |
| Time travel on the **SQL analytics endpoint** | **Public preview** (article intro: "warehouse and SQL analytics endpoint items (preview)") | Only for endpoints created with the *new metadata sync*; limited by Delta vacuum retention, not warehouse retention | [Time travel](https://learn.microsoft.com/fabric/data-warehouse/time-travel) |
| Configurable retention (1-120 days) | **Public preview** (article title "(preview)") | Warehouse only; default 30 days; whole days; decreasing is irreversible for data access | [Data retention](https://learn.microsoft.com/fabric/data-warehouse/data-retention) |
| Clone table | **GA** (no stage banner) | Warehouse only; same warehouse only (no cross-warehouse or cross-workspace); no warehouse or schema clone; not on SQL analytics endpoint | [Clone table](https://learn.microsoft.com/fabric/data-warehouse/clone-table) |
| Restore in-place (restore points) | **GA** (no stage banner; the retention range it uses is preview) | Warehouse only; only workspace Admin restores; cannot restore to a new name or workspace | [Restore in-place](https://learn.microsoft.com/fabric/data-warehouse/restore-in-place) |
| Warehouse snapshots | **GA** (no stage banner) | Read-only child item; not Direct Lake; not on SQL analytics endpoint; not a shortcut source | [Warehouse snapshots](https://learn.microsoft.com/fabric/data-warehouse/warehouse-snapshot) |
| Dropped warehouse recovery | **GA** (What's new, July 2026) | Needs the **Item Recovery** tenant setting (default on, 3-90 days); see discrepancy note below | [Recover or permanently delete items](https://learn.microsoft.com/fabric/admin/item-recovery) |

!!! warning "Sovereign clouds"
    Commercial-cloud documentation does not establish availability in GCC, GCC High or other sovereign clouds. See [Fabric for US Government](fabric-us-government.md).

> **Resolved (2026-12-05):** Contributor and above (Contributor, Member and Admin) can restore a dropped warehouse; only a workspace Admin can permanently delete. Source: the [item recovery article](https://learn.microsoft.com/fabric/admin/item-recovery), which the capability matrix now follows.

## 🔐 Prerequisites and permissions

| Task | Required |
|---|---|
| Query with time travel | Workspace Admin, Member, Contributor or Viewer (CLS, RLS and DDM still apply) |
| Create or delete a table clone | Admin, Member or Contributor; `SELECT` on all source rows and columns; `CREATE TABLE` in the target schema |
| Create, rename or delete user-defined restore points | Admin, Member or Contributor |
| Restore a warehouse in-place | Workspace Admin |
| Create or manage a snapshot | Admin, Member or Contributor (Viewer can query) |
| Set the retention period | Workspace Admin (see [ALTER DATABASE SET](warehouse-alter-database-set.md)) |
| Recover a dropped warehouse | Contributor or higher; tenant admin sets the retention period |

## 🧠 How it works

```mermaid
flowchart LR
    W[Warehouse writes] --> D[(Delta history in OneLake)]
    D -->|retention window 1-120 days| TT[Time travel query]
    D --> CL[Table clone - metadata copy]
    D --> RP[Restore points - every 8 h + user-defined]
    D --> SN[Warehouse snapshot - read-only child item]
    RP --> RI[Restore in-place - overwrites warehouse]
```

Clones and restore points copy **metadata only** and keep referencing the same parquet files, so they are fast and low in storage cost. Retained history is billed as OneLake storage; there is no compute charge for retention itself.

## ⚙️ Configuration and usage

### Time travel

```sql
SELECT *
FROM [dbo].[dimension_customer] AS DC
OPTION (FOR TIMESTAMP AS OF '2024-03-13T19:39:35.28'); -- UTC
```

Source: [time-travel article](https://learn.microsoft.com/fabric/data-warehouse/time-travel). A time-travel query returns the **latest** table schema; it fails if it references a column introduced after the requested time.

### Clone a table

Use `CREATE TABLE ... AS CLONE OF` (current state, or a past point inside the retention window). See the [T-SQL reference](https://learn.microsoft.com/sql/t-sql/statements/create-table-as-clone-of-transact-sql?view=fabric&preserve-view=true) and the [portal tutorial](https://learn.microsoft.com/fabric/data-warehouse/tutorial-clone-table-portal). The clone inherits object-level security, RLS, DDM and primary or unique key constraints, then becomes independent of the source.

### Restore points and restore in-place (portal)

1. Open the warehouse and go to **Settings > Restore points** to list system-created and user-defined points.
2. Create a user-defined point before and after large changes (portal steps: [Restore in-place in the Fabric portal](https://learn.microsoft.com/fabric/data-warehouse/restore-in-place-portal)).
3. As Workspace Admin, choose a point and restore. The warehouse keeps its name and is overwritten. If you see Error 5064, resubmit the restore.

System restore points are created every eight hours while the warehouse is active and the capacity is running (eight-hour RPO). A minimum of 20 points is kept at the default 30-day retention (fewer for shorter retention: 1 day keeps 1, 7 days keeps 5, 20 days keeps 14).

### Warehouse snapshots

- **Portal:** ribbon **Management > New warehouse snapshot**; update with **Manage warehouse snapshot** or **Capture new state**.
- **T-SQL:** `ALTER DATABASE [<snapshot name>] SET TIMESTAMP = CURRENT_TIMESTAMP;` or `SET TIMESTAMP = '2025-04-27T18:10:00.00';` (UTC, within retention).
- **REST:** `POST https://api.fabric.microsoft.com/v1/workspaces/<workspace ID>/items` with `"type": "WarehouseSnapshot"` and a `creationPayload` holding `parentWarehouseId` and `snapshotDateTime` ([create and manage a snapshot](https://learn.microsoft.com/fabric/data-warehouse/create-manage-warehouse-snapshot)).

Snapshot names must be unique across the warehouse and its SQL analytics endpoint. A retention decrease that would invalidate a snapshot is blocked until the snapshot is advanced or deleted.

### Dropped warehouse recovery

1. Confirm the **Item Recovery** tenant setting (OneLake catalog > Govern > Configurations > Tenant settings). Default is on with a 3-day period; configurable 3-90 days.
2. In the workspace open **Recycle bin**, select the warehouse, choose **Restore**. A name clash is auto-renamed in the portal; the REST `Recover Item` call returns `409 ItemDisplayNameAlreadyInUse` instead.

## ⚠️ Limitations

- Pausing capacity stops restore-point creation and stalls retention cleanup until resume.
- Snapshots protect data, not schema: a dropped or altered column breaks reports that use the snapshot.
- Dropping and recreating a table removes its history.
- Query Insights and SQL audit logs are not governed by warehouse retention.

## 💰 Cost considerations

Longer retention increases OneLake storage in proportion to daily change volume. Clone and restore-point creation and restore operations consume capacity compute. Restoring itself does not add storage charges.

## 🧪 Hands-on walkthrough

[Warehouse development and recovery walkthrough](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) (created by a later lane; the link resolves once it exists).

## 🔗 Related pages

- [ALTER DATABASE SET](warehouse-alter-database-set.md)
- [Warehouse T-SQL enhancements](warehouse-t-sql-enhancements.md)
- [Disaster Recovery and BCDR](../best-practices/disaster-recovery-bcdr.md)
