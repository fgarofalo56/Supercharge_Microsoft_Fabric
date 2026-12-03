---
hero: assets/heroes/healthcare.svg
hero_alt: Aggregate suicide prevention program analytics
type: feature
---
# Health Programs: Suicide Prevention Program Aggregates (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities, networks, and every count are invented. This demo contains aggregate counts only: there are no individual-level records, identifiers, or scores anywhere, not even in the bronze layer, and nothing in it should be read as a statement about any real facility, program, or person.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-suicide-prevention

    # 3. Deploy to the shared "VA - Health Programs" workspace and validate
    python -m scripts.demo_deploy deploy va-suicide-prevention
    python -m scripts.demo_deploy validate va-suicide-prevention
    ```
    **Creates:** workspace `VA - Health Programs` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 83), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_sprev_facility_kpis`, `gold_va_sprev_network_kpis`, a report, and a published Data Agent.

!!! danger "If you or someone you know is in crisis"
    Contact the Veterans Crisis Line: dial 988 then press 1. Help is available 24 hours a day, 7 days a week. This demo is a data-engineering exercise and is not a crisis resource.

## Executive Summary

Suicide prevention is among the most sensitive subjects a health system analyzes, so this showcase makes a deliberate design choice: it models the program, never the person. Every table is a facility- or network-level monthly aggregate: outreach contacts, crisis-line-style referrals received (counts), program enrolment counts, safety-plan completion, follow-up within seven days, and community partnership events. There is no veteran-level row, no individual risk score, and no list of flagged people in any layer, and the Data Agent is instructed to decline any request that would identify individuals.

About 6,000 facility-month rows (the generator caps at 500,000) cover roughly 170 fictional facilities in 18 fictional networks over federal fiscal years FY24 through FY26. A medallion pipeline turns them into two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent, so program leaders can see whether outreach is growing, whether safety plans are completed, and whether follow-up happens within a week, without any individual data.

The data is shaped to give a walkthrough something to find:

1. **Growing reach.** Outreach contacts and program enrolments grow across the window.
2. **Improving practice.** The safety-plan completion rate and the 7-day follow-up rate both rise.
3. **One lagging network.** Network 07 trails the others on both rates, which makes a clear drill-through.
4. **Community presence.** Partnership events scale with facility size and are lumpy month to month.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Suicide prevention program activity, aggregate counts only (synthetic) |
| **Volume** | 6,120 facility-month rows by default (170 facilities x 36 months); 648 network-month rows; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 83 (bronze, silver, gold) |

---

## Business Context

Program leaders manage three things: how widely the program reaches, whether the evidence-based steps happen, and whether they happen quickly. Reach is outreach contacts, referrals received, and enrolments. Practice is the safety-plan completion rate, the share of due safety plans that were completed. Timeliness is the follow-up within 7 days rate, the share of due follow-ups made in the first week.

Aggregates carry traps of their own. Rates must be computed from summed numerators and denominators, never averaged across facilities, because small facilities would otherwise count as much as large ones. Small counts are noisy, so a single month at a small facility says little. And the report intentionally offers no drill below the facility, because the point of this showcase is that useful program management does not need individual-level data.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_sprev] --> F[Files/output/va_sprev<br/>parquet]
    F --> B[Bronze<br/>facilities, facility and network monthly aggregates]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_sprev_facility_kpis]
    S --> K1[gold_va_sprev_network_kpis]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_sprev_facilities` | Bronze | Facility |
| `bronze_va_sprev_facility_monthly` | Bronze | Facility x month (counts) |
| `bronze_va_sprev_network_monthly` | Bronze | Network x month (counts) |
| `silver_va_sprev_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_sprev_facility_kpis` | Gold | Facility x month counts, safety-plan completion rate and 7-day follow-up rate |
| `gold_va_sprev_network_kpis` | Gold | Network x month counts and rates |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_sprev`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_sprev --count 6120 --output ./output
```

The story comes from explicit levers: a size factor per facility, a growth trend of about 35 percent over the window with mild seasonality, binomial draws for completed plans and on-time follow-ups around rates that rise over time, and a penalty on every facility in Network 07. The network table is the exact sum of the facility rows, so the two levels always reconcile.

### 2. Bronze, silver and gold

Notebook `83_va_sprev_program_aggregates.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Outreach Contacts | `SUM(gold_va_sprev_facility_kpis[outreach_contacts])` |
| Crisis Line Referrals | `SUM(gold_va_sprev_facility_kpis[crisis_line_referrals])` |
| Program Enrolments | `SUM(gold_va_sprev_facility_kpis[program_enrolments])` |
| Safety Plan Completion Rate | `DIVIDE(SUM(gold_va_sprev_facility_kpis[safety_plans_completed]), SUM(gold_va_sprev_facility_kpis[safety_plans_due]))` |
| 7-Day Follow-Up Rate | `DIVIDE(SUM(gold_va_sprev_facility_kpis[followups_within_7d]), SUM(gold_va_sprev_facility_kpis[followups_due]))` |
| Partnership Events | `SUM(gold_va_sprev_facility_kpis[partnership_events])` |

### 4. Verify

```sql
SELECT network_id,
       SUM(safety_plans_completed) * 1.0 / SUM(safety_plans_due) AS completion_rate
FROM gold_va_sprev_network_kpis
GROUP BY network_id
ORDER BY completion_rate ASC;
```

The first row should be Network 07. The `dax_smoke` check evaluates all six measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Network bars | `gold_va_sprev_network_kpis`, `Outreach Contacts` by `network_id` | Compare reach across networks |
| Rate lines | `Safety Plan Completion Rate` and `7-Day Follow-Up Rate` by `month` | Show improvement and the lagging network |
| Facility table | `gold_va_sprev_facility_kpis` | Facility-level counts and rates, with no individual drill |
| Partnership events column chart | `Partnership Events` by `month` | Community presence over time |
| KPI cards | `Outreach Contacts`, `Program Enrolments`, `Safety Plan Completion Rate`, `7-Day Follow-Up Rate` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- Which networks have the lowest safety-plan completion rate?
- How has the 7-day follow-up rate changed by month?
- How many outreach contacts and program enrolments did each network record?
- Which 10 facilities held the most community partnership events?
- Which network has the lowest 7-day follow-up rate?
- (Declined by design) Which individuals are at highest risk? The agent must refuse.

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** State that the data is invented and aggregate only, and read the crisis-line note aloud.
2. **Reach (2 min).** Show outreach and enrolment growth by network.
3. **Practice (2 min).** Open the rate lines and point out the improvement.
4. **The lagging network (2 min).** Drill from Network 07 to its facilities.
5. **Ask the agent (2 min).** Ask for completion rate by network, then try to ask for individuals and show the refusal.
6. **Close (1 min).** Make the privacy-by-design point: aggregates answer program questions.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Programs` is shared. Table and notebook names are distinct (`gold_va_sprev_*` and notebook 83), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- There is no personal data of any kind in the demo, and the unit tests assert that no generated frame and no gold schema contains person-level columns.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes suicide prevention as its top clinical priority and publishes an annual national report on Veteran suicide prevention, along with information about community partnerships and the Veterans Crisis Line. Safety planning and timely follow-up after a crisis contact are widely described as evidence-based practices in public clinical guidance. The measures in this demo borrow those public concepts, but every count, rate, facility, and trend is invented. For authoritative background and data, consult the public VA suicide prevention pages and annual report, and for help, the Veterans Crisis Line: dial 988 then press 1.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
