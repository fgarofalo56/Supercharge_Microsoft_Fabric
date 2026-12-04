---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric Apps — Data-Driven Apps on Fabric (Rayfin SDK)
type: feature
---
# 🧩 Fabric Apps — Data-Driven Applications with the Rayfin SDK (Preview)

<div align="center" markdown>

**Define Data Models in TypeScript; Fabric Generates APIs, Auth and Hosting**

![Category](https://img.shields.io/badge/Category-App_Development-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-Public_Preview-orange?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric Apps is built on the Rayfin SDK. Developers define data models with TypeScript decorators and Fabric Apps generates the database schema and GraphQL endpoints, handles authentication, hosts the frontend, and integrates with Fabric items. It suits internal tools, dashboards, data exploration front ends and AI or agent applications that need persistent state.

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Fabric Apps backend (data models, GraphQL, auth, static hosting, Rayfin CLI) | **Public preview** | [What are Fabric Apps?](https://learn.microsoft.com/fabric/apps/overview) | 2026-12-04 | The overview page itself carries no stage banner; the stage comes from the release tracker (Preview). Tenant setting **Fabric Apps** required; capacity or Pro workspace; Fabric SSO only after deployment |
| Functions, connectors (lakehouse, warehouse, SQL database in Fabric, semantic model) and file storage | **Public preview** | [Connect Fabric Apps to Fabric data](https://learn.microsoft.com/fabric/apps/connectors) | 2026-12-04 | Lakehouse is read-only through its SQL analytics endpoint; warehouse and SQL database support read and write; storage requires the Data service |
| Anonymous data access | **Public preview** | [Anonymous data access](https://learn.microsoft.com/fabric/apps/anonymous-data-access) | 2026-12-04 | Needs the **Anonymous data access** tenant setting (off by default) and an `anonymous` role in the data model |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability; check [region availability](https://learn.microsoft.com/fabric/admin/region-availability).

> 🧪 **Hands-on walkthrough:** [Apps and write-back](../tutorials/capability-refresh/data-movement/08-apps-writeback/README.md)

---

## ✅ Prerequisites and Permissions

- **Tenant setting:** a Fabric admin enables **Fabric Apps** (Admin portal > Tenant settings), for the whole org or security groups.
- **Licensing:** either a workspace on Fabric capacity (or trial), where app services consume capacity units, or a Power BI Pro workspace subject to the [Pro limits](https://learn.microsoft.com/fabric/apps/licensing).
- **Tooling:** Node and TypeScript; the Rayfin CLI is installed with `npm create @microsoft/rayfin@latest`.
- **Item permissions:** *Run and interact* to use the app, *Edit* to deploy (`rayfin up`) and change schema, *Reshare* (workspace admin) to share.

## ⚙️ How It Works

```mermaid
flowchart LR
    FE[Frontend + Rayfin client] --> API[Generated GraphQL APIs]
    FE --> FN[Server-side functions]
    API --> DB[(SQL database in Fabric)]
    FN --> EXT[External APIs and Fabric items]
    FE --> ST[OneLake-backed file storage]
    FE -. Fabric SSO .-> ID[Microsoft Entra ID]
```

`rayfin up` provisions or updates the services enabled in `rayfin.yml`: Data and GraphQL APIs, Functions, File storage, Authentication (Fabric SSO for deployed apps; email/password for local development) and Static hosting.

## 🛠️ Configuration Steps

Documented commands (see the [CLI reference](https://learn.microsoft.com/fabric/apps/cli-reference)):

| Step | Command or portal action |
|------|--------------------------|
| Scaffold | `npm create @microsoft/rayfin@latest` |
| Deploy | `npx rayfin up` |
| Apply schema changes | `npx rayfin up db apply` |

A minimal data model from the official overview:

```typescript
import { entity, role, text, boolean, date, uuid } from '@microsoft/rayfin-core';

@entity()
@role('authenticated', '*', {
  policy: (claims, item) => claims.sub.eq(item.user_id),
})
export class Todo {
  @uuid() id!: string;
  @text({ min: 1, max: 100 }) title!: string;
  @boolean() isCompleted!: boolean;
  @date() createdAt!: Date;
  @text({ max: 255 }) user_id!: string;
}
```

Anonymous access (only after the tenant setting is enabled), taken from the official article:

```typescript
@entity()
@role('anonymous', 'read')
export class Announcement {
  @uuid() id!: string;
  @text({ max: 200 }) title!: string;
  @text({ max: 4000 }) content!: string;
}
```

To remove public access, delete the `anonymous` role from each model and redeploy with `npx rayfin up`, or disable the tenant setting.

## 🔒 Security Caveats

Anyone who can reach the app URL can use the operations granted to the `anonymous` role. Do not expose personal, confidential, financial or internal data through it. Grant the narrowest operation (for example `create` only for a feedback form), limit fields with `include`/`exclude`, validate untrusted input and test that denied operations are rejected. Keep secrets out of frontend assets and repositories. External connections from functions use the app identity's permissions.

## ⚠️ Limitations

- Not suited to complex multi-step transactions or stored procedures.
- Other sign-in providers are not available after deployment (Fabric SSO only).
- A Fabric admin can block an app; the owner can still open it.
- Preview behavior can change before GA.

## 💰 Cost Considerations

Capacity-backed apps consume capacity units for app services; the Pro option has its own limits. See [Choose a licensing option for Fabric Apps](https://learn.microsoft.com/fabric/apps/licensing).

## 🔗 Related Documents

- [Translytical Task Flows](translytical-task-flows.md) -- write-back from reports
- [User Data Functions](user-data-functions.md) -- Fabric-native server-side functions
- [API for GraphQL](api-for-graphql.md) -- GraphQL over Fabric data
- [Fabric SQL Database](fabric-sql-database.md) -- the database behind the Data service
- [Database Hub](database-hub.md) -- operational signals can feed Rayfin experiences

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
