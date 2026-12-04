---
hero: assets/heroes/healthcare.svg
hero_alt: Cemetery operations analytics over a synthetic national cemetery network
type: feature
---
# Cemetery Operations (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Every cemetery in this demo is invented: names are assembled from syllable lists and end in "National Cemetery" purely as a naming style, states and coordinates are random draws inside rough state bounding boxes, and no real cemetery, decedent, family, or staff member is represented. Nothing here describes real interments, real scheduling performance, or real grounds conditions.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in, then deploy the Fabric workspace "VA - Memorial" (lakehouses, notebooks, model, report, agent)
    az login
    python -m scripts.demo_deploy deploy va-cemetery-operations
    python -m scripts.demo_deploy validate va-cemetery-operations

    # 2. Optional: run the whole medallion locally in Docker, no Azure calls
    FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run va-cemetery-operations --rerun

    # 3. Generate the parquet files on their own (deterministic per seed)
    python data_generation/generate.py --dataset va_cemetery --output temp/va-mission-showcase/cemetery --format parquet
    ```
    **Then** open the Direct Lake report and the Data Agent in the `VA - Memorial` workspace. No keys or connection strings are used anywhere; deployment authenticates with the signed-in Entra identity.

## Executive Summary

A national cemetery network runs on a handful of operational promises: a family that requests a burial should get a date quickly, a marker should be on the grave within a reasonable time after the service, the grounds should look cared for, and the network should know years in advance which sites will run out of space. Each promise produces data, and each is usually tracked in a different place. This showcase pulls the four streams together in one Microsoft Fabric lakehouse and shows how a small medallion pipeline, a Direct Lake semantic model, a Power BI report, and a Fabric Data Agent turn them into one operational picture.

The data is a seeded simulation of roughly 150 invented national cemeteries, 12,000 interments across fiscal years 2024 through 2026, about 10,600 headstone and marker orders, and 1,800 quarterly grounds audits. The generator plants a story an audience can find in ten minutes: a handful of the busiest sites schedule slowly, ten sites sit on a marker backlog, a mid-FY25 supply surge slows markers everywhere, cremation and columbarium keep gaining share, and a dozen cemeteries are within a few years of closing to new interments.

What the audience sees in a ten-minute walkthrough:

1. A KPI row: **Interments**, **Avg Scheduling Lead Days**, **% Markers Set Within 60 Days**, and **Avg Grounds Score**.
2. Interments by month and type, with the casketed share visibly shrinking.
3. A marker-timeliness view where the backlog sites and the FY25 surge stand out.
4. A grounds scorecard that ranks cemeteries and shows height/alignment against cleanliness.
5. A capacity table sorted by years to closure, which is the planning conversation.
6. A Data Agent answering "Which cemeteries are closest to running out of space?" with SQL the audience can read.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Memorial affairs, cemetery operations |
| **Workspace** | `VA - Memorial` |
| **Dataset key** | `va_cemetery` (150 cemeteries, 12,000 interments by default) |
| **Fabric items** | 3 notebooks (NN 70), 4 gold tables, Direct Lake model, report, Data Agent |
| **Azure dependency** | None beyond Fabric; the generator runs fully offline |
| **Auth** | Microsoft Entra ID only; no keys or connection strings |

---

## Business Context

Cemetery operations are a service business with a long tail of small obligations. A scheduler balances family preferences, committal service slots, grave-opening crews, and honor-guard availability. A grounds crew keeps thousands of markers upright, aligned, and clean through freeze-thaw cycles and mowing seasons. A planning office watches remaining capacity and decides when to acquire land, build columbaria, or convert sections. Each of these roles asks a different question of the data:

- **Scheduling.** How many days pass between a burial request and the interment, by site and by interment type? Where is lead time drifting up? A memorial wall inscription involves more coordination than a casketed burial, and the busiest sites queue longer.
- **Markers.** What fraction of headstones and markers are set within a target window after the order? How many are still pending? Which sites are the outliers, and did anything change across the year?
- **Grounds.** Are height and alignment and cleanliness holding steady? Which sites need attention, and does a seasonal dip show up?
- **Capacity.** How many plots remain, at the current pace, and how many years until a site closes to new interments? Cremation and columbarium shift the answer because they use space differently from casketed burials.

Because these questions share a key (the cemetery) and a calendar (the federal fiscal year), they fit naturally in one star-like gold layer. The demo's point is that a modest amount of structure, applied consistently, makes all four answerable by a report and by a conversational agent.

---

## Architecture

```mermaid
flowchart LR
    G[Seeded generator<br/>cemetery_ops.py] -->|parquet| B[(lh_bronze<br/>cemeteries, interments,<br/>marker_orders, grounds_audits)]
    B --> S[(lh_silver<br/>typed, deduped,<br/>fiscal period, timeliness flags)]
    S --> GL[(lh_gold<br/>interment_kpis, marker_timeliness,<br/>grounds_scorecard, capacity)]
    GL --> M[Direct Lake semantic model<br/>4 measures]
    M --> R[Power BI report]
    GL --> A[Fabric Data Agent]
```

### Component Roles

| Component | Role |
|-----------|------|
| `data_generation/generators/va/cemetery_ops.py` | Builds the four bronze tables deterministically from a seed; never writes files itself |
| Notebooks `70_va_cemetery*` | Bronze landing, Silver cleansing and fiscal derivation, Gold KPIs |
| `scripts/demo_deploy/usecases/va-cemetery-operations.yaml` | Declares uploads, notebooks, gold tables, measures, visual hints, and agent few-shots |
| Direct Lake model | Four measures over the gold tables |
| Data Agent | Answers questions over the gold tables with lakehouse SQL few-shots |

---

## Synthetic Data Model

Everything is invented from syllable lists and numpy random streams seeded per table. Dates are pinned to FY24 through FY26 (October 2023 through September 2026) and never use the current clock, so a given seed always produces identical files.

### `bronze_va_cemetery_cemeteries`

One row per cemetery.

| Column | Notes |
|--------|-------|
| `cemetery_id`, `cemetery_name` | `C001`..`C150`; invented "<place> National Cemetery" names, unique |
| `state`, `latitude`, `longitude` | Random state; coordinates inside a coarse bounding box for that state |
| `annual_interment_pace` | Log-normal, a few very busy sites and many small ones |
| `plots_remaining`, `total_plots` | Remaining is pace times years left; twelve sites get only one to five years left |
| `years_to_closure` | `plots_remaining / annual_interment_pace`, rounded to a tenth |
| `is_busy_site` | True for the fifteen busiest cemeteries (they schedule more slowly) |

### `bronze_va_cemetery_interments`

One row per interment, drawn with weights proportional to each cemetery's pace.

| Column | Notes |
|--------|-------|
| `interment_id`, `cemetery_id` | `INT-000001`.. and a foreign key to the cemetery |
| `request_date`, `interment_date` | Request inside the window; interment a few days later |
| `interment_type` | Casketed, Cremated, Columbarium, or Memorial Wall; the casketed share falls from about 42 percent toward 32 percent over three years |
| `scheduling_lead_days` | Log-normal around a week; busy sites add three to eight days, memorial wall adds two to nine |
| `service_branch`, `service_era` | From the shared synthetic dimensions |

### `bronze_va_cemetery_marker_orders`

About 88 percent of interments produce a marker order. Columbarium interments get a niche cover and memorial wall interments get an inscription; the others get flat granite, flat bronze, or an upright marble marker.

| Column | Notes |
|--------|-------|
| `order_date` | Zero to ten days after the interment |
| `set_date`, `days_to_set` | Gamma distributed, mean about 42 days; ten backlog sites add a second long tail; orders placed January through June 2025 take extra time |
| `order_status` | `Set`, or `Pending` when the set date would fall after the end of FY26 (set date and days are null) |

### `bronze_va_cemetery_grounds_audits`

One audit per cemetery per fiscal quarter, twelve in all. `height_alignment_score` and `cleanliness_score` are synthetic 0-100 values; busy sites score lower, the winter quarter dips on cleanliness, and scores drift up slightly over time.

---

## Implementation in Fabric

### Step 1: Generate

```bash
python data_generation/generate.py --dataset va_cemetery --records 12000 \
    --output temp/va-mission-showcase/cemetery --format parquet
```

The generator module follows the shared VA contract: `KEY`, `STEMS`, `DEFAULT_COUNT`, and a `build(output_dir, seed, records)` function that returns a dictionary of data frames. `records` is the number of interments; the cemetery count is fixed at 150.

### Step 2: Medallion notebooks (NN 70)

| Layer | Notebook | What it does |
|-------|----------|--------------|
| Bronze | `70_va_cemetery.py` | Lands the four parquet files with enforced schemas and lineage columns |
| Silver | `70_va_cemetery_cleansed.py` | Deduplicates on each natural key, parses dates, derives fiscal year, quarter, and interment month, recomputes lead days from the dates, and adds `set_within_60` and `overall_score` |
| Gold | `70_va_cemetery_kpis.py` | Writes four gold tables, each row labelled `data_label = 'SYNTHETIC'` |

All writes are full overwrites with `overwriteSchema`, so reruns are idempotent. The silver and gold notebooks finish with an `optimize_table` helper that Z-orders only on non-partition columns and never fails the pipeline.

| Gold table | Grain | Key columns |
|------------|-------|-------------|
| `gold_va_cemetery_interment_kpis` | Cemetery x month x interment type | `interments`, `sum_lead_days`, `avg_lead_days`, `fiscal_year`, `fiscal_quarter` |
| `gold_va_cemetery_marker_timeliness` | Cemetery x fiscal quarter | `orders`, `orders_set`, `set_within_60`, `pending_orders`, `avg_days_to_set` |
| `gold_va_cemetery_grounds_scorecard` | One row per quarterly audit | `height_alignment_score`, `cleanliness_score`, `overall_score`, `score_band` |
| `gold_va_cemetery_capacity` | One row per cemetery | `plots_remaining`, `annual_interment_pace`, `years_to_closure`, `closure_band` |

Average lead time is stored as a numerator and denominator (`sum_lead_days` and `interments`) so that the measure stays correct at any level of aggregation. A plain average of per-row averages would overweight small cells.

### Step 3: Model, report, and agent

The manifest defines four DAX measures:

| Measure | Definition |
|---------|-----------|
| **Interments** | `SUM(interments)` |
| **Avg Scheduling Lead Days** | `SUM(sum_lead_days) / SUM(interments)` |
| **% Markers Set Within 60 Days** | `SUM(set_within_60) / SUM(orders_set)`; pending orders are excluded so the figure is not distorted by orders that have not yet had time to complete |
| **Avg Grounds Score** | `AVERAGE(overall_score)` over audits |

The deployment binds them to the gold tables in a Direct Lake model, builds a report whose lead visual is interments by type, and publishes a Data Agent over the same tables. A DAX smoke query confirms the measures return a row after refresh.

---

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Casketed burials still lead: 4,403 of 12,000 interments" | KPI row (Total Interments, Avg Scheduling Lead Days, % Markers Set Within 60 Days, Avg Grounds Score); area of interments by month and type; donut of the interment mix; filled map of interments by state; bar of the ten busiest cemeteries | The mix of burial types and where volume lands |
| Service | Gauge of markers set within 60 days; column of marker timeliness by fiscal year and quarter; scatter of days to set a marker against on-time share by cemetery; column of grounds audit score by fiscal year and quarter; decomposition tree of interment volume by type, state and cemetery | Marker timeliness and grounds condition |
| Capacity | KPI row (Plots Remaining, Avg Years to Closure, Annual Interment Pace, Cemeteries); map of plots remaining by state; donut of cemeteries by closure band; closure band and state slicers; capacity table with data bars on Plots Remaining and color scale on years to closure | Which cemeteries approach closure first |

Scheduling lead time varies little between cemeteries (about 11.6 to 11.9 days at the top), so the story leads with the interment mix rather than lead time.

---

## Data Agent Sample Questions

The agent's instructions carry the synthetic-data disclaimer and few-shot lakehouse SQL for these questions:

- How many interments were there by type?
- Which cemeteries have the longest average burial scheduling lead time?
- What percent of markers were set within 60 days, by fiscal year?
- Which cemeteries are closest to running out of space?
- Which cemeteries have the lowest grounds condition scores?

Follow-ups that work well: "How many markers are still pending at the cemeteries with the lowest timeliness?", "Show the casketed share by fiscal year", and "Which closure band has the most cemeteries?". The agent is told to prefer aggregates, to express timeliness as percentages, and never to present the numbers as real.

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Show the warning banner and say plainly that every cemetery and number is invented.
2. **KPI row (1 min).** Read the four cards; explain that the 60-day marker target is a demo parameter.
3. **Interments (2 min).** Show the monthly trend and the type mix.
4. **Scheduling and markers (3 min).** Rank cemeteries by lead time; switch to marker timeliness and find the FY25 dip and the backlog sites.
5. **Grounds and capacity (2 min).** Open the scorecard, then sort capacity by years to closure.
6. **Ask the agent (1 min).** Ask which cemeteries are closest to running out of space and read the generated SQL.

---

## Cost and Operations Notes

- The demo uses only Fabric capacity. The medallion is small: roughly 25,000 rows across all bronze tables.
- `local-run` executes the three notebooks against a local Spark in Docker, so the pipeline can be rehearsed without a capacity.
- Regenerating with a different seed produces a different story in detail but the same structure; keep the default seed for a rehearsed demo.
- The `temp/va-mission-showcase/` folder is gitignored; do not commit generated files.

---

## Program Background (Public Sources)

This section gives general context only. It is not data in this demo and makes no claims about the performance of any real organization.

The U.S. Department of Veterans Affairs publicly describes a National Cemetery Administration that maintains national cemeteries across the United States and its territories, provides headstones, markers, and medallions for eligible Veterans, and administers programs such as State and Tribal Veterans cemetery grants. VA publishes eligibility information, a public cemetery locator, and annual reporting that includes the number of interments and the status of national cemetery capacity. Public oversight reporting has discussed topics such as burial-space planning, marker order processing, and grounds maintenance. Readers who want program facts should consult those official sources and not infer anything from this synthetic demo.

Public Microsoft documentation describes Fabric lakehouses, Direct Lake semantic models, and Fabric Data Agents.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the other VA use cases
- [Data Agents](../../features/data-agents.md): publishing and configuring a Fabric Data Agent
- [Direct Lake](../../features/direct-lake.md): the connectivity mode used by the model
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, gold conventions
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
