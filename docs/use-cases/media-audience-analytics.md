---
hero: assets/heroes/retail-cpg.svg
hero_alt: Media audience analytics + content engagement
type: feature
---
# Media & Entertainment: Audience Analytics on Microsoft Fabric

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy media-audience-analytics
    python -m scripts.demo_deploy validate media-audience-analytics
    python -m scripts.demo_deploy local-run media-audience-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Media Audience Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_content_performance`, `gold_user_segments`, `gold_content_affinity`, a report, and a published Data Agent. The report has four pages: Overview, Why, Affinity and Worklist.

## Executive Summary

| Attribute | Detail |
|-----------|--------|
| **Vertical** | Media & Entertainment (Streaming) |
| **Platform Scale** | 8M subscribers, 50K content titles, 2B playback events/day |
| **Fabric SKU** | F64 (P1 equivalent) |
| **Monthly Cost** | ~$25,000 |
| **Primary ROI** | Churn reduction ($4.2M/yr) + Ad revenue optimization ($1.8M/yr) |
| **Compliance** | COPPA, GDPR, CCPA |
| **Key Workloads** | Eventstream, Eventhouse, Lakehouse, Power BI Direct Lake |

---

> **Scenario status:** Scale, cost, lift, and benchmark figures are illustrative assumptions. Tables, services, privacy controls, and checklist items describe a proposed design, not a deployed system or compliance certification. The sketches require integration and runtime validation.

## Business Context

A streaming media platform operates a hybrid monetization model with three tiers:

- **Free (AVOD):** Ad-supported, limited catalog access, 2.1M users
- **Basic:** Ad-free, standard quality, 3.4M subscribers at $9.99/mo
- **Premium:** 4K HDR, offline downloads, family profiles, 2.5M subscribers at $15.99/mo

The platform generates approximately 2 billion playback events daily across web, mobile, smart TV, and gaming console clients. Content spans original productions, licensed movies, live sports, and a growing kids library subject to COPPA regulations.

### Key Business Questions

1. Which content titles drive the highest engagement and lowest churn?
2. How do we optimize ad placement in AVOD without degrading watch time?
3. What is the true cost-per-viewing-hour for licensed vs. original content?
4. Which subscriber segments are at risk of churning in the next 30 days?
5. How do viewing patterns differ across age-gated (COPPA) profiles?

---

## Architecture Overview

```
                    Playback Clients (Web/Mobile/TV/Console)
                                    |
                            Event Collector API
                                    |
                        Azure Event Hubs (32 partitions)
                                    |
                    +---------Fabric Eventstream---------+
                    |                                     |
            Eventhouse (KQL DB)                    Lakehouse (Delta)
            Real-time engagement                   Medallion pipeline
            dashboards, alerts                     Bronze -> Silver -> Gold
                    |                                     |
                    +----------Power BI Direct Lake-------+
                                    |
                    Audience Dashboards & Recommendation API
```

### Data Flow

1. **Ingest:** Playback clients emit events (play, pause, seek, stop, heartbeat) via Event Collector API to Azure Event Hubs.
2. **Real-Time Path:** Fabric Eventstream routes events to Eventhouse for sub-second KQL queries powering live engagement dashboards and anomaly detection (e.g., buffering spike alerts).
3. **Batch Path:** Eventstream also lands raw events in the Bronze lakehouse layer as Delta tables partitioned by date.
4. **Silver Layer:** Events are sessionized (30-minute gap = new session), quality-scored, and bot traffic is filtered.
5. **Gold Layer:** Aggregated content performance, user engagement segments, and content affinity matrices feed Power BI and the recommendation engine.

---

## Medallion Architecture

### Bronze: Raw Playback Events

**Table:** `bronze_media_events`

| Column | Type | Description |
|--------|------|-------------|
| event_id | STRING | Unique event identifier (UUID) |
| user_id | STRING | Pseudonymized user identifier |
| content_id | STRING | Content title identifier |
| event_type | STRING | play, pause, seek, stop, heartbeat |
| event_timestamp | TIMESTAMP | Client-side event time (UTC) |
| position_sec | INT | Playback position in seconds |
| device_type | STRING | web, mobile, smart_tv, console |
| bitrate_kbps | INT | Current streaming bitrate |
| plan_tier | STRING | free, basic, premium |
| age_bucket | STRING | child, teen, adult (COPPA routing) |
| region | STRING | ISO 3166-1 region code |
| _ingested_at | TIMESTAMP | Bronze ingestion timestamp |
| _source | STRING | Generator/pipeline identifier |
| _batch_id | STRING | Batch identifier |

**Volume:** ~2B events/day, ~60B events/month
**Partitioning:** `_bronze_load_date`
**Retention:** 90 days raw, then archive to cold storage

### Silver: Sessionized Viewing

**Table:** `silver_media_sessions`

| Column | Type | Description |
|--------|------|-------------|
| session_id | STRING | Derived session identifier |
| user_id | STRING | Pseudonymized user identifier |
| content_id | STRING | Content title identifier |
| session_start | TIMESTAMP | First event in session |
| session_end | TIMESTAMP | Last event in session |
| watch_duration_sec | INT | Total active viewing time |
| content_duration_sec | INT | Total content duration |
| completion_pct | DOUBLE | watch_duration / content_duration |
| pause_count | INT | Number of pause events |
| seek_count | INT | Number of seek events |
| avg_bitrate_kbps | INT | Average streaming quality |
| quality_score | DOUBLE | Composite QoE metric (0-1) |
| device_type | STRING | Primary device for session |
| plan_tier | STRING | User plan at time of viewing |
| is_binge | BOOLEAN | Part of 3+ consecutive episodes |
| age_bucket | STRING | COPPA age classification |

**Transformations:**
- Sessionization: events grouped by user_id + content_id with 30-minute inactivity gap
- Bot filtering: sessions < 5 seconds or > 24 hours excluded
- Heartbeat deduplication: collapse consecutive heartbeats within 15-second window
- Quality score: weighted combination of bitrate stability, rebuffer ratio, startup time

### Gold: Content Performance

**Table:** `gold_content_performance`

| Column | Type | Description |
|--------|------|-------------|
| content_id | STRING | Content identifier |
| title | STRING | Content title |
| genre | STRING | Primary genre |
| period | DATE | Aggregation period (daily) |
| unique_viewers | BIGINT | Distinct viewers |
| total_watch_hours | DOUBLE | Sum of watch duration |
| avg_completion_pct | DOUBLE | Average completion rate |
| trending_score | DOUBLE | Weighted recency + velocity |
| cost_per_view_hour | DOUBLE | License cost / watch hours |
| is_original | BOOLEAN | Platform original content |

### Gold: User Engagement Segments

**Table:** `gold_user_segments`

| Column | Type | Description |
|--------|------|-------------|
| user_id | STRING | Pseudonymized user identifier |
| segment | STRING | power, casual, at_risk, dormant |
| watch_hours_30d | DOUBLE | Watch hours per 30 days, averaged over the loaded history |
| sessions_30d | DOUBLE | Sessions per 30 days, averaged over the loaded history |
| genres_watched | INT | Genre diversity |
| avg_completion | DOUBLE | Average completion rate |
| days_since_last | INT | Days since last session |
| churn_probability | DOUBLE | ML-predicted churn risk |
| plan_tier | STRING | Current subscription tier |
| cohort_month | DATE | Signup cohort |

**Segment Definitions:**
Rates are per 30 days, averaged over the span of the loaded history (the demo loads 210 days). Recency is measured from the latest session in the data.

- **Dormant:** 30+ days since the viewer's last session
- **Power:** 2.5+ sessions and 1+ watch hours per 30 days, completion of 40% or more
- **At-Risk:** under 1 session per 30 days, or 14+ days inactive
- **Casual:** everyone else

The demo also builds `gold_viewing_monthly` (one row per calendar month: sessions, viewers, watch hours and sessions per day). The overview trend plots sessions per day, so the partial first and last months do not read as a drop.

---

## Analytics Use Cases

### 1. Audience Engagement Analytics

**Objective:** Understand viewing behavior to optimize content scheduling and personalization.

**Key Metrics:**
- **Watch Time per Session:** Average and P95 session duration by content genre
- **Completion Rate:** Percentage of content watched to completion (critical for series)
- **Binge Score:** Consecutive episodes watched in a single sitting (3+ = binge)
- **Time-to-First-Play:** Latency from app open to first playback event

**KQL Real-Time Query (Eventhouse):**

```kql
PlaybackEvents
| where EventTimestamp > ago(1h)
| summarize
    ActiveViewers = dcount(UserId),
    AvgBitrateKbps = avg(BitrateKbps),
    BufferingEvents = countif(EventType == "buffering")
  by bin(EventTimestamp, 1m), ContentId
| order by ActiveViewers desc
| take 20
```

**Business Impact:** Content teams use engagement data to greenlight Season 2 renewals. Titles with > 75% completion rate and > 40% binge score receive priority renewal consideration.

### 2. Content Recommendation Engine

**Objective:** Improve content discovery using collaborative filtering enhanced with content-based features.

**Approach:**
- **Collaborative Filtering:** User-content interaction matrix factorized via ALS (Alternating Least Squares) in PySpark MLlib
- **Content-Based Features:** Genre, cast, director, release year, content rating, duration
- **Hybrid Score:** 0.7 * collaborative + 0.3 * content-based, with COPPA-safe filtering for child profiles

**Content Affinity Matrix:**

```python
# Gold layer: user-genre affinity for recommendation input
affinity = sessions_df.groupBy("user_id", "genre") \
    .agg(
        F.sum("watch_duration_sec").alias("total_watch_sec"),
        F.avg("completion_pct").alias("avg_completion"),
        F.count("session_id").alias("session_count")
    ) \
    .withColumn("affinity_score",
        F.col("total_watch_sec") * 0.4 +
        F.col("avg_completion") * 100 * 0.4 +
        F.col("session_count") * 0.2
    )
```

**COPPA Constraint:** Child profiles (age_bucket = "child") only receive recommendations from the kids catalog. No cross-profile recommendation leakage.

### 3. Ad Monetization Optimization (AVOD Tier)

**Objective:** Maximize ad revenue for free-tier users without degrading engagement.

**Key Metrics:**
- **Impression Yield:** Ad impressions per content hour viewed
- **Fill Rate:** Percentage of ad slots filled by demand partners
- **CPM (Cost per Mille):** Revenue per 1,000 ad impressions
- **Ad-Induced Drop-Off:** Percentage of users who stop viewing during/after an ad break

**Optimization Strategy:**
- Dynamic ad load: reduce ad frequency for users showing engagement decline
- Contextual targeting: match ad categories to content genre (no behavioral tracking for COPPA profiles)
- A/B test ad pod lengths: 15s vs 30s vs 60s pre-roll impact on completion rates

**Gold Metrics:**

| Metric | Target | Current |
|--------|--------|---------|
| Impression Yield | 12/hr | 10.3/hr |
| Fill Rate | 95% | 91% |
| Average CPM | $18.00 | $15.40 |
| Ad Drop-Off Rate | < 8% | 11.2% |

### 4. Content Acquisition ROI

**Objective:** Evaluate whether licensed content justifies its acquisition cost.

**Key Metrics:**
- **Cost per Viewing Hour (CPVH):** Total license cost / total viewing hours
- **Catalog Utilization:** Percentage of catalog titles viewed at least once in 30 days
- **Marginal Viewer Contribution:** Incremental subscribers attributed to a title

**Benchmarks:**

| Content Type | Avg CPVH | Catalog Utilization |
|-------------|----------|---------------------|
| Originals | $0.42 | 89% |
| Licensed Movies | $0.78 | 62% |
| Licensed Series | $0.55 | 71% |
| Live Sports | $1.20 | 95% |

### 5. Subscriber Lifecycle Management

**Objective:** Reduce churn through proactive engagement interventions.

**Lifecycle Stages:**
1. **Trial (Day 1-7):** Onboarding optimization, content sampling breadth
2. **Activation (Day 8-30):** Habit formation, push notification cadence tuning
3. **Engagement (Month 2-12):** Content personalization, feature adoption
4. **Decay (Declining usage):** Win-back campaigns, plan downgrade offers
5. **Churn (Cancellation):** Exit survey analysis, re-acquisition targeting

**Churn Prediction Features:**
- Watch hours trend (7d, 14d, 30d rolling)
- Session frequency decline rate
- Genre diversity contraction
- Device usage pattern changes
- Payment failure history
- Support ticket sentiment

**Intervention Triggers:**

| Signal | Action | Expected Lift |
|--------|--------|---------------|
| 50% watch time decline over 14d | Personalized email with curated picks | +12% retention |
| No session in 10 days | Push notification with new release | +8% reactivation |
| Payment failure | Proactive support outreach | +22% save rate |
| Trial day 3, < 2 sessions | In-app content spotlight | +15% trial conversion |

---

## Compliance Framework

### COPPA (Children's Online Privacy Protection Act)

The platform serves a kids content library requiring COPPA compliance for users under 13.

**Proposed Requirements — implementation and legal review required:**

1. **Age-Gated Profiles:** Each account designates child profiles during setup. Child profiles are tagged with `age_bucket = "child"` at the event level.

2. **Parental Consent:** Verifiable parental consent (VPC) is obtained before creating child profiles. Consent records are stored separately with audit trail.

3. **Data Minimization:** Child profile events collect only:
   - Content interaction (play/pause/stop) -- no seek granularity
   - Device type (category only, no device fingerprint)
   - No geolocation, no behavioral advertising identifiers

4. **No Behavioral Advertising:** AVOD ads shown to child profiles use contextual targeting only (genre-based). No user-level tracking or cross-session profiling.

5. **Data Retention:** Child profile event data is retained for a maximum of 30 days (vs. 90 days for adult profiles).

6. **Parental Access:** Parents can request full export or deletion of child profile data via self-service portal.

**Implementation in Medallion:**

```
Bronze: age_bucket field populated from profile metadata
Silver: COPPA filter applied -- child sessions excluded from behavioral models
Gold:   Child engagement metrics aggregated at content level only (no user-level)
        Recommendations use content-based filtering only (no collaborative)
```

### GDPR (General Data Protection Regulation)

**Proposed Requirements — implementation and legal review required:**

1. **Consent Management:** Users provide granular consent for:
   - Essential (playback functionality) -- always required
   - Analytics (engagement measurement) -- opt-in
   - Personalization (recommendations) -- opt-in
   - Advertising (behavioral ads for AVOD) -- opt-in

2. **Right to Erasure (Article 17):** Deletion request triggers:
   - Immediate: Remove user from active recommendation models
   - 24 hours: Purge user_id from Silver/Gold aggregations
   - 72 hours: Delete all Bronze event records matching user_id
   - Confirmation: Erasure completion notification to user

3. **Data Portability (Article 20):** Users can export their viewing history, preferences, and profile data in machine-readable JSON format.

4. **Purpose Limitation:** Event data collected for playback functionality is not repurposed for advertising without explicit consent upgrade.

5. **Pseudonymization:** All user identifiers in the lakehouse are pseudonymized. The mapping table (user_id <-> PII) is stored in a separate, access-controlled system outside Fabric.

**Proposed erasure workflow, not an implemented pipeline:**

Authenticate and authorize the request, resolve the subject's identifiers through the protected mapping service, and stop further eligible processing. Inventory derived tables, serving caches, exports, model inputs, and retained storage versions before dispatching idempotent deletion tasks. Use supported parameter binding or typed identifier predicates rather than interpolating request values into SQL. Record completion separately for each destination and retry failures without claiming overall success.

Logical Delta deletion does not immediately remove historical files. Coordinate physical cleanup, retention, recovery copies, and downstream refreshes under an approved policy. Current [OneLake availability guidance](https://learn.microsoft.com/fabric/real-time-intelligence/event-house-onelake-availability) restricts Eventhouse deletion and purge while that feature is enabled. Review the supported disable, operation, and re-enable sequence, including soft deletion and historical backfill, before approving the design. Verify absence through each authorized serving path and ensure replay cannot reintroduce erased data. The proposed 24-hour and 72-hour stages above are internal design targets, not statutory deadlines or evidence of completed deletion.

---

## Cost Model

### Illustrative Monthly Budget (Not a Capacity Benchmark)

The $25,000 total is a scenario assumption, not a quote or measured F64 consumption. Percentages allocate this illustrative budget, not CUs. [OneLake storage is billed separately](https://learn.microsoft.com/fabric/onelake/onelake-consumption) and storage itself does not consume CUs. Compute, storage, Event Hubs, licensing, operations, and applicable network charges need separate estimates.

| Workload | Illustrative Budget Share | Monthly Cost | Notes |
|----------|---------------|--------------|-------|
| Eventstream | 25% | $6,250 | 2B events/day ingestion |
| Eventhouse (KQL) | 20% | $5,000 | Real-time dashboards, 7-day hot cache |
| Lakehouse (Spark) | 30% | $7,500 | Medallion ETL, daily batch |
| Power BI Direct Lake | 15% | $3,750 | 50+ dashboards, 200 users |
| OneLake Storage | 10% | $2,500 | ~15 TB Delta + archive |

### ROI Analysis

| Revenue Driver | Annual Impact |
|----------------|---------------|
| Churn reduction (1.5pp improvement) | $4,200,000 |
| Ad revenue optimization (+18% CPM) | $1,800,000 |
| Content acquisition savings (CPVH) | $900,000 |
| Trial conversion improvement (+3pp) | $600,000 |
| **Total Annual Benefit** | **$7,500,000** |
| **Annual Fabric Cost** | **$300,000** |
| **Gross benefit / assumed Fabric cost** | **25:1** |

These benefits are hypothetical. The ratio excludes implementation, staffing, other services, and intervention costs; it is not net ROI. Benefits must also be checked for overlap before summing them.

---

## Real-Time Intelligence

### Eventhouse KQL Queries

**Live Concurrent Viewers:**

```kql
PlaybackEvents
| where EventTimestamp > ago(5m)
| where EventType in ("play", "heartbeat")
| summarize ConcurrentViewers = dcount(UserId) by bin(EventTimestamp, 1m)
| render timechart
```

**Content Trending Detection:**

```kql
PlaybackEvents
| where EventTimestamp > ago(1h)
| summarize Viewers = dcount(UserId) by ContentId
| join kind=inner (
    PlaybackEvents
    | where EventTimestamp between (ago(2h) .. ago(1h))
    | summarize PrevViewers = dcount(UserId) by ContentId
) on ContentId
| extend TrendPct = round((Viewers - PrevViewers) * 100.0 / PrevViewers, 1)
| where TrendPct > 50
| order by TrendPct desc
```

**Quality of Experience Alert:**

```kql
PlaybackEvents
| where EventTimestamp > ago(10m)
| where EventType == "buffering"
| summarize BufferEvents = count(), AffectedUsers = dcount(UserId) by Region
| where BufferEvents > 1000
| order by BufferEvents desc
```

---

## Power BI Dashboards

### Dashboard 1: Content Command Center

**Purpose:** Real-time content performance for programming executives.

**Visuals:**
- Live concurrent viewer count (card with sparkline)
- Top 20 trending titles (bar chart, hourly refresh)
- Completion rate heatmap by genre x day-of-week
- New release first-48-hour trajectory vs. benchmark

### Dashboard 2: Subscriber Health

**Purpose:** Lifecycle management for growth and retention teams.

**Visuals:**
- Subscriber funnel: Trial -> Active -> At-Risk -> Churned
- Cohort retention curves (month-over-month)
- Engagement segment distribution (power/casual/at-risk/dormant)
- Churn prediction risk scores with intervention recommendations

### Dashboard 3: Ad Revenue Operations

**Purpose:** AVOD monetization for ad sales and ad ops teams.

**Visuals:**
- Impression yield and fill rate trends
- CPM by genre and daypart
- Ad-induced drop-off by ad pod length
- Revenue forecast vs. actual (daily)

---

## Implementation Checklist

- [ ] Deploy Eventstream with Event Hub source (32 partitions)
- [ ] Configure Eventhouse KQL database with 7-day retention
- [ ] Create Bronze notebook: `58_media_events.py`
- [ ] Create Silver notebook: `58_media_sessions.py`
- [ ] Create Gold notebook: `58_media_recommendations.py`
- [ ] Configure COPPA age-gate filtering in Silver pipeline
- [ ] Implement GDPR erasure pipeline with audit logging
- [ ] Build Power BI Direct Lake semantic model
- [ ] Deploy Content Command Center dashboard
- [ ] Deploy Subscriber Health dashboard
- [ ] Deploy Ad Revenue Operations dashboard
- [ ] Set up KQL alerting for QoE degradation
- [ ] Configure OneLake data retention policies (30d child, 90d adult)
- [ ] Validate COPPA data minimization in child profile events
- [ ] Load test: 2B events/day sustained throughput

---

## Measurement Contracts and Operational Acceptance

### Establish the Decision and Measurement Unit

Begin with a decision that a named team can take. Programming needs to compare completion across similarly long titles; reliability engineering needs to find playback failures; growth needs to evaluate whether an intervention changes paid renewals. These questions cannot share a single engagement score without losing important distinctions. Define eligible population, observation period, exclusions, accountable owner, and intended action for each metric. Keep service measures separate from marketing attribution and subscription accounting even when they use the same event stream.

Distinguish account, profile, device installation, playback attempt, and billing subscription. A household may have several profiles watching simultaneously, while one person can use several devices. Calling every distinct pseudonymous identifier a subscriber misstates audience size and revenue exposure. Store the identity level in metric metadata and dashboard labels. Do not infer identity from device characteristics simply to improve deduplication. Identity resolution requires a permitted purpose, an explicit contract, and access controls outside the broadly shared analytical model.

The proposed schema needs more than position and timestamp for rigorous session reconstruction. Add a documented playback-attempt identifier, sequence semantics, schema version, content-version identifier, and permitted consent context during implementation. Define whether timestamps come from the device, collector, or server. Client clocks drift, events arrive late, and offline clients upload old activity in bursts. Preserve event time and ingestion time separately and report late-arrival rates. Do not rewrite late events to today's activity merely because they arrived in today's batch.

### Deduplication and Playback Intervals

Deduplicate using the producer's stable event identity within a defined scope. A retry should not add watch time, but two different heartbeats inside fifteen seconds may both be legitimate. Collapsing everything in a time bucket loses information and biases high-frequency devices differently from low-frequency devices. Test duplicate delivery, sequence gaps, out-of-order events, and producer restarts. Keep raw acquisition evidence and derive the accepted interpretation separately so investigation can explain why an event was retained, superseded, or quarantined.

Separate a browsing visit from a playback attempt and a content-viewing session. The thirty-minute inactivity rule is a configurable convention, not a universal definition. Partition sessionization by appropriate profile and playback context so simultaneous household streams do not merge. Define treatment of backgrounding, device sleep, autoplay, offline playback, and reconnects. Use stable session identifiers or a documented revision strategy when late events bridge previously separate sessions. Otherwise reruns can change identifiers and duplicate downstream aggregates without changing the underlying viewing activity.

Watch duration should reflect accepted active-play intervals, not simply session end minus start. Suppose playback runs from minute zero through minute four, pauses for three minutes, and resumes from minute seven through minute ten. Elapsed time is ten minutes, but active watch time is seven minutes before considering buffering. Seeking forward twenty minutes must not add twenty minutes watched. A missing stop requires bounded inference based on heartbeat behavior, with inferred time labeled rather than silently treated as observed viewing.

Completion and repeated consumption answer different questions. Watching the same ten-minute scene twice yields twenty watch minutes but only ten unique content minutes covered. For a forty-minute title, that is fifty percent watch-time-to-duration and twenty-five percent unique coverage. Define whether completion means reaching a terminal event, covering a minimum portion of unique intervals, or another rule. Do not cap ratios at one and assume the result is meaningful. Preserve replay behavior separately and correctly match alternate cuts to their durations.

### Quality of Experience and Live Audience

A quality-of-experience score requires measured startup delay, rebuffer duration, playback failure, and bitrate context. The Bronze schema above does not provide all those inputs, and its event types omit buffering events used by the KQL examples. Treat that as an instrumentation prerequisite. Until the client contract supplies those fields, do not invent a score from bitrate alone. Low bitrate on a small screen is not necessarily poor experience; normalize comparisons by device capability and available encoding ladder.

Calculate rebuffer ratio from a documented duration denominator, not buffering event count. One long interruption and many short interruptions can have equal duration but different user experience. Report startup failures separately because failed attempts may produce no normal viewing session. Dropping sessions under five seconds as bots can erase genuine failures and make reliability appear better. Keep suspicious-traffic classification separate from duration filtering, retain reasons, and measure how exclusions change numerator and denominator before approving a reliability dashboard.

The minute-binned distinct-user query measures identifiers emitting selected events in each bucket; it is not exact concurrent-stream count. For concurrency, reconstruct active intervals or maintain explicit playback state with heartbeat expiry, stop handling, and late-event correction. Choose whether to count streams, profiles, or accounts. Publish freshness and uncertainty when delivery is incomplete. Disclose approximate distinct algorithms, and do not sum minute-level distinct counts to obtain a daily unique audience. A single viewer can appear in many buckets.

Trending requires consistent comparison windows and a policy for new titles. The sketch's inner join drops titles absent from the previous hour, and division by zero prior audience needs defined behavior. Classify new or insufficient-history titles separately rather than assigning infinite growth. Compare similar availability periods, release campaigns, rights, and time zones. A title launched thirty minutes ago should not be penalized for lacking a full hour of exposure or described as a platform-wide trend from a tiny count.

### Subscription Cohorts and Churn

Define churn from the subscription ledger rather than absence of playback. Cancellation intent, paid entitlement ending, failed renewal, temporary payment recovery, and downgrade are different events. Specify the target and when it becomes observable. Exclude accounts without complete follow-up from fixed-horizon evaluation or use an appropriate censoring method. Someone who signed up yesterday cannot be labeled retained over thirty days. Keep free-tier inactivity separate from paid churn and expose the eligible denominator in every retention comparison.

Build features only from information available at scoring time. Later support outcomes, final cancellation reasons, and payment retries after the cutoff leak future information. Split evaluation chronologically and keep related household records together where appropriate. Assess calibration as well as ranking over the defined outcome horizon. Report performance across plan tiers, tenure, and acquisition channels. Changes in catalog, pricing, and campaigns can shift model performance even when the pipeline remains healthy. Monitor those changes independently of data-quality alerts.

A high-risk score does not prove an intervention helps. Randomize an eligible, permitted population into treatment and control, preferably at account or household level when profiles influence each other. Define renewal, horizon, guardrails, and analysis before launching. Report absolute percentage-point difference and uncertainty, not just relative lift. Separate voluntary cancellations from payment recovery when interventions differ. The expected lifts above are hypotheses to test, not promised outcomes or causal estimates from this repository. Include intervention cost when estimating incremental benefit.

### Recommendations and Eligibility

The affinity sketch mixes seconds, completion percentages, and counts on incomparable scales. Normalize or model those features intentionally before combining them, document training populations, and evaluate against simple baselines. Long viewing history should not dominate merely because one feature is numerically larger. Distinguish implicit engagement from explicit preference; not every autoplay impression indicates satisfaction. Preserve exposure records where permitted so evaluation distinguishes rejected titles from titles the viewer never had an opportunity to discover. Test cold-start accounts and new content separately.

Apply eligibility constraints before serving, not only during training. Recommendations can be unavailable because of territory, tier, time-limited licensing, maturity restrictions, or withdrawal. Version rules and test expiration boundaries. Provide a safe fallback when personalization is unavailable or not permitted. The analytical warehouse does not automatically provide recommendation-API latency or availability; export, serving cache, entitlement checks, monitoring, and rollback require implementation and acceptance criteria. Recheck eligibility after retrieving cached candidates so expired rights cannot persist through a stale recommendation list.

For child profiles, a kids-catalog filter alone does not establish privacy compliance. The proposed policy excludes child behavior from collaborative training and user-level segments; verify this through ingestion, features, training, exports, and serving logs. Prevent shared household embeddings from reintroducing child activity. Use appropriately reviewed contextual discovery where allowed and minimize data before Bronze storage. Unknown age or missing permission needs conservative routing rather than automatic adult treatment. Test these decisions at the collector as well as in downstream analytical transformations.

### Advertising and Content Economics

Define ad opportunity, request, filled response, start, impression, completion, and billable impression separately. A filled slot that never renders is not necessarily revenue. Reconcile internal events with settlement rules and deduplicate by ad transaction identity. With 10,000 eligible opportunities and 9,000 filled slots, fill rate is ninety percent. If 8,000 impressions are billable and realized CPM is fifteen dollars, gross billable revenue is 120 dollars, not 135 dollars based on fills. Record partner adjustments and settlement period separately.

Ad-related drop-off requires an attribution window and control comparison. Viewers can stop because content ends, networks fail, or they were already about to leave. Label departures after ads as association until an experiment supports causality. Randomize at a stable unit, protect restricted populations, and include reliability and user-experience guardrails. Optimize net value rather than impressions without regard to renewals, support costs, partner fees, or lawful processing. Keep the experimental assignment stable during reconnects so retries do not switch treatment.

Match content cost allocation to viewing period and rights scope. Dividing a multiyear license cost by one day's hours is not comparable with monthly amortized production cost. Specify accounting policy, currency conversion, territories, window, and bundled rights. If allocated cost is 40,000 dollars and viewing is 100,000 hours, cost per viewing hour is forty cents. With zero viewing, report an undefined ratio and stranded cost separately rather than showing zero cost or hiding the title. Finance should approve allocation rules before comparing acquisition alternatives.

Incremental acquisition value requires more than identifying the first title a subscriber watched. Campaigns, bundles, seasonality, and existing demand can explain both subscription and viewing. Treat first-title attribution as descriptive unless causal evidence supports incrementality. Avoid counting the same retained subscriber across recommendation, marketing, and catalog programs when adding benefits. Maintain a benefit ledger with ownership, baseline, overlap exclusions, realization period, and evidence before replacing illustrative ROI figures with an investment claim. Document uncertainty rather than presenting a single unsupported return estimate.

### Privacy Lifecycle and Deletion Verification

Review privacy requirements for jurisdiction, purpose, and actual service design. The consent categories above are not a blanket determination of lawful basis; necessary service processing and optional personalization may use different approved grounds. Pseudonymized identifiers can still be personal data. Restrict the mapping service and identifiable histories, and prevent small-cohort reports from exposing individuals. Thirty-day and ninety-day periods are proposed policy limits, not universal legal requirements or automatically configured settings. Review exceptional retention separately and specify who can approve it.

Minimize before collection and raw persistence, not only in Silver. Fields removed in Silver can remain in Bronze, Eventhouse, dead-letter queues, logs, exports, or backups. Specify permitted fields and purposes in a versioned collector contract. Test missing consent, revoked consent, child routing, and stale profile metadata. Apply retention to every controlled copy, documenting lawful exceptions. Archives remain retained data and must not become a workaround for deletion deadlines. Measure retention job failures rather than assuming a configured schedule proves deletion occurred.

Treat erasure as a workflow with independently verified destination states. Test partial completion, repeated requests, identifier changes, backup restoration, and source replay. Prevent historical reprocessing from restoring erased subjects to derived tables. Restrict the audit itself: retain sufficient evidence of handling without copying erased histories into logs. Model and aggregate handling requires a documented assessment; removing a segment row does not prove trained artifacts and exports were addressed. Completion notification must reflect verified scope and unresolved exceptions, not merely successful dispatch of deletion commands.

### Capacity Planning and Release Gates

Two billion events per day average approximately 23,148 events per second. At an illustrative 500 bytes each, raw payload is about one decimal terabyte daily before overhead, indexes, replicas, or compression. Ninety days represent ninety terabytes uncompressed, so the earlier fifteen-terabyte assumption needs measured compression, filtering, and retention evidence. Record size distribution and peak-to-average ratios. Live sports can stress partitions despite manageable daily averages. Include replay traffic and schema growth when budgeting ingestion rather than measuring only the smallest synthetic event.

Do not infer that F64 or thirty-two partitions sustain this scenario from the drawing. Measure ingress, routing, Spark, Eventhouse queries, and semantic-model activity concurrently under realistic skew. Test backlog drain after outages, not just steady-state ingestion. Separate hot-cache duration from retention. Direct Lake needs a supported Delta representation and validated semantic model, not direct reading of arbitrary KQL results. Benchmark curated aggregates instead of assuming raw history belongs in every dashboard. Document workload limits and the evidence required before increasing production traffic.

Release fixtures should cover duplicates, simultaneous household streams, pauses, seeks, missing stops, offline playback, rights expiration, failed ad rendering, incomplete churn follow-up, and revoked permission. Record expected durations, keys, counts, denominators, exclusions, and serving outcomes. Check conservation of additive totals and recomputation of nonadditive distinct counts. Reconcile dashboard filters with independent calculations. A plausible visual is not evidence of correct sessionization or attribution. Include negative fixtures demonstrating that forbidden fields and ineligible recommendations are rejected, not simply omitted from the happy-path demonstration.

Assign operators and stop conditions for stale data, schema drift, exclusion spikes, lag, and privacy failures. Retain the last accepted report with visible freshness when publication fails. Version collector contracts, transformations, metric definitions, models, and evidence together, and exercise rollback without replaying data that must remain deleted. Documentation checks do not establish throughput, lawful processing, or production erasure completion. Those remain deployment acceptance activities requiring named owners, explicit evidence, and an agreed response when an acceptance condition fails.

## Fabric capability refresh (verified 2026-12-04)

This section adds the Power BI authoring, distribution and consumption capabilities to the media audience scenario. Content, programming and marketing teams consume the same audience and engagement models in different places (the web, Teams, Outlook, a phone, Excel), and the 2026 releases change how those reports are built and delivered. It describes a proposed design on synthetic audience data: nothing here was executed in Fabric, and status labels come from Microsoft Learn and the Power BI monthly update pages as of 2026-12-04. Preview items are labelled as preview. Walkthrough for the whole section: [Semantic models, Direct Lake and reports](../tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/README.md).

!!! info "Third-party references - publicly sourced, good-faith comparison"
    This section names a non-Microsoft product (IBM Netezza) only as a driver example. That information is drawn from Microsoft's publicly available documentation and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric perspective and does not claim authority over any third-party product; verify against the vendor's current documentation.

### 1. Build audience reports faster and more accessibly

**Outcome.** Analysts build the subscriber, retention and content-performance pages with fewer clicks, a consistent look, and accessible defaults, so the executive deck and the programming dashboard share one visual language.

- **Modern visual defaults and customizable theme formatting panes (GA).** Learn's monthly entries from March to July 2026 call this preview, and the August 2026 entry calls it GA, so the later entry wins. Tooltip sentence options, plot-area background and slicer colors are grouped under this parent.
- **Visual style presets, list slicer modes, date picker defaults and high-contrast conditional icons (GA, November 2026).**
- **Visual calculations, including small multiples, and custom totals (GA).** Custom totals "None and Average" were also GA in May 2026 after a March preview. Use visual calculations for running totals and per-title ranks without adding model measures.
- **Input slicer (GA).** Filter or enter values on numeric columns, with conditional formatting, for what-if inputs such as a target churn rate.
- **Card visual trend charts, Gantt updates and the table or matrix filter action button (public preview, November 2026).** Do not put preview visuals on an executive page that must be stable.
- **Report ribbon on the web, on-object interaction updates and the design ribbon (mixed).** The design ribbon is GA; the other two are preview.
- **Azure Maps visual updates (GA)** for markers, the formatting pane, reference layers, selections and the style picker, which help audience-by-region maps.
- **DAX user-defined functions (GA from the June 2026 release).** Reusable measures such as a retention-cohort calculation can be defined once; the model needs compatibility level 1702 or higher, and recursion and overloading are not supported. Canonical page: [DAX user-defined functions](../features/dax-user-defined-functions.md).

**Prerequisites.** Power BI Desktop at the matching monthly release. **Verify.** Open a sample report in the current Desktop release, switch the theme, and confirm presets, input slicer and visual calculations render; confirm preview visuals are labelled in the page notes.

Coverage rows: `analytics-pbi-modern-visual-defaults-themes`, `analytics-pbi-visual-style-presets-slicers-accessibility`, `analytics-pbi-visual-calculations-custom-totals`, `analytics-pbi-input-slicer`, `analytics-pbi-report-authoring-preview-items`, `analytics-pbi-report-ribbon-on-object-web`, `analytics-pbi-azure-maps-visual-updates`, `analytics-pbi-dax-user-defined-functions`.

### 2. Author with AI assistance, within governance

**Outcome.** Report authors describe the page they want and review what an agent produces, instead of building every visual by hand.

- **Agentic authoring (GA).** Agentic experiences, the Skills for Fabric report skill and custom visuals are GA, and they supersede the June "AI-powered report authoring agent skills" preview item. The report skill needs Skills for Fabric installed; skills are static instruction files that an AI coding tool follows, so review every change it proposes. Overview: [Skills for Microsoft Fabric](https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-overview).
- **Remote Power BI Authoring MCP server and Microsoft 365 Copilot in Power BI (public preview).** The authoring-side MCP server lets an agent edit a report; it acts with the caller's permissions. The consumption-side Fabric IQ MCP server and Fabric IQ in Microsoft 365 Copilot are covered with the AI capabilities in the fraud use case.
- **Copilot within reports (GA).** Copilot summary and narrative, Explore, mobile Copilot, and the control for which semantic models Copilot may use ("Prepped for AI" was renamed "Approved for Copilot" in January 2026). Embedding the Copilot narrative visual in customer-facing apps is preview. **Standalone and app-scoped Copilot are deprecated and end by January 2027**, with Fabric IQ in Microsoft 365 Copilot as the replacement, so do not build new designs on them.

**Prerequisites.** Skills for Fabric installed for the report skill, tenant Copilot settings, and a decision on which models are approved for Copilot. **Verify.** An agent-generated page is reviewed against the model (field names, measures), no confidential columns appear, and a user without model access sees nothing.

Coverage rows: `analytics-pbi-agentic-authoring-skills`, `analytics-pbi-remote-authoring-mcp-m365-copilot`, `analytics-pbi-copilot-in-reports`.

### 3. Distribute to the people who need it, where they already work

**Outcome.** A programming executive reads the weekly audience summary in Teams, a regional sales lead in Outlook, a field team on a phone, and an analyst in Excel, without anyone exporting stale files.

- **Org apps (GA).** A Fabric item with up to 25 audiences, CI/CD support and mobile; they coexist with workspace apps, can include Fabric Apps (preview) and notebooks, do not support single sign-on for custom visuals, and audiences exist only in new apps. The November 2026 updates (drag-and-drop navigation, multitasking, convert to audiences, embed in SharePoint) are GA, while the Apps page updates are "coming soon" and should not be promised.
- **Paginated reports (GA), including in org apps.** Use them for fixed-layout deliverables such as ad-sales invoices and affiliate statements. Subscriptions are not supported inside org apps. Canonical page: [Paginated reports](../features/paginated-reports.md).
- **Scorecards and metrics (GA).** Track audience goals with connected goals. Scorecards cannot be included in org apps, and **scorecard Hierarchies and the Heatmap view were retired on 2026-04-15**, so do not design around them. Canonical page: [Scorecards and metrics](../features/scorecards-metrics.md).
- **Power BI in Microsoft 365 (mixed).** Teams tabs and SharePoint Online embedding of workspace apps are GA; live visual sharing in Outlook on the web is preview; Teams preview cards are "coming soon".
- **OneDrive and SharePoint integration (GA)** to view, save and share PBIX files.
- **Subscriptions in org apps (public preview)**, subscription email delivery changes, and an Export to Excel row limit that is "coming soon" (not shipped).
- **Power BI mobile apps (GA)** with org app audiences, export to Excel, Copilot expansion and rotate view; the mobile page indicator is rolling out and flagged preview.
- **OneLake data in Excel (public preview).** The OneLake catalog is embedded in Excel for Windows and the modern Get Data experience reads OneLake tables directly; neither Learn article carries a stage label, so treat it as preview.

**Prerequisites.** Permissions on the semantic model for each audience (an org app audience does not grant data access by itself) and the tenant setting that allows the integration. **Verify.** A user in one audience sees only that audience's pages; a user outside the audience sees nothing; the Teams tab and mobile view open the same report.

Coverage rows: `analytics-pbi-org-apps`, `analytics-pbi-org-apps-nov-2026`, `analytics-pbi-paginated-reports`, `analytics-pbi-scorecards-metrics`, `analytics-pbi-teams-sharepoint-outlook`, `analytics-pbi-onedrive-sharepoint-integration`, `analytics-pbi-subscriptions-export`, `analytics-pbi-mobile-apps`, `analytics-spark-excel-onelake-get-data`.

### 4. Connect to more sources with fewer driver surprises

**Outcome.** Audience data comes from several systems, and the connector layer is changing under the report.

- **New Power Query experience toggle from Get Data (public preview).**
- **Connectivity previews (public preview):** the new Get Data experience, the Outlook Mail connector and Data Privacy Firewall query patterns. All three are flagged "currently in preview".
- **ODBC to ADBC driver transition (GA).** Supported connectors move from ODBC to ADBC drivers. The drivers are available to validate before they become the default, so test refreshes against a copy first. The built-in Netezza ODBC driver was deprecated in April 2026 and the IBM Netezza ODBC driver reached GA in March 2026; Netezza is a non-Microsoft product named here only as a driver example.

**Verify.** A scheduled refresh of a copy of the model succeeds with the new driver, and row counts and a column checksum match the previous driver's output.

Coverage rows: `analytics-pbi-power-query-new-experience`, `analytics-pbi-connectivity-previews`, `analytics-pbi-odbc-to-adbc-transition`.

### 5. Maps in sovereign clouds (note only)

Azure Maps support in Azure Government (GCC and GCC High) is GA per the Power BI monthly update. The commercial documentation does not establish a FedRAMP or other compliance posture for this repository, so treat it as an availability note, not a control. Coverage rows: `analytics-pbi-azure-maps-sovereign`.

---

## References

- [Microsoft Fabric Eventstream Documentation](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/event-streams/overview)
- [Eventhouse KQL Best Practices](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/eventhouse)
- [COPPA Rule (16 CFR Part 312)](https://www.ftc.gov/legal-library/browse/rules/childrens-online-privacy-protection-rule-coppa)
- [GDPR Article 17 - Right to Erasure](https://gdpr-info.eu/art-17-gdpr/)
- [Direct Lake Mode in Power BI](https://learn.microsoft.com/en-us/power-bi/enterprise/directlake-overview)
- [Delta Lake Deletion Vectors](https://docs.delta.io/latest/delta-deletion-vectors.html)
