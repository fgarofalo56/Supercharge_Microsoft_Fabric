---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Data Factory Pipeline Orchestration Enhancements
type: feature
---
# 🔀 Data Factory Pipeline Orchestration — Retries, Run Conditions, Schedules and New Activities

<div align="center" markdown>

**Retry Backoff, Conditional Retries, Run Conditions, Interval Schedules and Fabric, Business and Lakehouse Activities**

![Category](https://img.shields.io/badge/Category-Data_Factory-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-Mixed_GA_and_Preview-yellow?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric Data Factory pipelines gained a set of orchestration capabilities that this page tracks per capability, because their stages differ. See also [Approval Activity](pipeline-approval-activity.md) and [Apache Airflow Job](apache-airflow-job.md) for the other orchestration options.

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Retry backoff (Increasing Delay interval type) | **GA** | [Activity retries](https://learn.microsoft.com/fabric/data-factory/activity-retries) | 2026-12-04 | Retry count 1 to 1000; fixed or exponential back-off with random interval; intervals must be static integers; unrelated to capacity surge protection |
| Conditional activity retries (retry conditions) | **Public preview** | [Activity retries](https://learn.microsoft.com/fabric/data-factory/activity-retries) | 2026-12-04 | Copy data, Notebook, Dataflow and Stored procedure activities; match on error code, message or failure type; retry interval runs before the condition is evaluated |
| Pipeline run conditions (level dependencies) | **Public preview** | [Pipeline run conditions](https://learn.microsoft.com/fabric/data-factory/pipeline-run-conditions) | 2026-12-04 | Add dependency criteria (upstream pipeline runs, required data, covered time windows); do not replace schedules or event triggers. From the matrix evidence; detail article not re-fetched in this pass |
| Interval-based schedule | **Public preview** | [Pipeline runs](https://learn.microsoft.com/fabric/data-factory/pipeline-runs) | 2026-12-04 | Window start/end trigger parameters; time-slice monitoring and backfill not yet available; cannot enable, disable or edit once created; up to 20 schedules per pipeline |
| Invoke SSIS package activity | **Public preview** | [Invoke SSIS package activity](https://learn.microsoft.com/fabric/data-factory/invoke-ssis-package-activity) | 2026-12-04 | Requires SSIS package hosting; see Tutorial 45 for SSIS context |
| Copy activity adaptive performance tuning | **Public preview** | [Copy activity](https://learn.microsoft.com/fabric/data-factory/copy-data-activity) | 2026-12-04 | JSON property `adaptivePerformanceTuning` under Copy activity Settings |
| Connection recency and SharePoint site picker | **Public preview** | [Data source management](https://learn.microsoft.com/fabric/data-factory/data-source-management) | 2026-12-04 | Small connection-experience enhancements |
| Business actions activity | **Public preview** | [Business actions activity](https://learn.microsoft.com/fabric/data-factory/business-actions-activity) | 2026-12-04 | Prioritized subset of Logic Apps connectors only; uses the Fabric connection framework; waits for completion by polling |
| Fabric actions activity | **Public preview** | [Fabric actions activity](https://learn.microsoft.com/fabric/data-factory/fabric-actions-activity) | 2026-12-04 | One operation per activity; runs as the Fabric connection's identity; base URL `https://api.fabric.microsoft.com`; operations marked preview or beta in the REST reference can change |
| Lakehouse maintenance and refresh SQL endpoint activities | **GA** (stage inferred) | [Lakehouse maintenance activity](https://learn.microsoft.com/fabric/data-factory/lakehouse-maintenance-activity) | 2026-12-04 | Neither article has a stage banner. Optimize and Vacuum only; not supported for schema-enabled lakehouses or Private Link workspaces; the refresh activity can fail on lock contention |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability for these activities.

> 🧪 **Hands-on walkthrough:** [Pipelines, orchestration and gateways](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md)

---

## ✅ Prerequisites and Permissions

- A Fabric workspace with a pipeline (Contributor or higher to author).
- Connections for the services an activity calls. The Fabric actions activity acts as the identity on its Fabric connection, so scope that identity narrowly.
- Preview features may need tenant or workspace enablement; follow each article.

## ⚙️ How It Works

```mermaid
flowchart LR
    T[Schedule / interval / event trigger] --> RC{Run conditions met?}
    RC -->|yes| ACT[Activity]
    ACT -->|failure| RT{Retry condition match?}
    RT -->|yes, after interval| ACT
    RT -->|no| FAIL[Mark failed, run failure path]
    ACT -->|success| NEXT[Next activity]
```

## 🛠️ Configuration Steps (portal)

**Retries with backoff:** select the activity, open **General**, tick **Enable retries**, set **Retry** (1 to 1000), choose **Retry interval type** = **Fixed** (default, 30 s) or **Increasing Delay** (start 30 s, **Max retry interval** default 3600 s). With Increasing Delay the wait before each attempt is a random value from a range that doubles each retry up to the maximum.

**Conditional retries (preview):** in **Retry conditions (preview)** add a row, choose Field (Error message, Failure type or Error code), an Operator such as **Contains** and a Value. For example, `Error code` Contains `429` retries only rate-limit errors. Combine rows with And/Or.

**Interval schedule (preview):** in pipeline schedule settings choose the interval-based option; the schedule exposes window start and end as trigger parameters. Plan for the fixed schedule, since it cannot be edited after creation.

**Copy activity adaptive tuning (preview):** in the Copy activity **Settings** tab enable **Adaptive performance tuning (Preview)**, which maps to the JSON property `adaptivePerformanceTuning`. Other documented performance properties include `dataIntegrationUnits` and `parallelCopies`.

**New activities:** add **Business actions**, **Fabric actions**, **Lakehouse maintenance** or **Invoke SSIS package** from the activity picker and follow each article for settings; this page does not reproduce undocumented parameters.

## ⚠️ Limitations

- Retry intervals cannot use dynamic expressions.
- Several capabilities are preview; do not build production dependencies on them without a fallback.
- Lakehouse maintenance is unavailable for schema-enabled lakehouses and Private Link workspaces.
- Interval schedules: no backfill or time-slice monitoring yet.

## 💰 Cost Considerations

Activity runs and Copy data movement consume Fabric capacity through Data Factory pricing; retries repeat that consumption, so keep retry counts and conditions tight. Lakehouse maintenance (Optimize, Vacuum) runs on capacity too. See [Capacity Planning](../best-practices/capacity-planning-cost-optimization.md).

## 🔗 Related Documents

- [Pipeline Approval Activity](pipeline-approval-activity.md) -- human approval step
- [Apache Airflow Job](apache-airflow-job.md) -- code-first orchestration
- [Copy Job](copy-job-cdc.md) -- Copy job activity inside pipelines
- [Dataflow Gen2 Migration and Upgrade](dataflow-gen2-migration-and-upgrade.md) -- MDF transforms run from a pipeline Dataflow activity
- [Gateway PowerShell Automation](gateway-powershell-automation.md) -- gateways for on-premises sources
- [Pipelines tutorial](../tutorials/06-data-pipelines/README.md) -- foundational pipelines

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
