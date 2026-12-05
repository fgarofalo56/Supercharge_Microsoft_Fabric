---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Spark Compute, Runtime Channels and Client Drivers
type: feature
---
# ⚙️ Spark Compute and Drivers — Release Channels, NEE, Live Pools, High Concurrency and JDBC/ODBC/ADO.NET

<div align="center" markdown>

**Per-Capability Stage for Fabric Spark Runtime, Compute Pools and Client Drivers (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Data_Engineering-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric Data Engineering added many compute and connectivity capabilities in 2026, with mixed stages. This page records the **stage per capability** with its restrictions so that demos and sizing guidance cite the right level. It covers runtime release channels, the Native Execution Engine, scale-down and live pools, resource profiles, high concurrency (notebooks, Livy API, drivers), the JDBC, ODBC and ADO.NET drivers, and Spark job monitoring.

No benchmark claim is made here. Microsoft quotes TPC-DS results for the Native Execution Engine; those are vendor benchmarks on a specific cluster and are not reproduced or relied on. Measure your own workload.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability. Runtime context: **Runtime 2.0 (Spark 4.1) is the GA and default runtime; Runtime 1.3 (Spark 3.5) is in the end-of-support-announced stage.**

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **Runtime release channels** (default and early access) | **Public preview** (article: "This feature is in preview") | Early access does **not** use the starter pool: set `spark.fabric.pools.skipStarterPools=true` (custom pool only, slower session start); the channel is **immutable per session**; no extra cost | [Release channels (Preview)](https://learn.microsoft.com/fabric/data-engineering/release-channels) |
| **Native Execution Engine (NEE)** | **GA** (no preview marking on the overview; supports Runtime 1.3 and 2.0) | Unsupported operators fall back to the JVM; structured streaming and JSON/XML not accelerated; ANSI mode unsupported on Runtime 1.3 only; separate managed private endpoints needed for Blob and DFS | [Native execution engine](https://learn.microsoft.com/fabric/data-engineering/native-execution-engine-overview) |
| NEE **Python UDFs, Scala UDFs and complex types** | **GA** (What's new, July 2026) | Needs NEE enabled; deeply nested types can fall back; ANSI mode unsupported | [UDFs and complex types](https://learn.microsoft.com/fabric/data-engineering/native-execution-engine-udf-complex-types) |
| NEE **JSON acceleration** | **Public preview** per What's new. **Availability conflict:** the NEE overview still says JSON and XML are not accelerated | Treat as preview and verify behaviour before demoing; not demo-safe until the overview is updated | [What's new](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| **Efficient scale-down** (remote shuffle manager) | **Public preview** per What's new (the matrix records the article without a stage banner) | Needs NEE and Runtime 1.3+; remote shuffle store must be BlockBlobStorage with hierarchical namespace disabled; not with Azure Private Link | [Efficient scale-down](https://learn.microsoft.com/fabric/data-engineering/efficient-scaledown-remote-shuffle-manager) |
| **Custom live pools** | **GA** (What's new, Sept 2026); **preview for Runtime 2.0 workloads** (Runtime 2.0 article) | Notebook sessions only (interactive, scheduled, pipeline-triggered); **Spark job definitions not supported**; paid capacity (no trial); needs a custom Spark pool and a schedule; cannot be managed through environment public APIs or CI/CD; falls back to on-demand start (about 3 to 5 minutes) when all warm clusters are busy | [Custom live pools](https://learn.microsoft.com/fabric/data-engineering/custom-live-pools-overview) |
| **Delegated live pool management** (Members managing live pools) | **Public preview** per the [capability audit](../validation/fabric-capability-audit.md). **Conflict:** the live pools overview describes it as the existing *Customize compute configuration for items* workspace setting with no separate delegation setting and no preview label | A workspace admin must enable the setting; Members cannot create custom Spark pools | [Custom live pools: access control](https://learn.microsoft.com/fabric/data-engineering/custom-live-pools-overview#access-control) |
| **Resource profiles** | **Public preview** per What's new (overview carries no stage banner) | Profiles: `readHeavyForPBI`, `readHeavyForSpark`, `writeHeavy` (default for new workspaces) and custom; set `spark.fabric.resourceProfile`; runtime setting wins over environment. New workspaces default to `writeHeavy` (V-Order off), which affects Direct Lake assumptions | [Resource profiles](https://learn.microsoft.com/fabric/data-engineering/resource-profiles-overview) |
| **High concurrency in notebooks** | **GA** (no preview banner) | Sharing only within one user, workspace, default lakehouse and compute configuration; default 5 notebooks per session (configurable 2 to 50 with `spark.highConcurrency.max`); only the initiating notebook is billed | [High concurrency overview](https://learn.microsoft.com/fabric/data-engineering/high-concurrency-overview) |
| **High concurrency in the Livy API** | **GA** (September 2026) | Each HC session maps to an isolated Spark REPL; acquisition is not idempotent; `sessionTag` packs sessions | [High concurrency in the Livy API](https://learn.microsoft.com/fabric/data-engineering/high-concurrency-livy) |
| **JDBC and ODBC drivers, high-concurrency mode** | **GA** for HC mode (What's new, Sept 2026) | JDBC driver 1.1.0 or later for HC; no JDBC transactions; forward-only read-only result sets; Java 11, 17 or 21; opt in with `hcEnabled=true` | [JDBC driver](https://learn.microsoft.com/fabric/data-engineering/spark-jdbc-driver) |
| **Microsoft ODBC driver** (base driver) | **Public preview** (What's new preview table) | Built on the Livy APIs; Entra ID auth flows | [ODBC driver](https://learn.microsoft.com/fabric/data-engineering/spark-odbc-driver) |
| **Microsoft ADO.NET driver** (base driver) | **Public preview**; HC mode GA (Sept 2026) | .NET 8 or later; Entra ID auth | [ADO.NET driver](https://learn.microsoft.com/fabric/data-engineering/spark-adonet-driver) |
| **Job Insight library** | **Public preview** | Notebook library for Spark job diagnostics | [Job Insight library](https://learn.microsoft.com/fabric/data-engineering/job-insight-library) |
| **Spark job monitoring** (concurrency and monitoring views) | **GA** (What's new, July 2026) | Feature article not retrieved in the matrix | [What's new](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| **Load OneLake data in Excel** (modern Get Data) | **Public preview** (What's new preview table; the Learn articles are silent on stage) | Excel for Windows | [What's new](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| **Environment library publish modes** (Full, Quick) | **GA** | Quick is notebooks only; the connection option "Allow Code-First Artifacts like Notebooks to access this connection" is labelled **(Preview)** | [Manage libraries in environments](https://learn.microsoft.com/fabric/data-engineering/environment-manage-library) |

!!! warning "Sovereign clouds"
    Commercial documentation does not establish that any capability above is available in GCC, GCC High or FedRAMP boundaries. The GCC High article lists notebooks, Spark job definitions, environments and lakehouse-with-schema but not these newer compute features. See [Fabric for US Government](fabric-us-government.md).

## 🔐 Prerequisites and permissions

- A Fabric capacity (F SKU). Custom live pools exclude trial capacities.
- Workspace Admin to create custom Spark pools and enable the *Customize compute configuration for items* setting; Member to manage live pool configurations once enabled.
- Microsoft Entra ID credentials for the drivers; Workspace and Lakehouse GUIDs for the JDBC connection.

## 🧠 How it works

```mermaid
flowchart LR
    ENV[Environment: runtime, libraries, NEE toggle] --> POOL[Custom Spark pool]
    POOL --> LIVE[Custom live pool - warm clusters on a schedule]
    LIVE --> NB[Notebook sessions]
    ENV --> CH{Release channel}
    CH -->|default| STD[Starter or custom pool]
    CH -->|earlyAccess| POOL
    DRV[JDBC / ODBC / ADO.NET / Livy HC] --> HC[Shared HC Livy session]
```

## ⚙️ Configuration steps

**Enable NEE at environment level (portal):** open the environment, **Spark compute > Acceleration**, check **Enable native execution engine**, then **Save and Publish**. Per notebook or Spark job definition, start with `%%configure { "conf": { "spark.native.enabled": "true" } }`. Verify offload in the Spark UI (node names ending in `Transformer`, `NativeFileScan` or `VeloxColumnarToRowExec`) or with `df.explain()`.

**Early access channel:**

```properties
spark.fabric.pools.skipStarterPools=true
spark.computeConf.runtime.releaseChannel=earlyAccess
# revert with: spark.computeConf.runtime.releaseChannel=default
```

Set these in an environment's Spark properties for a test workspace and start a new session to apply them. Source: [release channels](https://learn.microsoft.com/fabric/data-engineering/release-channels).

**JDBC high-concurrency connection:**

```text
jdbc:fabricspark://api.fabric.microsoft.com;FabricWorkspaceID=<workspace-id>;FabricLakehouseID=<lakehouse-id>;AuthFlow=2;hcEnabled=true;sessionTag=orders_etl
```

Source: [JDBC driver](https://learn.microsoft.com/fabric/data-engineering/spark-jdbc-driver). HC mode does not guarantee reuse of an existing session; use consistent `sessionTag` and Spark configuration across connections that should share capacity.

**Custom live pool:** configure in the portal (a pool needs an attached environment, a schedule and a maximum cluster count); there is no API. Use Full-mode libraries for approximately 5-second session starts after hydration.

## ⚠️ Limitations

- Live pools cannot serve Spark job definitions; plan a separate path for batch jobs.
- Early access sessions start slower because they require a custom pool.
- NEE does not accelerate structured streaming; the NEE overview and the What's new JSON-acceleration entry disagree.
- Quick-mode libraries are not available to Spark job definitions.

## 💰 Cost considerations

Custom live pools bill only while clusters are allocated within the schedule window. Early access has no extra cost. NEE adds no separate meter ("without more costs" per the runtime article), but actual CU use depends on the workload. In high concurrency, only the initiating notebook is billed.

## 🧪 Hands-on walkthrough

[Spark runtime, compute and performance walkthrough](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md) (created by a later lane; the link resolves once it exists). Any session-start measurement there must be measured with and without a pool, not quoted from this page.

## 🔗 Related pages

- [Notebook Resources and Environments](notebook-resources-environments.md)
- [Spark Environments and Job Definitions](spark-environments-job-definitions.md)
- [Spark Job Definitions Deep Dive](spark-job-definitions-deep-dive.md)
- [Notebook agentic tooling](notebook-agentic-tooling.md)
- [Lakehouse schemas, transformations and maintenance](lakehouse-schemas-transformations-maintenance.md)
