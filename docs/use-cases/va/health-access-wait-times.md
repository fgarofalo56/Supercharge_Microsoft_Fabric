---
hero: assets/heroes/healthcare.svg
hero_alt: Access and wait-time analytics for a federal health system
type: feature
---
# Health Access: Access and Wait Times (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities, networks, appointments, and wait times are invented, and nothing in this demo should be read as a statement about access to care at any real facility. The access standard used here is a synthetic demo threshold.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-health-access-wait-times

    # 3. Deploy to the shared "VA - Health Access" workspace and validate
    python -m scripts.demo_deploy deploy va-health-access-wait-times
    python -m scripts.demo_deploy validate va-health-access-wait-times
    ```
    **Creates:** workspace `VA - Health Access` (shared with the [Community Care](community-care.md) demo), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 65), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_access_wait_kpis`, `gold_va_access_facility_map` and `gold_va_access_network_summary`, a report with a facility map, and a published Data Agent.

## Executive Summary

Large integrated health systems are judged, by their patients and by their overseers, on one deceptively simple question: how long does it take to get an appointment? The answer is never a single number. It differs by clinic type, by whether the patient is new or established, by facility, by season, and by the direction of travel over the last two years. Leaders need a view that rolls up from a national picture to a single clinic without losing the story on the way, and that picture has to be defensible, which means every figure must trace back to appointment-level records.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 60,000 appointments (the generator scales to 500,000) across roughly 170 fictional facilities in 18 fictional networks span three federal fiscal years, FY24 through FY26. Each appointment carries a clinic type (primary care, mental health, specialty care), a patient type (new or established), the days waited, and the synthetic standard that applies (20 days for primary care and mental health, 28 days for specialty care). A medallion pipeline turns those records into three gold tables that power a Direct Lake semantic model, a Power BI report with an Azure Maps facility map, and a Fabric Data Agent that answers plain-language questions.

The data is shaped to tell a story you can find in a ten-minute walkthrough:

1. **A network-wide improvement.** The share of appointments within the standard climbs steadily from FY24 to FY26.
2. **Seasonality.** Demand and waits rise in winter, and mental health surges in January and February.
3. **A handful of struggling facilities.** Nine facilities run at roughly twice their peers' waits and drift the wrong way, so they glow red on the map.
4. **New versus established.** New patients wait roughly twice as long as established patients everywhere.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Health access and wait times (synthetic) |
| **Facilities** | About 170 fictional facilities in 18 fictional networks, with real-looking US state coordinates |
| **Appointments** | 60,000 in the deploy manifest; 120,000 by default; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Standard** | 20 days (primary care, mental health), 28 days (specialty care); synthetic |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI with Azure Maps, Data Agent |
| **Notebook number** | 65 (bronze, silver, gold) |

---

## Business Context

Appointment timeliness is a headline operating metric for any health system with a published access goal. Three things make it hard to manage well.

**The metric hides its own denominators.** An average wait of 18 days can come from a facility where everyone waits 18 days or from one where most patients wait 5 and a few wait 90. A share-within-standard figure complements the average because it answers the question patients actually ask: will I be seen in time? The model therefore carries counts, not just averages, so that any rollup recomputes the ratio correctly instead of averaging averages.

**Context changes the right comparison.** A primary care visit and a specialty procedure are not comparable, and neither are a first visit and a follow-up. Splitting by clinic type and patient type is the minimum for a fair comparison. The standard differs by clinic type in this demo, which is why `within_standard` is computed from the standard attached to each appointment rather than from a single global threshold.

**Place matters.** A list of 170 facilities hides the fact that the struggling ones may cluster in a region, a network, or a set of states. A map, backed by real coordinates in the gold layer, makes the pattern visible at once and lets a leader click into the facility behind a red dot.

Three questions this demo answers:

- **Where are patients waiting longest, and is it improving?** Facility, clinic type, and monthly trend.
- **Who is meeting the standard?** Percent within standard by network and by clinic type.
- **Which facilities need attention now?** A trailing three-month flag, `is_struggling`, on the facility map table.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_access_wait] --> F[Files/output/va_access<br/>parquet]
    F --> B[Bronze<br/>facilities + appointments]
    B --> S[Silver<br/>typed, deduplicated,<br/>within_standard recomputed]
    S --> K[gold_va_access_wait_kpis<br/>facility x month x clinic]
    S --> M[gold_va_access_facility_map<br/>one row per facility]
    S --> N[gold_va_access_network_summary<br/>network x month]
    K --> D[Direct Lake semantic model]
    M --> D
    N --> D
    D --> R[Power BI report<br/>+ Azure Maps]
    K --> A[Data Agent]
    M --> A
    N --> A
```

The pipeline follows the standard medallion pattern described in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). Everything runs from one lakehouse trio and one generator; there are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_access_facilities` | Bronze | Facility | `facility_id`, `facility_name`, `facility_type`, `network_id`, `state`, `latitude`, `longitude` |
| `bronze_va_access_appointments` | Bronze | Appointment | `appointment_id`, `facility_id`, `appointment_date`, `clinic_type`, `patient_type`, `wait_days`, `standard_days`, `within_standard` |
| `silver_va_access_facilities` | Silver | Facility | trimmed names, validated coordinates |
| `silver_va_access_appointments` | Silver | Appointment | `appointment_month`, recomputed `within_standard` |
| `gold_va_access_wait_kpis` | Gold | Facility x month x clinic type | counts, wait-day totals, averages, `pct_within_standard`, name, state, coordinates |
| `gold_va_access_facility_map` | Gold | Facility | trailing three-month KPIs, `latitude`, `longitude`, `is_struggling` |
| `gold_va_access_network_summary` | Gold | Network x month | counts, averages, `facilities_reporting` |

Every gold row carries `data_label = 'SYNTHETIC'`. Facility names are assembled from syllable lists and never from a real facility list, and the coordinates fall inside rough state bounding boxes, so a dot can land in open country; that is intentional and harmless.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_access_wait`. It is deterministic for a seed, writes no files itself, and pins every date to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_access_wait --count 60000 --output ./output
```

The manifest uploads both parquet files to `Files/output/va_access/` in `lh_bronze`. The generator shapes the story through a few explicit levers: a lognormal facility multiplier, nine facilities multiplied by roughly 1.9 to 2.6 with an upward drift, a 20 percent network-wide improvement across the window, a winter cosine for demand and wait, and a mental health bump in January and February.

### 2. Bronze: enforce the schema

Notebook `65_va_access_wait_times.py` reads each parquet file with its physical types, casts to a declared schema, stamps lineage columns, and writes Delta with overwrite and `overwriteSchema`, so reruns are idempotent.

### 3. Silver: type, validate, derive

Notebook `65_va_access_wait_times_cleansed.py` deduplicates on `appointment_id`, parses the date, derives `appointment_month`, rejects negative waits, and recomputes `within_standard` as `wait_days <= standard_days`. Recomputing in silver means a corrupt flag upstream cannot leak into a KPI.

### 4. Gold: additive KPIs

Notebook `65_va_access_wait_times_kpis.py` aggregates additive counters first and derives ratios second:

```python
def agg_exprs():
    new = col("patient_type") == "New"
    est = col("patient_type") == "Established"
    return [
        F.count("*").alias("appointments"),
        F.sum(F.when(new, 1).otherwise(0)).alias("appointments_new"),
        F.sum(F.when(new, col("wait_days")).otherwise(0)).alias("total_wait_days_new"),
        F.sum(F.when(col("within_standard"), 1).otherwise(0)).alias("within_standard_count"),
        # ... established counters likewise
    ]
```

The map table filters to the trailing three months and joins back to the facility dimension with a left join so facilities with no recent appointments still appear (with zero counts). `is_struggling` is true when a facility has at least 10 recent appointments and fewer than 65 percent of them meet the standard.

### 5. Semantic model and measures

The Direct Lake model binds the three gold tables and relates `gold_va_access_wait_kpis[facility_id]` to `gold_va_access_facility_map[facility_id]`. Measures divide additive columns, never average pre-computed ratios:

| Measure | Definition |
|---------|------------|
| Avg Wait Days (New) | `DIVIDE(SUM(total_wait_days_new), SUM(appointments_new))` |
| Avg Wait Days (Established) | `DIVIDE(SUM(total_wait_days_established), SUM(appointments_established))` |
| % Within Standard | `DIVIDE(SUM(within_standard_count), SUM(appointments))` |
| Appointments | `SUM(appointments)` |

Because the numerators and denominators are additive, a network rollup, a state rollup, and a single facility all produce correct ratios from the same measure.

### 6. Verify

```sql
SELECT clinic_type,
       SUM(within_standard_count) * 1.0 / SUM(appointments) AS pct_within_standard
FROM gold_va_access_wait_kpis
GROUP BY clinic_type;
```

The `dax_smoke` check in the manifest evaluates all four measures at once after the model refreshes and must return a row.

---

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Specialty care has the longest new-patient waits at 26.5 days" | KPI row (Avg Wait Days new and established, % Within Standard, Total Appointments); line of new and established waits by month; filled map of % Within Standard by state; bar of new-patient wait by clinic type; bar of the ten facilities with the longest new-patient waits | Headline, trend and where waits are worst |
| Why: "Facility outliers: long waits and a low share within standard" | Scatter of wait against share within standard by facility (size appointments, color facility type); key influencers on the `is_struggling` flag; decomposition tree of new-patient waits by network, clinic type and facility type; small-multiple lines of % Within Standard by clinic type | What separates struggling facilities from the rest |
| Worklist | Network, facility type and state slicers; facility table with data bars on Total Appointments and color scale on % Within Standard; matrix of network by clinic type; bar of struggling facilities by state | Who needs help first |

The report maps at state level (filled map); facility latitude and longitude remain in `gold_va_access_facility_map` for an Azure Maps bubble layer built in the report editor. For setup notes and tenant switches see [Maps in Fabric](../../features/maps-in-fabric.md).

---

## Data Agent Sample Questions

The published Data Agent is grounded on the three gold tables and carries five tested example queries. Good questions to try:

- Which 10 facilities have the lowest share of appointments within the access standard right now?
- What is the average new-patient wait in days by clinic type?
- How has the share of appointments within the standard changed month by month?
- Which networks have the longest established-patient waits?
- Which states have the most facilities flagged as struggling?
- Compare mental health and primary care wait times in January versus July.

The agent instructions repeat that all data is synthetic and tell it to state the period it used and never to invent numbers. Each example query was checked against the gold column names, so the agent starts from queries that run.

For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the architecture diagram and say plainly that the data is synthetic and the standard is a demo threshold.
2. **Start at the top (2 min).** Open the report: cards, monthly trend, and the improvement from FY24 to FY26.
3. **Split by clinic type (2 min).** Show that specialty care has the longest waits but the more generous 28-day standard.
4. **Go to the map (2 min).** Zoom out, then toggle `is_struggling`; click a red dot and open the facility table.
5. **Ask the agent (2 min).** Ask for the ten worst facilities, then ask which states they sit in.
6. **Close (1 min).** Show that every number traces to appointment-level rows in the bronze tables.

---

## Cost and Operations Notes

- The workload is small: 60,000 appointments and three modest notebooks run comfortably on a small capacity. Scale the record count up to 500,000 to stress the pipeline.
- The workspace `VA - Health Access` is shared with the community care demo; table and notebook names are distinct (`gold_va_access_*` versus `gold_va_ccare_*`, notebooks 65 and 66), and the deploy toolkit checks for collisions.
- Gold tables are optimized after each load; Direct Lake picks up new Delta versions on refresh.
- Rerunning any notebook is safe: every write is a full overwrite of a deduplicated frame.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility.

The U.S. Department of Veterans Affairs publicly reports appointment wait times for its facilities, and has described access standards for scheduling care, including standards that distinguish primary care and mental health from specialty care. Public VA pages also describe how eligible Veterans can be referred to community providers when access standards are not met. Readers who want authoritative program background should consult the VA's public access-to-care pages and the public reports of the VA Office of Inspector General and the Government Accountability Office, rather than infer anything from this synthetic demo.

The thresholds used here (20 and 28 days) are deliberately synthetic and exist to make the demo legible. They are not a statement of any current policy, and the facility names, networks, and coordinates are invented.

---

## Related Documentation

- [Community Care](community-care.md): the companion demo in the same workspace
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Maps in Fabric](../../features/maps-in-fabric.md): geospatial visuals
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
