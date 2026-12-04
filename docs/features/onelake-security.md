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

## 🎰 Role design examples (conceptual)

| Persona | Role scope | RLS / CLS idea |
|---|---|---|
| Floor analyst | `slot_performance` table | RLS on property; CLS hiding player identifiers |
| Compliance officer | Compliance and player tables | No row filter; separate role with full columns |
| Federal agency reporter | Agency tables | RLS scoped to the agency; CLS hiding PII columns |

Keep RLS and CLS for one audience in **one role**; do not split them across roles for the same table. Hashing or partial masking is not a OneLake security feature; use Warehouse dynamic data masking or transform the data in a Silver or Gold layer.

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
