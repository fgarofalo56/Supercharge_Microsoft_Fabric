---
hero: assets/heroes/healthcare.svg
hero_alt: Real-time IT operations monitoring for a federal health and benefits enterprise
type: feature
---
# Real-Time IT Operations Monitoring (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. No real VA systems, facilities, telemetry, or personnel are represented, and nothing in this demo should be read as a statement about the performance of any real system.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in with an identity that holds "Azure Event Hubs Data Sender" on the hub
    az login

    # 2. Preview the events locally (no Azure calls)
    python scripts/va_ai/itops_producer.py --dry-run --minutes 1 --rate 2

    # 3. Stream to your Event Hub (Entra auth only, bounded run)
    export VA_ITOPS_NAMESPACE=<your-namespace>.servicebus.windows.net
    python scripts/va_ai/itops_producer.py --hub va-itops --rate 5 --minutes 15
    ```
    **Then wire Real-Time Intelligence in your own workspace:** create Eventstream `es_va_itops` with the Event Hub `va-itops` as source, Eventhouse `eh_va_itops` with a KQL database as destination, run the KQL in [Implementation in Fabric](#implementation-in-fabric), build Real-Time Dashboard `rtd_va_itops` from the tile queries, and add the Activator rule "Error rate above 5%" with a Teams action. No connection strings or keys are used anywhere; the producer authenticates with `DefaultAzureCredential`.

## Executive Summary

Large enterprise IT organizations that serve clinicians, beneficiaries, and benefits staff run dozens of interdependent services: electronic health records, scheduling, pharmacy, identity, telehealth, claims, payments, and public-facing portals. When one of them degrades at one site, the people affected notice long before a weekly report does. The goal of this showcase is to shrink the time between "error rate started climbing" and "the right person knows" from minutes or hours to seconds, using only Microsoft Fabric Real-Time Intelligence.

The demo streams synthetic service-health events through an Azure Event Hub into a Fabric Eventstream, lands them in an Eventhouse, and surfaces them in a Real-Time Dashboard that refreshes every few seconds. A Fabric Activator rule watches the per-service error rate and posts to Microsoft Teams when it crosses 5%. Everything is reproducible: the event generator is seeded, the batch dataset is pinned to September 2026, and the producer is capped so it can never run unbounded.

What the audience sees in a ten-minute walkthrough:

1. A live dashboard of eight services across twenty synthetic facility codes, with latency percentiles and error-rate trends.
2. A degradation episode appearing on one service at one facility, with the error-rate tile turning red.
3. The Activator rule firing and a Teams message arriving with the service, facility, and measured error rate.
4. The same KQL functions reused for ad hoc investigation and for a Power BI report over the Eventhouse.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Enterprise IT operations (synthetic) |
| **Services modelled** | EHR, Benefits Portal, Claims Processing, Pharmacy, Scheduling, Identity, Telehealth, Payments |
| **Facilities** | 20 synthetic codes (`F0001` to `F0020`) in 6 synthetic regions |
| **Fabric workloads** | Eventstream, Eventhouse (KQL database), Real-Time Dashboard, Activator, optional Power BI |
| **Event rate** | 1 to 50 events/second from the producer; 50,000 events in the batch dataset |
| **Auth** | Microsoft Entra ID (`DefaultAzureCredential`); no shared keys |
| **Alert** | Error rate above 5% for a service/facility, delivered to Teams |

---

## Business Context

IT operations teams in large public-sector health and benefits organizations face a familiar pattern. Monitoring data is plentiful but fragmented: application logs in one tool, infrastructure metrics in another, service-desk tickets in a third. Each tool has its own alerting, and none of them can answer a cross-cutting question such as "which services at which sites have degraded in the last fifteen minutes, and are they related?"

Real-Time Intelligence addresses this by treating operational telemetry as a first-class stream. Events are ingested once, retained in a columnar store optimized for time-series queries, and queried with KQL, the same language used by Azure Monitor and Microsoft Sentinel. The same store feeds dashboards, alerts, and downstream analytics, so the numbers on the wall, in the Teams message, and in the report agree.

The demo focuses on three operational questions:

- **Is anything degrading right now?** Per-service error rate and latency over a sliding window.
- **Where is it happening?** Breakdown by facility and region, so a site-specific network or deployment issue is distinguishable from a global one.
- **Has it become an incident?** An `incident_flag` on the most severe events, and an incident-rate function that tracks how often degradation escalates.

---

## Architecture

```mermaid
flowchart LR
    P["Producer<br/>scripts/va_ai/itops_producer.py<br/>(Entra auth)"] --> EH["Event Hub<br/>va-itops"]
    EH --> ES["Eventstream<br/>es_va_itops"]
    ES --> EVH["Eventhouse eh_va_itops<br/>KQL DB table ItOpsEvents"]
    EVH --> RTD["Real-Time Dashboard<br/>rtd_va_itops"]
    EVH --> ACT["Activator rule<br/>Error rate above 5%"]
    ACT --> TEAMS["Microsoft Teams"]
    EVH -.-> PBI["Power BI report<br/>(optional)"]
```

### Component Roles

| Component | Name | Role |
|-----------|------|------|
| Producer | `itops_producer.py` | Replays a seeded synthetic event stream at a capped rate; batches sends |
| Event Hub | `va-itops` | Durable ingest buffer; accessed with the Event Hubs Data Sender role |
| Eventstream | `es_va_itops` | Connects the hub to the Eventhouse; can apply light transformations |
| Eventhouse | `eh_va_itops` | KQL database holding table `ItOpsEvents` and reusable functions |
| Real-Time Dashboard | `rtd_va_itops` | Auto-refreshing tiles over KQL queries |
| Activator | rule "Error rate above 5%" | Evaluates the stream and triggers a Teams action |

### Why Event Hubs in front of the Eventstream

Fabric Eventstream supports custom endpoints, but an Event Hub source is the closer analogue of how many production telemetry pipelines are built: multiple producers, replay, and consumer groups. It also lets the demo show Entra-only authentication end to end. The producer holds no secret; the signed-in identity is granted the sender role, and the Eventstream connects with its own workspace-level connection.

---

## Synthetic Data Model

Each event describes one service-health observation. The generator (`data_generation/generators/va/itops_events.py`) produces the same schema in batch and streaming modes.

| Field | Type | Description |
|-------|------|-------------|
| `event_id` | string | Sequential synthetic identifier, `evt-000000001` style |
| `event_time` | string (UTC ISO 8601) | Event timestamp, `Z` suffix |
| `service` | string | One of eight modelled services |
| `facility_id` | string | Synthetic facility code `F0001` to `F0020` |
| `region` | string | One of six synthetic regions |
| `severity` | string | `Info`, `Warning`, `Error`, `Critical` |
| `latency_ms` | int | Observed request latency |
| `error_rate` | float (0 to 1) | Share of failed requests in the observation |
| `incident_flag` | bool | True for the most severe events |

Distributions are chosen to be plausible, not to represent any real system. Baseline latency is log-normal around a per-service median (identity is fastest, claims processing slowest), and baseline error rate is a heavily right-skewed Beta distribution capped below 4.5%. Traffic is weighted toward the EHR and scheduling services.

**Degradation episodes.** Roughly once per five hundred events, an episode begins: one service at one facility has most of its traffic degraded for 80 to 200 events. Degraded events draw an error rate between 6% and 35% and have their latency multiplied by 2x to 6x. Severity is derived from the measured values, so episodes surface as `Error` events (error rate above 5%) and `Critical` events (above 20%), the latter setting `incident_flag`.

**Determinism.** Both modes use numpy `default_rng(seed)`. The batch build writes `va_itops_events.parquet` over the pinned window 2026-09-01 to 2026-09-30 and never reads the wall clock. The streaming iterator, `iter_events(seed, start, rate_per_sec)`, produces identical content for a seed and only differs in timestamps, which start at the current time unless `start` is supplied.

### Producer Safety Rails

The producer is designed so a demo cannot accidentally become a load test or an unbounded spend:

- `--minutes` is required and capped at 120.
- `--rate` is capped at 50 events/second.
- `--dry-run` prints JSON lines and never creates a credential or contacts Azure.
- Events are sent in batches, one per second; Ctrl+C stops the loop, closes the client, and prints a count summary.
- There is no connection-string option. Only Entra authentication is supported.

---

## Implementation in Fabric

### Step 1: Eventhouse table

Create Eventhouse `eh_va_itops` and a KQL database, then run:

```kql
// Raw events; one row per synthetic service-health observation
.create table ItOpsEvents (
    event_id: string,
    event_time: datetime,
    service: string,
    facility_id: string,
    region: string,
    severity: string,
    latency_ms: int,
    error_rate: real,
    incident_flag: bool
)

// Retain two weeks of hot data for the demo
.alter table ItOpsEvents policy retention softdelete = 14d recoverability = disabled

// Map the JSON produced by the producer onto table columns
.create table ItOpsEvents ingestion json mapping 'ItOpsEventsMapping'
'['
'{"column":"event_id","path":"$.event_id","datatype":"string"},'
'{"column":"event_time","path":"$.event_time","datatype":"datetime"},'
'{"column":"service","path":"$.service","datatype":"string"},'
'{"column":"facility_id","path":"$.facility_id","datatype":"string"},'
'{"column":"region","path":"$.region","datatype":"string"},'
'{"column":"severity","path":"$.severity","datatype":"string"},'
'{"column":"latency_ms","path":"$.latency_ms","datatype":"int"},'
'{"column":"error_rate","path":"$.error_rate","datatype":"real"},'
'{"column":"incident_flag","path":"$.incident_flag","datatype":"bool"}'
']'
```

### Step 2: Eventstream

Create Eventstream `es_va_itops`. Add an Azure Event Hubs source pointing at hub `va-itops` (use a consumer group dedicated to Fabric, for example `fabric`), set the data format to JSON, and add the Eventhouse destination targeting table `ItOpsEvents` with the mapping above. Use the "Event processing before ingestion" mode only if you want to filter or rename fields; the schema already matches.

### Step 3: Reusable functions

PascalCase functions keep dashboard tiles, the Activator rule, and ad hoc queries consistent.

```kql
// Per-service, per-facility health over a lookback window
.create-or-alter function with (docstring = "Service health by facility", folder = "VaItOps")
ServiceHealth(lookback: timespan = 15m)
{
    ItOpsEvents
    | where event_time > ago(lookback)                 // filter first
    | summarize
        Events = count(),
        AvgErrorRate = round(avg(error_rate), 4),
        P95LatencyMs = percentile(latency_ms, 95),
        Incidents = countif(incident_flag)
        by service, facility_id, region
    | extend Status = case(
        AvgErrorRate > 0.05, "Degraded",
        AvgErrorRate > 0.03, "Watch",
        "Healthy")
}

// Share of events that escalated to an incident, in time bins
.create-or-alter function with (docstring = "Incident rate over time", folder = "VaItOps")
IncidentRate(lookback: timespan = 1h, bin_size: timespan = 1m)
{
    ItOpsEvents
    | where event_time > ago(lookback)
    | summarize
        Events = count(),
        Incidents = countif(incident_flag)
        by Bin = bin(event_time, bin_size), service
    | extend IncidentRatePct = round(100.0 * Incidents / Events, 2)
}
```

### Step 4: Real-Time Dashboard `rtd_va_itops`

Create a Real-Time Dashboard on the KQL database and set auto refresh to 10 seconds with a minimum interval of 10 seconds. Add a time-range parameter and a `service` multi-select parameter. Suggested tiles:

**Tile 1: Error rate by service (time chart)**

```kql
// Error rate per service per minute; filter on time and service early
ItOpsEvents
| where event_time between (_startTime .. _endTime)
| where service in (_service) or isempty(_service)
| summarize ErrorRate = avg(error_rate) by bin(event_time, 1m), service
| render timechart
```

**Tile 2: Services needing attention (table)**

```kql
// Reuses the shared function; only non-healthy rows
ServiceHealth(15m)
| where Status != "Healthy"
| order by AvgErrorRate desc
| project service, facility_id, region, AvgErrorRate, P95LatencyMs, Status
```

**Tile 3: P95 latency by region (column chart)**

```kql
ItOpsEvents
| where event_time > ago(30m)
| summarize P95LatencyMs = percentile(latency_ms, 95) by region
| order by P95LatencyMs desc
| render columnchart
```

**Tile 4: Incident rate (stat and trend)**

```kql
// Incidents per 100 events, one-minute bins over the last hour
IncidentRate(1h, 1m)
| summarize IncidentRatePct = round(100.0 * sum(Incidents) / sum(Events), 2) by Bin
| order by Bin asc
| render timechart
```

Tip: put the "Services needing attention" table next to the error-rate chart. During an episode, the chart shows a spike and the table names the exact service and facility, which is the story most audiences remember.

### Step 5: Verify ingestion

After starting the producer, confirm rows are arriving:

```kql
ItOpsEvents
| summarize Events = count(), Latest = max(event_time)
```

At the default 5 events/second you should see roughly 300 new rows per minute with a `Latest` value within a few seconds of now. If counts stay at zero, check, in order: the sender role assignment on the hub, the Eventstream source status, the JSON mapping name, and whether the producer printed a send summary.

---

## Activator Rule: "Error rate above 5%"

Fabric Activator (see the [Data Activator feature guide](../../features/data-activator.md)) turns the stream into actions without custom code.

1. In Eventstream `es_va_itops`, add an Activator destination, or create the rule from the Real-Time Dashboard tile **Services needing attention** using "Set alert".
2. Group the object by `service` and `facility_id` so each combination is tracked independently and a degraded EHR at one site does not mask a healthy EHR elsewhere.
3. Define the property `error_rate` and the condition **Becomes greater than 0.05**. If you alert from the dashboard tile instead, use `AvgErrorRate` from `ServiceHealth(5m)`, which smooths single noisy observations.
4. Set the action to **Send a Teams message** to a demo channel. Include `service`, `facility_id`, `region`, and `error_rate` in the message so the recipient has context without opening a dashboard.
5. Configure a cooldown of a few minutes to avoid repeated messages for the same episode.

Because degradation episodes draw error rates between 6% and 35%, the rule fires reliably within a minute or two of starting the producer at the default rate. The baseline error rate is capped below 4.5%, so there are no false positives from healthy traffic. For more guidance on thresholds and noise reduction, see [Alerting with Data Activator](../../best-practices/alerting-data-activator.md).

---

## Power BI and Dashboard Visualizations

The Real-Time Dashboard is the primary surface. For audiences who live in Power BI, two optional additions work well.

**Power BI report over the Eventhouse.** Connect Power BI Desktop to the KQL database with DirectQuery, import `ServiceHealth` as a query, and build a one-page report: a matrix of service by region colored by `Status`, a line chart of `AvgErrorRate` over time, and a card for total incidents. Use DirectQuery so the report reflects new events on refresh.

**Batch dataset for offline demos.** The batch mode writes `va_itops_events.parquet` with 50,000 events across September 2026. Load it into a lakehouse table to demonstrate historical trend analysis, month-over-month incident counts, or training data for anomaly detection (see [Anomaly Detection in Real-Time Intelligence](../../features/anomaly-detection-rti.md)). Because it uses the same schema, the KQL functions above work unchanged if you ingest it into `ItOpsEvents`.

| Visual | Source | Purpose |
|--------|--------|---------|
| Error rate time chart | Dashboard tile 1 | Spot episodes as they start |
| Attention table | Dashboard tile 2 | Name the affected service and facility |
| Latency by region | Dashboard tile 3 | Separate regional from global issues |
| Incident rate trend | Dashboard tile 4 | Track escalation over time |
| Status matrix | Power BI (optional) | Executive view of service by region |

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the architecture diagram and state plainly that all data is synthetic.
2. **Start the stream (1 min).** Run the producer for 15 minutes at 5 events/second. Show the verification query returning a growing count.
3. **Walk the dashboard (3 min).** Explain each tile and the shared KQL functions. Point out that filters apply before aggregation.
4. **Wait for an episode (2 min).** Episodes begin about once per 500 events, so at 5 events/second expect one every couple of minutes. Narrate the error-rate tile climbing.
5. **Show the alert (2 min).** Display the Teams message and map its fields back to the table row.
6. **Close (1 min).** Stop the producer with Ctrl+C and show the count summary. Mention that the run was bounded by design.

To make an episode appear sooner for a short slot, raise `--rate` toward 50 events/second; episode frequency is per event, so higher rates mean more episodes per minute.

---

## Cost and Operations Notes

- A single Event Hub namespace at the Basic or Standard tier and a small Fabric capacity are sufficient; the stream is a few hundred events per minute.
- Pause or delete the Eventstream and stop the producer after the demo; Eventhouse retention is set to 14 days so storage stays small.
- Use a dedicated consumer group for Fabric so other readers do not interfere.
- Keep the Event Hub reachable only to the identities that need it; the demo works with Entra role assignments alone, so local authentication (shared access keys) can be disabled on the namespace.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about the performance of any real system.

The U.S. Department of Veterans Affairs publicly describes its Office of Information and Technology (OIT) as the organization that provides IT services and operates enterprise technology across the Department, supporting health care delivery, benefits administration, and cemetery services. Public VA materials also describe efforts to modernize health record systems and to move services toward cloud and shared platforms. Readers who want program background should consult the official VA OIT pages and the VA Office of Inspector General and Government Accountability Office public reports on federal IT management, rather than infer anything from this synthetic demo.

Federal agencies generally operate under public frameworks relevant to operational monitoring, such as the NIST Cybersecurity Framework and NIST SP 800-53 continuous monitoring controls. Real-time operational telemetry like the pattern shown here is one way organizations can support such goals, but this showcase does not implement or attest to any compliance control.

---

## Related Documentation

- [Real-Time Intelligence](../../features/real-time-intelligence.md): Eventstream, Eventhouse, and KQL fundamentals
- [Real-Time Hub](../../features/real-time-hub.md): discovering and managing streams across the tenant
- [Data Activator](../../features/data-activator.md): rule authoring and actions
- [Alerting with Data Activator](../../best-practices/alerting-data-activator.md): threshold and noise-reduction guidance
- [Anomaly Detection in Real-Time Intelligence](../../features/anomaly-detection-rti.md): extending this demo beyond fixed thresholds
- [Monitoring and Observability](../../best-practices/monitoring-observability.md): platform-level monitoring patterns
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
