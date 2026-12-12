---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Warehouse T-SQL Enhancements
type: feature
---
# 🧮 Warehouse T-SQL Enhancements — IDENTITY, Regex, QUALIFY, Bulk Copy, COPY INTO with Workspace Identity

<div align="center" markdown>

**Per-Feature Availability for the T-SQL Surface of Fabric Data Warehouse (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Data_Warehouse-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Several T-SQL capabilities for Fabric Data Warehouse landed or changed stage during 2026. They are easy to over-claim, because the What's new release tracker and the reference articles do not always agree. This page records the stage of each one **per feature**, with the official article, the restrictions, and where official sources conflict.

The page is documentation only. Nothing here has been executed against a Fabric tenant by this repository.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| `IDENTITY` columns | **GA** (What's new, Aug 2026; article has no preview banner) | `bigint` only; no seed or increment; cannot add to an existing table with `ALTER TABLE`; values unique but not ordered or gap-free | [IDENTITY columns](https://learn.microsoft.com/fabric/data-warehouse/identity) |
| `COPY INTO` with workspace identity | **GA** (What's new, Aug 2026) | Source in Azure storage or OneLake; run still uses the caller's SQL security context | [Ingest data](https://learn.microsoft.com/fabric/data-warehouse/ingest-data) |
| Bulk Copy / BCP API (`bcp`, `SqlBulkCopy`, `SQLServerBulkCopy`) | **Public preview** (article title "(Preview)") | Microsoft Entra authentication only; warehouse only (`bcp` cannot import into a SQL analytics endpoint) | [BCP API (Preview)](https://learn.microsoft.com/fabric/data-warehouse/ingest-data-bulk-copy) |
| Regular expression scalar functions (`REGEXP_LIKE`, `REGEXP_REPLACE`, `REGEXP_SUBSTR`, `REGEXP_INSTR`, `REGEXP_COUNT`) | **Public preview** ("Regular expressions are currently in preview") | Scalar only: table-valued `REGEXP_MATCHES` and `REGEXP_SPLIT_TO_TABLE` are not available | [Regular expression functions](https://learn.microsoft.com/fabric/data-warehouse/regular-expressions) |
| `QUALIFY`, `GROUP BY ALL`, `ORDER BY ALL`, analytical functions (`MEDIAN`, `QUANTILE`, `APPROX_*`) | **Availability unconfirmed for the stage label.** What's new lists "Warehouse T-SQL enhancements (Preview)"; the T-SQL surface-area article lists them as supported with no preview label | Treat as preview until the monthly GA table or the article states a stage | [T-SQL surface area](https://learn.microsoft.com/fabric/data-warehouse/tsql-surface-area) |
| Nested CTEs | **Public preview** (surface-area article) | Standard and sequential CTEs are GA | [T-SQL surface area](https://learn.microsoft.com/fabric/data-warehouse/tsql-surface-area) |
| `ALTER TABLE ... ALTER COLUMN` | **Public preview** | See [ALTER COLUMN](warehouse-alter-column.md) | [T-SQL surface area](https://learn.microsoft.com/fabric/data-warehouse/tsql-surface-area) |
| `MERGE` | **GA** (surface-area article) | | [T-SQL surface area](https://learn.microsoft.com/fabric/data-warehouse/tsql-surface-area) |
| T-SQL scalar user-defined functions | **Availability unconfirmed — official sources conflict (as of 2026-12-04)** | Not presented as runnable; see below | [Use scalar functions](https://learn.microsoft.com/fabric/data-warehouse/develop-scalar-functions) |

!!! warning "Sovereign clouds"
    Commercial-cloud documentation does not establish that any feature above is available in GCC, GCC High or FedRAMP boundaries. See [Fabric for US Government](fabric-us-government.md).

### Scalar user-defined functions: availability unconfirmed — official sources conflict (as of 2026-12-04)

Two official statements disagree and no article states general availability:

1. **What's new in Microsoft Fabric, "Features currently in preview" table:** scalar user-defined functions "are now supported as a preview feature".
2. **Learn reference articles:** [Use scalar functions](https://learn.microsoft.com/fabric/data-warehouse/develop-scalar-functions), [Create scalar user-defined functions](https://learn.microsoft.com/fabric/data-warehouse/how-to-inline-udf) and the `CREATE FUNCTION` reference carry **no preview banner or stage word** for native T-SQL scalar UDFs. `CREATE FUNCTION` says only that "External UDFs are a preview feature in Fabric Data Warehouse", which implies native UDFs are not preview.

This repository therefore labels the capability **unconfirmed** and does not present it as runnable. The constraints documented in the reference article, useful when the conflict resolves: `INLINE = AUTO` is the only `INLINE` value; `ENCRYPTION`, `EXECUTE AS` and `NATIVE_COMPILATION` are unsupported; a UDF must be inlineable to be used in a query over user tables (otherwise the error is `Scalar UDF execution is currently unavailable in this context`); nesting is limited to 4 levels when the body touches tables, views or inline TVFs, otherwise 32; data-changing statements, dynamic SQL, temp tables, stored-procedure calls and `TRY...CATCH` are not allowed in the body; the SQL analytics endpoint can create, alter and drop scalar functions but stays read-only for table data. Re-verify before any demo.

## 🔐 Prerequisites and permissions

- A Fabric warehouse (IDENTITY, COPY INTO, BCP API need a **warehouse**, not a SQL analytics endpoint, for writes).
- Workspace Admin, Member or Contributor to create objects; Viewer is read-only.
- COPY INTO with workspace identity: a workspace identity must exist for the workspace and be granted access to the storage source; specify `CREDENTIAL = (IDENTITY = 'Workspace Identity')`.
- BCP API: Microsoft Entra ID authentication (SQL authentication is not supported in Warehouse); `bcp ... -G` for Entra.

## ⚙️ Configuration and usage

### IDENTITY

```sql
CREATE TABLE Employees (
    EmployeeID BIGINT IDENTITY,
    FirstName VARCHAR(50),
    LastName VARCHAR(50)
);
```

To load explicit values (for example a `-1` unknown member) use `SET IDENTITY_INSERT dbo.Employees ON`, insert with a column list, set it `OFF`, then run `DBCC CHECKIDENT('dbo.Employees', RESEED);` (only the `RESEED` option is supported). Source: [IDENTITY columns](https://learn.microsoft.com/fabric/data-warehouse/identity).

### Regular expressions (preview)

```sql
SELECT Comment,
       REGEXP_SUBSTR(Comment, 'ORD-\d+') AS OrderNumber
FROM (VALUES ('Customer called about ORD-10293 and ORD-10311.'),
             ('No order referenced.')) AS t (Comment);
```

`REGEXP_LIKE` returns Boolean and cannot be a column on its own: wrap it in `CASE`. Regex functions ignore column collation; use the `i` / `c` flags. Pattern limit 8,000 bytes; `varchar(max)` input up to 2 MB. Source: [regular-expressions article](https://learn.microsoft.com/fabric/data-warehouse/regular-expressions).

### BCP API (preview)

```console
bcp dbo.Sales in sales.csv -S <workspace-endpoint> -d <database> -G -U <user@domain.com> -c -t ,
```

Source: [BCP API (Preview)](https://learn.microsoft.com/fabric/data-warehouse/ingest-data-bulk-copy). Microsoft recommends `COPY INTO` for the highest file-based throughput when files can be staged; use BCP API when data is already in the client tier. Documented batch guidance is roughly 150 MB to 1 GB per batch (start at 250-500 MB). These are vendor guidance, not measurements from this repository.

## ⚠️ Limitations

- Not supported in Warehouse: triggers, synonyms, recursive queries, materialized views, `PREDICT`, `FOR XML`, vector data type, manually created multi-column statistics.
- `FOR JSON` must be the last operator and cannot be used in a subquery.
- Only `ALTER TABLE` add nullable column, drop column, `NOT ENFORCED` constraints and (preview) `ALTER COLUMN` are allowed.

## 💰 Cost considerations

All features consume Fabric capacity (CUs) as warehouse compute. Bulk copy and COPY INTO load costs scale with data volume; no separate meter is documented for these features.

## 🧪 Hands-on walkthrough

[Warehouse development and recovery walkthrough](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) (created by a later lane; the link resolves once it exists). The scalar-UDF row has no walkthrough because it is unconfirmed.

## 🔗 Related pages

- [Warehouse ALTER COLUMN](warehouse-alter-column.md)
- [Warehouse recovery, clone and time travel](warehouse-recovery-clone-time-travel.md)
- [Federated Fabric across GCC](federated-fabric-gcc.md)
- [Warehouse AI functions](warehouse-ai-functions.md)
