---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — OneLake Security - Unified Data Protection
type: feature
---
# 🔐 OneLake Security - Unified Data Protection

<div align="center" markdown>

**Define Once, Enforce Across Fabric Engines — Data-Plane Security That Lives with the Data**

![Category](https://img.shields.io/badge/Category-Security-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! note "Correction (2026-12-04)"
    Earlier versions of this page listed data access roles as public preview, row-level security as private preview, column-level security as "roadmap 2027", and described column masking functions, a `/lakehouses/{id}/dataAccessRoles` API, a 50-role limit, rate limits and `CREATE SECURITY POLICY` syntax at the OneLake layer. None of that matches the official documentation. Roles, RLS and CLS are **GA** across Fabric engines; CLS **hides** columns (it does not mask them); the REST API lives under `/items/{itemId}/dataAccessRoles`. The unsupported examples were removed.

## 🎯 Overview

OneLake security is the **data-plane** security model for data stored in OneLake. You define roles on an item, scope them to tables, folders, schemas, rows and columns, and Fabric engines enforce them consistently. The **control plane** (workspace roles, item sharing and permissions) decides what someone can *do* to an item; OneLake security decides which *data* a Viewer or Read-permission user can see.

| Axis | Control plane | Data plane (OneLake security) |
|---|---|---|
| Governs | Create, configure, share, delete items | Read and write access to tables, folders, rows, columns |
| Set with | Workspace roles, item permissions | OneLake security roles on an item |
| Affects | Everyone in the workspace | Mainly Viewers and users with Read permission; Admin, Member and Contributor already have data access |

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Data access roles (Read, ReadWrite on tables, folders, schemas) | **GA** | [Data security in OneLake](https://learn.microsoft.com/fabric/onelake/security/get-started-security) | Admin or Member creates roles; Lakehouse supports Read and ReadWrite; mirrored databases, mirrored catalogs and Azure Databricks mirrored catalogs support Read; Grant roles only |
| Row-level and column-level security | **GA** | [Table, column, and row-level security](https://learn.microsoft.com/fabric/onelake/security/table-column-row-security) | Delta Parquet or virtualized Iceberg tables only; only on roles that grant Read (not ReadWrite); RLS and CLS must sit in a single role; RLS has no dynamic or multi-table rules |
| SQL analytics endpoint modes: user identity vs delegated | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [SQL analytics endpoint and OneLake security](https://learn.microsoft.com/fabric/onelake/security/sql-analytics-endpoint-onelake-security) | Delegated mode blocks shortcuts whose source has OneLake RLS/CLS; the item owner cannot be a service principal; dynamic data masking not supported in user identity mode |
| Authorized third-party engines | **Public preview** | [OneLake security integrations](https://learn.microsoft.com/fabric/onelake/security/onelake-security-integrations-overview) | Engine must register as an authorized engine; unauthorized engines are blocked from RLS/CLS tables |
| Data access roles REST API | **GA** per [capability audit](../validation/fabric-capability-audit.md); check the REST reference for the current stage | [Create or update data access roles](https://learn.microsoft.com/rest/api/fabric/core/onelake-data-access-security/create-or-update-data-access-roles) | `PUT` replaces the whole role collection |

**Verified 2026-12-04.** The SQL endpoint mode row and the REST API stage rely on the capability matrix; the other rows were verified against the fetched articles. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** [OneLake data security](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

| Task | Minimum |
|---|---|
| Create, edit, delete OneLake security roles | Workspace **Admin** or **Member** (Fabric Write or Reshare permission on the item) |
| Read secured data | **Viewer** workspace role or **Read** item permission, plus membership in a role that covers the data |
| Use shortcuts with OneLake security | Tenant setting **Users can access data stored in OneLake with apps external to Fabric** enabled |
| Use service principals | Tenant admin enables service principals for the tenant or a security group |

Roles take effect as soon as saved, so confirm intent before adding members.

---

## 🏗️ How it works

```mermaid
flowchart LR
    U[User with Viewer role<br/>or Read permission] --> E[Fabric engine<br/>Spark, SQL endpoint, semantic model, ...]
    E --> R{OneLake security<br/>role evaluation}
    R -->|object-level| T[Tables and folders]
    R -->|column-level| C[Allowed columns only]
    R -->|row-level| W[Allowed rows only]
    X[Unauthorized third-party engine] -.->|blocked on RLS/CLS tables| R
```

- **Roles** have permissions (Read or ReadWrite), a type (Grant only), data in role, and members (Entra users, groups or non-user identities). Because roles only grant, you cannot deny access that another role or permission model grants. Roles combine as a union (the SQL endpoint intersects CLS).
- **DefaultReader.** Every lakehouse has a DefaultReader role that gives anyone with ReadAll access to data. Before restricting a user, remove them from DefaultReader or edit or delete that role, or they keep broad access.
- **Column-level security** hides columns. With `select *` on a partly visible table, Spark returns the allowed columns, while the SQL analytics endpoint and semantic models return an error. A secured column's name can remain visible in some experiences; its values never do.
- **Row-level security** filters rows with rule syntax documented in the [row-level security syntax reference](https://learn.microsoft.com/fabric/onelake/security/row-level-security-syntax). A syntax error can block the table.
- **ReadWrite** gives Viewers write access to selected data through OneLake (Spark, OneLake file explorer, OneLake APIs). It has no effect for Admin, Member or Contributor.
- **Item permissions** gate SQL and OneLake access: Read (metadata only), ReadData (SQL, only in delegated mode), ReadAll (OneLake via DefaultReader), Write.

### SQL analytics endpoint modes (per [capability audit](../validation/fabric-capability-audit.md))

In **user identity mode** the endpoint evaluates OneLake security roles for the caller (OLS_ roles are synced automatically). In **delegated mode** the item owner's identity is used and shortcuts whose source has OneLake RLS/CLS are blocked. Read the official comparison before choosing.

---

## ⚙️ Configuration steps (portal)

1. Open the lakehouse (or supported mirrored item) and select **Manage OneLake security**.
2. On **All roles** select **New**. Name it (alphanumeric, starts with a letter, up to 128 characters, unique, case-insensitive), keep type **Grant**, choose **Read** (add **ReadWrite** only where writes are needed).
3. **Add data**: all data, or selected tables and folders. For RLS or CLS select the table > **Data access** and define the filter or allowed columns (Read roles only).
4. **Add members** and select **Create**.
5. Validate with a Viewer test account in each engine you use (Spark, SQL endpoint, semantic model).

### API (documented operation)

```text
PUT https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items/{itemId}/dataAccessRoles
```

The request body schema is in the [REST reference](https://learn.microsoft.com/rest/api/fabric/core/onelake-data-access-security/create-or-update-data-access-roles). **This call replaces the role collection**: first `GET` the existing roles and preserve every role and member you do not intend to remove.

### Rollback

Export the current roles before changing them (the `GET` call, or the role list in **Manage OneLake security**). To undo, re-`PUT` the saved collection or delete the role in the portal. Removing the last restricting role does not re-hide data from users the DefaultReader role still covers.

---

## 🎰 Casino implementation

!!! info "Illustrative design"
    The role names, table names, columns and group names below are an example design for this POC, not a Microsoft-prescribed layout. The interfaces they use (roles, `Read` permission, RLS rules, CLS, the `dataAccessRoles` API) are documented. All identifiers are synthetic and player identifiers are salted hashes, never names or card numbers.

### Data layout assumed

Gold tables live in `lh_gold` (a lakehouse with schemas enabled, so table paths take the form `/Tables/{schema}/{table}`). Silver compliance tables live in `lh_silver`. If your lakehouse has no schemas, drop the schema segment.

| Item | Table (illustrative) | Notable columns |
|---|---|---|
| `lh_gold` | `casino.slot_performance` | `property_id`, `region`, `machine_id`, `gaming_day`, `coin_in_usd`, `net_win_usd`, `hold_pct` |
| `lh_gold` | `casino.player_value` | `player_hash`, `property_id`, `tier`, `theo_win_usd`, `last_visit_day` |
| `lh_silver` | `casino.cash_transactions` | `txn_id`, `player_hash`, `property_id`, `txn_ts`, `amount_usd`, `txn_type` |
| `lh_silver` | `casino.w2g_events` | `event_id`, `player_hash`, `property_id`, `game_type`, `payout_usd` |

Compliance thresholds come from the repo conventions: CTR at $10,000, SAR structuring pattern of repeated transactions between $8,000 and $9,900, and W-2G at $1,200 (slots), $600 (keno) and $5,000 (poker).

### Role matrix (illustrative design)

OneLake security roles are **grant-only**, so each audience gets a role that lists exactly what it may read. RLS and CLS for the same table and audience sit in the **same role** (the product requires it).

| Role (illustrative) | Item | Data in role | RLS rule | CLS |
|---|---|---|---|---|
| `FloorAnalystProp001` | `lh_gold` | `casino.slot_performance` | `property_id = 'PROP-001'` | none (operational data) |
| `RegionalWestAnalysts` | `lh_gold` | `casino.slot_performance` | `region = 'West'` | none |
| `HostMarketing` | `lh_gold` | `casino.player_value` | `property_id IN ('PROP-001','PROP-002')` | `player_hash` hidden; tier and value columns visible |
| `CompliancePlatform` | `lh_silver`, `lh_gold` | compliance tables and `player_value` | none | none (full columns) |
| `ExecutiveKpi` | `lh_gold` | `casino.slot_performance` only | none | `machine_id` hidden |

Why one role per property group rather than a lookup-table rule: the documented RLS syntax supports comparisons such as `=`, `IN`, `AND` and `OR` against literal values, with rules up to 1,000 characters. The REST reference says row constraints "can also be used to specify dynamic and multi-table flavors of RLS using T-SQL", while the syntax article documents only the static subset. Until those sources agree, this design uses static literals and one role per scope. Add a role when a property joins a region.

### Portal steps for the property analyst role

1. Open `lh_gold`, select **Manage OneLake security** > **New**.
2. Name it `FloorAnalystProp001`, keep type **Grant**, permission **Read** only (RLS and CLS are unavailable on ReadWrite roles).
3. **Selected data** > **Edit** > expand **Tables** > tick `slot_performance` > **Add data**.
4. On the role details page, open **...** next to `slot_performance` > **Row security** and enter:

```sql
SELECT * FROM casino.slot_performance WHERE property_id = 'PROP-001'
```

5. Add the Entra group `sg-casino-floor-prop001` (illustrative name) as a member, then **Create**.
6. Open the **DefaultReader** role and confirm the group's users are not covered by it (remove them, or edit or delete DefaultReader); otherwise they keep full access.

The schema qualifier is required when the item supports schemas, and the table name must match exactly or the rule shows no rows. String comparisons are case-insensitive under the collation the syntax article documents.

### Equivalent role through the documented API

The role below follows the request shape in the official *Create or update data access roles* page: a `decisionRules` entry with a `Permit` effect, a `Path` scope and an `Action` scope, `constraints` for columns and rows, and a Microsoft Entra member. The GUIDs are placeholders.

```json
{
  "value": [
    {
      "name": "FloorAnalystProp001",
      "decisionRules": [
        {
          "effect": "Permit",
          "permission": [
            { "attributeName": "Path",   "attributeValueIncludedIn": ["/Tables/casino/slot_performance"] },
            { "attributeName": "Action", "attributeValueIncludedIn": ["Read"] }
          ],
          "constraints": {
            "columns": [
              {
                "tablePath": "/Tables/casino/slot_performance",
                "columnNames": ["property_id", "region", "machine_id", "gaming_day", "coin_in_usd", "net_win_usd", "hold_pct"],
                "columnEffect": "Permit",
                "columnAction": ["Read"]
              }
            ],
            "rows": [
              {
                "tablePath": "/Tables/casino/slot_performance",
                "value": "SELECT * FROM casino.slot_performance WHERE property_id = 'PROP-001'"
              }
            ]
          }
        }
      ],
      "members": {
        "microsoftEntraMembers": [
          { "objectId": "00000000-0000-0000-0000-000000000001", "tenantId": "00000000-0000-0000-0000-0000000000aa" }
        ]
      }
    }
  ]
}
```

Points from the REST reference that matter for the design:

- **`PUT` replaces the collection.** The call "updates role definitions and creates, updates, or deletes roles to match the provided payload", so the body must contain every role you want to keep, including `DefaultReader` if you still need it.
- **Dry run and concurrency.** `?dryRun=true` previews without changing roles, and an `If-Match` header carrying the quoted ETag makes the write fail with `PreconditionFailed` if the roles changed in the meantime.
- **Column semantics.** The REST page describes `columnNames` as the columns the role **permits**, and says unlisted columns "get the default value null". The portal article describes CLS as hiding columns. Treat the portal behavior as authoritative for design, and verify the API behavior with a test user before relying on it.

### Policy-as-code with dry run (illustrative design)

This script reads the current roles, adds one role, and issues a dry-run `PUT`. It is an example built on the documented `GET` and `PUT` calls, not a Microsoft tool. The list response carries a read-only `eTag` on each role; the script removes that field before sending. Confirm in a dry run that the service accepts the remaining fields before the real write.

```python
"""Add one OneLake security role without dropping existing roles (dry run first)."""
import json
import sys

import requests
from azure.identity import DefaultAzureCredential

WORKSPACE_ID = sys.argv[1]
ITEM_ID = sys.argv[2]            # lh_gold item id
ROLE_FILE = sys.argv[3]          # JSON file containing one role object
APPLY = "--apply" in sys.argv

base = f"https://api.fabric.microsoft.com/v1/workspaces/{WORKSPACE_ID}/items/{ITEM_ID}/dataAccessRoles"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
headers = {"Authorization": f"Bearer {token}"}

roles, url, etag = [], base, None
while url:
    resp = requests.get(url, headers=headers, timeout=60)
    resp.raise_for_status()
    etag = etag or resp.headers.get("ETag")
    body = resp.json()
    roles.extend(body["value"])
    url = body.get("continuationUri")

with open(ROLE_FILE, encoding="utf-8") as fh:
    new_role = json.load(fh)

kept = [r for r in roles if r["name"] != new_role["name"]]
for r in kept:
    r.pop("eTag", None)
payload = {"value": kept + [new_role]}

put_headers = {**headers, "Content-Type": "application/json"}
if etag:
    put_headers["If-Match"] = f'"{etag}"'     # the REST reference says the ETag must be quoted
params = {} if APPLY else {"dryRun": "true"}
resp = requests.put(base, headers=put_headers, params=params, json=payload, timeout=60)
print(resp.status_code, resp.text[:500])
resp.raise_for_status()
```

Per the REST pages, the write call is limited to 50 calls per minute and the list call to 100. Save the `GET` output to your change-control record before any `--apply`; that file is your rollback. Required scope for writes is `OneLake.ReadWrite.All`, and the caller needs reshare permission on the item.

### Validation as a role member (documented behavior)

Sign in as a test user in the property group and check each engine you use. Against the SQL analytics endpoint in user identity mode:

```sql
-- Expect exactly one property
SELECT property_id, COUNT(*) AS rows_visible
FROM casino.slot_performance
GROUP BY property_id;
```

For a role that hides a column, `SELECT *` returns the allowed columns in Spark but an error in the SQL analytics endpoint and semantic models, so test with an explicit column list as well. A rule with a syntax error, or one that does not match the table, produces no rows or a query error.

### Compliance analyst queries (illustrative design)

`CompliancePlatform` members run threshold and structuring checks over the Silver cash table. Thresholds are the repo values; the queries are example detections, not regulatory determinations.

```sql
-- CTR candidates: cash-in at or above $10,000 per gaming day, player and property
SELECT player_hash, property_id, CAST(txn_ts AS DATE) AS gaming_day,
       SUM(amount_usd) AS cash_in_usd, COUNT(*) AS txn_count
FROM casino.cash_transactions
WHERE txn_type = 'CASH_IN'
GROUP BY player_hash, property_id, CAST(txn_ts AS DATE)
HAVING SUM(amount_usd) >= 10000;

-- SAR structuring pattern: two or more cash-ins between $8,000 and $9,900 in a gaming day
SELECT player_hash, property_id, CAST(txn_ts AS DATE) AS gaming_day, COUNT(*) AS near_threshold_txns
FROM casino.cash_transactions
WHERE txn_type = 'CASH_IN' AND amount_usd BETWEEN 8000 AND 9900
GROUP BY player_hash, property_id, CAST(txn_ts AS DATE)
HAVING COUNT(*) >= 2;
```

W-2G checks over `casino.w2g_events` use the game-specific thresholds ($1,200 slots, $600 keno, $5,000 poker). Keep the thresholds in a reference table so a rule change is a data change, not a query rewrite.

### Audit evidence

Role changes appear in the Fabric audit log as `CreateOrUpdateDataAccessRoles` and `ListDataAccessRoles`; the operation list also records `UpdateArtifactRoles` and `GetArtifactRoles` (see the [Fabric operation list](https://learn.microsoft.com/fabric/admin/operation-list)). The operation list itself says the audit log is not a complete source for OneLake data-plane activity; use OneLake diagnostics for that, as shown in [Workspace Monitoring](workspace-monitoring.md#casino-implementation).

---

## 🏛️ Federal implementation

!!! info "Illustrative design"
    Agency codes, schemas, tables and group names are synthetic. This design shows how documented OneLake security roles can separate agency data. It does not establish FedRAMP, FISMA, HIPAA or 42 CFR Part 2 compliance, and commercial documentation does not establish OneLake security behavior in GCC or GCC High. See [Fabric for US Government](fabric-us-government.md).

### Agency isolation by schema

Each agency's Gold tables sit in a dedicated schema of `lh_gold`, so one path-scoped role covers all current tables in that schema.

| Role (illustrative) | Path scope | Notes |
|---|---|---|
| `AgencyUSDA` | `/Tables/usda` | Crop and program tables |
| `AgencySBA` | `/Tables/sba` | Loan portfolio tables |
| `AgencyNOAA` | `/Tables/noaa` | Climate summary tables |
| `AgencyEPA` | `/Tables/epa` | Facility tables |
| `AgencyDOI` | `/Tables/doi` | Resource tables |
| `CrossAgencyOversight` | selected tables in all five schemas | RLS and CLS per table; see below |

Role definition in the API shape (one agency shown; placeholder GUIDs):

```json
{
  "name": "AgencyEPA",
  "decisionRules": [
    {
      "effect": "Permit",
      "permission": [
        { "attributeName": "Path",   "attributeValueIncludedIn": ["/Tables/epa"] },
        { "attributeName": "Action", "attributeValueIncludedIn": ["Read"] }
      ]
    }
  ],
  "members": {
    "microsoftEntraMembers": [
      { "objectId": "00000000-0000-0000-0000-000000000002", "tenantId": "00000000-0000-0000-0000-0000000000aa" }
    ]
  }
}
```

Because roles only grant, isolation holds only when nothing else also covers the data. Check three things before calling a schema isolated: members are not in **DefaultReader**; members are not workspace Admin, Member or Contributor (OneLake security does not restrict those roles); and no shortcut or cross-workspace path exposes the same data.

### Cross-agency reporting with RLS and CLS (illustrative design)

Oversight staff read selected facility and loan tables across agencies, with a row rule limiting reporting years and a column list that omits contact fields. For each table, the row and column rules go in the **same** role:

```sql
SELECT * FROM epa.facility_scores WHERE fiscal_year >= 2024
```

```sql
SELECT * FROM sba.loan_portfolio WHERE fiscal_year >= 2024 AND loan_status IN ('CURRENT','DEFERRED')
```

In the column-security editor set the contact and free-text columns (for example `contact_hash`, `notes_text`) to **Hide**; at least one column must remain allowed. Prefer integer columns such as `fiscal_year` for range comparisons, as the syntax article advises.

### Tribal health tables (illustrative design)

Tables derived from synthetic tribal health data sit in a `tribal_health` schema reachable only by a dedicated, small role. Hide identifier columns (for example `patient_hash`) from analyst roles with CLS. This pattern limits who can read the data; it does not make the workload HIPAA or 42 CFR Part 2 compliant. Dynamic data masking is a Warehouse feature and is not part of OneLake security.

### Continuous evidence (illustrative design)

- Export role definitions with the `GET` call on a schedule and commit the sanitized JSON to a change-control repository; diff each export against the previous one to detect drift.
- Collect `CreateOrUpdateDataAccessRoles` and `UpdateArtifactRoles` activities from the Fabric audit log (see [Fabric Unified Admin Monitoring](fabric-unified-admin-monitoring.md#federal-implementation)).
- Use OneLake diagnostics events to see which principals read each agency path (see [Workspace Monitoring](workspace-monitoring.md#federal-implementation)).

OneLake security is not supported by workspace IP firewall rules, so network and data-plane controls need separate design; see [Workspace IP Firewall](workspace-ip-firewall.md#federal-implementation).

---

## ⚠️ Limitations

- RLS and CLS apply only to Delta Parquet or virtualized Iceberg tables; other table types block the whole table for role members.
- ReadWrite roles cannot carry RLS or CLS.
- A rule that mismatches the table (for example a missing column) fails the query with no data.
- Workspace Admin, Member and Contributor are not restricted by OneLake security roles.
- Delegated SQL endpoint mode blocks shortcuts whose source has OneLake RLS/CLS.
- OneLake security is not supported by workspace IP firewall rules (see [Workspace IP Firewall](workspace-ip-firewall.md)).
- Audit data access with [OneLake diagnostics](workspace-monitoring.md); role changes appear in the Fabric audit log.

---

## 💰 Cost considerations

The official articles list no separate charge for OneLake security roles. OneLake diagnostics and engine queries consume capacity as usual; see [Capacity Surge Protection and Billing](capacity-surge-and-billing.md).

---

## 📚 References

| Resource | URL |
|---|---|
| Data security in OneLake | https://learn.microsoft.com/fabric/onelake/security/get-started-security |
| How OneLake security controls data access | https://learn.microsoft.com/fabric/onelake/security/data-access-control-model |
| Create and manage OneLake security roles | https://learn.microsoft.com/fabric/onelake/security/create-manage-roles |
| Table, column and row-level security | https://learn.microsoft.com/fabric/onelake/security/table-column-row-security |
| OneLake security integrations (preview) | https://learn.microsoft.com/fabric/onelake/security/onelake-security-integrations-overview |
| Create or update data access roles (REST) | https://learn.microsoft.com/rest/api/fabric/core/onelake-data-access-security/create-or-update-data-access-roles |

---

## 🔗 Related Documents

- [OneLake Catalog](onelake-catalog.md) -- the Secure tab manages these roles across items
- [Administration, Licensing and Permissions](administration-licensing-and-permissions.md) -- workspace roles and the permission model
- [Workspace Monitoring](workspace-monitoring.md) -- OneLake diagnostics
- [Workspace IP Firewall](workspace-ip-firewall.md)
- [Tenant Settings Reference](tenant-settings-reference.md)
- [Real-Time Intelligence](real-time-intelligence.md)
- [Fabric IQ](fabric-iq.md)
- [AI Copilot Configuration](ai-copilot-configuration.md)
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md)
- [Network Security Best Practices](../best-practices/network-security.md)
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md)
- [Customer-Managed Keys](../best-practices/customer-managed-keys.md)
- [Architecture](../architecture.md)
- [Security](../security.md)
