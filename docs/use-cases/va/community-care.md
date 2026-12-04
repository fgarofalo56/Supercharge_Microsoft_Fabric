---
hero: assets/heroes/healthcare.svg
hero_alt: Community care referral and claims timeliness analytics
type: feature
---
# Health Access: Community Care (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities, provider networks, providers, referrals, costs, and claims are invented, and nothing in this demo should be read as a statement about any real provider, network, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-community-care

    # 3. Deploy to the shared "VA - Health Access" workspace and validate
    python -m scripts.demo_deploy deploy va-community-care
    python -m scripts.demo_deploy validate va-community-care
    ```
    **Creates:** workspace `VA - Health Access` (shared with the [Access and Wait Times](health-access-wait-times.md) demo), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 66), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_ccare_referral_kpis`, `gold_va_ccare_eligibility_mix` and `gold_va_ccare_provider_timeliness`, a report, and a published Data Agent.

## Executive Summary

When a health system cannot offer care soon enough or close enough to home, it refers patients to community providers. That shifts a share of the patient journey outside the system's own walls, and with it the three things leaders worry about: how quickly the patient is actually seen after the referral, what each episode costs, and how promptly the community provider is paid. Slow scheduling frustrates patients, and slow payment drives providers out of the network, which in turn lengthens scheduling. The loop only closes if one dataset carries the referral, the appointment, the cost, and the claim.

This showcase builds that dataset on Microsoft Fabric from fully synthetic data. Roughly 40,000 referrals (the generator scales to 500,000) flow from about 170 fictional facilities to about 420 fictional community providers organized in five fictional provider networks, over federal fiscal years FY24 through FY26. Each referral records why the patient was eligible for community care (drive time, wait time, service not available, best medical interest), the service line, the days from referral to appointment, an episode cost, and the claim outcome with days to pay. A medallion pipeline turns this into three gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Growing volume.** Referrals grow across the window and peak in winter.
2. **A shifting eligibility mix.** Wait-time referrals shrink as access improves, while drive-time referrals hold steady. This pairs naturally with the [Access and Wait Times](health-access-wait-times.md) demo.
3. **One slow network.** Cobalt Community Care schedules roughly twice as slowly and is paid more slowly, and ten individual providers are slower still.
4. **Cost concentrated in a few service lines.** Oncology and orthopedics dominate cost per episode; primary care and mental health are cheap but frequent.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Community care referrals, scheduling timeliness, cost, and claims (synthetic) |
| **Providers** | About 420 fictional providers in 5 fictional provider networks |
| **Referrals** | 40,000 in the deploy manifest; 60,000 by default; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 66 (bronze, silver, gold) |

---

## Business Context

Community care programs are managed on four numbers, and each has a trap.

**Referrals.** Volume alone is ambiguous. A rise could mean growing demand, worsening access in the home system, or a change in how eligibility is determined. Splitting by eligibility reason separates these stories: a rising wait-time share points at the home system's capacity, while a rising drive-time share points at geography.

**Referral to appointment days.** The patient experiences the referral as a promise. If the appointment is 40 days out, the community option did not solve the access problem; it moved it. The metric must be viewed by provider network and by individual provider, because averages across a large network hide a slow tail.

**Cost per episode.** Dividing total cost by referrals is simple, but service-line mix dominates it. A network with more oncology looks expensive without being inefficient, so the report always shows cost per episode alongside service line.

**Claims paid timeliness.** The share of claims paid within 30 days is a provider-relations metric. Late payment erodes participation. It must be computed over claims that have been paid, and the demo is explicit that recent referrals may still be pending.

Three questions this demo answers:

- **Why are patients being referred out, and is that changing?** Eligibility mix by month.
- **Who is slow to schedule and slow to be paid?** Provider networks and providers.
- **What does a community episode cost, and where?** Cost per episode by service line and facility.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_ccare] --> F[Files/output/va_ccare<br/>parquet]
    F --> B[Bronze<br/>facilities, providers, referrals]
    B --> S[Silver<br/>typed, deduplicated,<br/>paid_within_30 recomputed]
    S --> K[gold_va_ccare_referral_kpis<br/>facility x month x service line]
    S --> E[gold_va_ccare_eligibility_mix<br/>reason x month]
    S --> P[gold_va_ccare_provider_timeliness<br/>one row per provider]
    K --> D[Direct Lake semantic model]
    E --> D
    P --> D
    D --> R[Power BI report]
    K --> A[Data Agent]
    E --> A
    P --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_ccare_facilities` | Bronze | Facility | `facility_id`, `facility_name`, `network_id`, `state`, `latitude`, `longitude` |
| `bronze_va_ccare_providers` | Bronze | Provider | `provider_id`, `provider_name`, `provider_network`, `state` |
| `bronze_va_ccare_referrals` | Bronze | Referral | `referral_id`, `facility_id`, `provider_id`, `eligibility_reason`, `service_line`, `days_referral_to_appt`, `episode_cost`, `claim_status`, `days_to_pay`, `paid_within_30` |
| `silver_va_ccare_*` | Silver | Same grains | parsed dates, `referral_month`, recomputed `paid_within_30` |
| `gold_va_ccare_referral_kpis` | Gold | Facility x month x service line | referrals, totals, ratios, name, state, network |
| `gold_va_ccare_eligibility_mix` | Gold | Eligibility reason x month | referrals, `share_of_month`, averages |
| `gold_va_ccare_provider_timeliness` | Gold | Provider | averages, `pct_paid_within_30`, `is_slow` |

Every gold row carries `data_label = 'SYNTHETIC'`. Provider names are generated from invented word lists, and the provider networks are fictional brands created for this demo.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_ccare`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_ccare --count 40000 --output ./output
```

The manifest uploads three parquet files to `Files/output/va_ccare/`. The story comes from explicit levers: a per-provider slowness factor (network-level plus ten slow outliers), an eligibility draw whose wait-time share falls from 38 to 22 percent over the window, gamma-distributed scheduling and payment times, and lognormal episode costs around a service-line mean. Claims on recent appointments are marked pending, and a small share of claims are denied.

### 2. Bronze

Notebook `66_va_ccare_referrals.py` casts each file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent.

### 3. Silver

Notebook `66_va_ccare_referrals_cleansed.py` deduplicates on each natural key, parses the date columns, derives `referral_month`, rejects negative durations and costs, and recomputes `paid_within_30` from `claim_status` and `days_to_pay`.

### 4. Gold

Notebook `66_va_ccare_referrals_kpis.py` aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level:

```python
def agg_exprs():
    paid = col("claim_status") == "Paid"
    return [
        F.count("*").alias("referrals"),
        F.sum("days_referral_to_appt").alias("total_days_referral_to_appt"),
        F.round(F.sum("episode_cost"), 2).alias("total_episode_cost"),
        F.sum(F.when(paid, 1).otherwise(0)).alias("claims_paid"),
        F.sum(F.when(col("paid_within_30"), 1).otherwise(0)).alias("paid_within_30_count"),
    ]
```

The provider table flags `is_slow` when a provider's average referral-to-appointment time exceeds 20 days.

### 5. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Referrals | `SUM(referrals)` |
| Avg Days Referral to Appt | `DIVIDE(SUM(total_days_referral_to_appt), SUM(referrals))` |
| Cost per Episode | `DIVIDE(SUM(total_episode_cost), SUM(referrals))` |
| % Paid Within 30 Days | `DIVIDE(SUM(paid_within_30_count), SUM(claims_paid))` |

The denominator of the last measure is paid claims only, so pending and denied claims do not distort it.

### 6. Verify

```sql
SELECT provider_network,
       SUM(total_days_referral_to_appt) * 1.0 / SUM(referrals) AS avg_days
FROM gold_va_ccare_provider_timeliness
GROUP BY provider_network
ORDER BY avg_days DESC;
```

The first row should be Cobalt Community Care. The `dax_smoke` check evaluates all four measures after refresh.

---

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Drive time and wait time drive nearly two-thirds of community care referrals" | KPI row (Total Referrals, Avg Days Referral to Appt, Cost per Episode, % Paid Within 30 Days); line of referrals by month; donut of the eligibility mix; combo of referrals and days to appointment by service line; filled map of cost per episode by state | Volume, the eligibility reasons behind it, and cost |
| Providers: "Cobalt Community Care is the slow network: 20.9 days to an appointment" | Bar of days to appointment by provider network; scatter of speed against % paid within 30 days by provider (size referrals, color network); key influencers on the `is_slow` flag; decomposition tree of referrals by service line, network and state | Where timeliness breaks down |
| Network | Service line and state slicers; matrix of days to appointment by network and service line with a color scale; small-multiple cost-per-episode lines by service line | Network and service-line view |
| Worklist | Provider network and state slicers; KPI row for the filtered providers; provider table with data bars on referrals and color scale on speed and payment timeliness | Which providers to coach first |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the three gold tables and carries five tested example queries. Good questions to try:

- What share of referrals does each eligibility reason account for?
- Which provider networks are slowest from referral to appointment?
- Which 10 providers are slowest and how many referrals do they have?
- What is the cost per episode by service line?
- How have monthly referral volumes changed over time?
- Which provider network has the lowest share of claims paid within 30 days?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram and say the data and the provider networks are invented.
2. **Why referrals happen (2 min).** Open the eligibility chart and point at the falling wait-time share.
3. **How fast patients are seen (2 min).** Show the provider network bars; Cobalt stands out.
4. **Who gets paid late (2 min).** Use the provider scatter and the `is_slow` slicer.
5. **Ask the agent (2 min).** Ask for the ten slowest providers, then for cost per episode by service line.
6. **Close (1 min).** Connect this to the access demo: as access improves, the wait-time share of referrals falls.

---

## Cost and Operations Notes

- 40,000 referrals and three modest notebooks run comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Access` is shared with the access demo. Table and notebook names are distinct (`gold_va_ccare_*` and notebook 66), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Provider names are generated; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real provider or program.

The U.S. Department of Veterans Affairs publicly describes a community care program in which eligible Veterans may receive care from community providers, and publishes the eligibility criteria it uses, which include drive time to a facility, wait time for an appointment, a service not being available at a VA facility, and a determination that community care is in the Veteran's best medical interest. Public VA pages also describe how claims from community providers are processed and paid. The reasons used in this demo mirror those publicly described categories, but the mix, volumes, costs, and timelines are invented. For authoritative background, consult the VA's public community care pages and the public reports of the VA Office of Inspector General and the Government Accountability Office, rather than infer anything from this synthetic demo.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): the companion demo in the same workspace
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
