---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Real-Time Hub — Event Discovery and Sharing
type: feature
---
# 📡 Real-Time Hub — Event Discovery and Sharing

<div align="center" markdown>

**Centralized Event Catalog for Microsoft Fabric**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-04-21` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Verified **2026-12-04** on Microsoft Learn. Commercial documentation does not establish GCC or FedRAMP availability.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Real-Time hub: streams, data sources, Fabric events, Azure events | **GA** | [Real-Time hub overview](https://learn.microsoft.com/fabric/real-time-hub/real-time-hub-overview) | Capacity with Fabric enabled |
| Azure Event Hubs, IoT Hub, Service Bus, Event Grid sources | **GA** | [Supported sources](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) | Per-connector prerequisites |
| Kafka, Confluent Cloud, Amazon MSK, Kinesis, Google Pub/Sub | **GA** (unlabelled in the index) | same | Third-party platforms; see [Eventstream connectors](eventstream-connectors-and-processing.md) |
| Database CDC sources (Azure SQL, SQL MI, SQL VM, PostgreSQL, MySQL, Cosmos DB, MongoDB) | **GA** (unlabelled in the index) | same | Oracle CDC is preview; DeltaFlow is preview |
| Fabric capacity overview events | **GA** (August 2026) | [Overview events](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-overview-events) | Provisioned capacity only |
| Fabric capacity operation events | Public preview | [Operation events](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-fabric-capacity-operation-events) | No Git or deployment pipelines |
| Business events: consume in Eventstream via Real-Time hub | **GA** (November 2026) | [Business events source](https://learn.microsoft.com/fabric/real-time-hub/add-source-business-events) | Consumer in the Event Schema Set's region |
| Event Schema Registry | **GA** (September 2026) | [Business events overview](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview) | Same-region consumers |
| Workspace private links for Azure, Fabric and business events | See Learn page | [Workspace private links](https://learn.microsoft.com/fabric/real-time-hub/workspace-private-links-real-time-events) | A private link on the Event Schema Set's workspace can block cross-workspace use |

Hands-on walkthrough: [Eventstream sources, processing and destinations](../tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md) (created by the tutorial lanes).

### Adding an event source (portal)

1. Open **Real-Time hub** and select **Add data** (or **Get events**).
2. Choose the source (for example Azure Event Hubs) and the connection details. For Azure Event Hubs, authentication with the workspace identity is in public preview; see the [Event Hubs source article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-event-hubs) for the options available to you.
3. Preview data to confirm the schema, then choose **Create eventstream** or **Set alert**.

---

## 🎯 Overview

Real-Time Hub is a **centralized event catalog** in Microsoft Fabric that makes all streaming data discoverable, shareable, and consumable across the organization. Instead of creating point-to-point Eventstream connections, teams publish events to the Real-Time Hub where other teams can browse, subscribe, and build derived streams.

Think of Real-Time Hub as a "marketplace" for streaming data — just as OneLake Catalog indexes batch data, Real-Time Hub indexes real-time event sources.

### Where Real-Time Hub Fits

```mermaid
flowchart LR
    subgraph Sources["📡 Event Producers"]
        IOT["IoT Devices"]
        DB["Database CDC"]
        APP["Applications"]
        AZ["Azure Events"]
    end

    subgraph Hub["🏠 Real-Time Hub"]
        CAT["Event Catalog"]
        TOP["Managed Topics"]
        DER["Derived Streams"]
    end

    subgraph Consumers["🎯 Event Consumers"]
        ES["Eventstreams"]
        EH["Eventhouse (KQL)"]
        DA["Data Activator"]
        LH["Lakehouse"]
    end

    Sources --> Hub --> Consumers

    style Hub fill:#8E44AD,stroke:#6C3483,color:#fff
```

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Event Catalog** | Browse all available event sources across the tenant |
| **Data Streams** | Eventstream-managed streams available for consumption |
| **Microsoft Sources** | Azure Event Hubs, IoT Hub, Service Bus, Event Grid, Azure SQL DB / SQL MI / SQL Server VM / PostgreSQL / MySQL / Cosmos DB / MongoDB CDC |
| **Fabric Events** | Workspace item events (job completion, refresh, pipeline runs) |
| **External Events** | Google Cloud Pub/Sub, Amazon Kinesis, Confluent Kafka |
| **Derived Streams** | Create filtered/transformed views of existing streams |
| **Cross-Workspace** | Share streams across workspaces and capacities |
| **Set Alert** | Connect to Data Activator directly from the Hub |
| **Preview** | View live event data before subscribing |

---

## 🏗️ Architecture

### Component Architecture

```mermaid
flowchart TB
    subgraph RTHub["📡 Real-Time Hub"]
        subgraph Sources["Event Sources"]
            DS["Data Streams<br/>(Eventstream outputs)"]
            MS["Microsoft Sources<br/>(Event Hubs, IoT Hub, CDC)"]
            FE["Fabric Events<br/>(job runs, refreshes)"]
        end

        subgraph Catalog["Event Catalog"]
            DISC["Discovery &<br/>Search"]
            PREV["Data Preview"]
            META["Metadata &<br/>Schema"]
        end

        subgraph Actions["Consumer Actions"]
            ES["Create Eventstream"]
            EH["Send to Eventhouse"]
            DA["Set Alert"]
            LH["Send to Lakehouse"]
        end
    end

    Sources --> Catalog --> Actions

    style RTHub fill:#F5EEF8,stroke:#8E44AD
    style Catalog fill:#D2B4DE,stroke:#8E44AD
```

### Three Event Categories

| Category | Source | Examples | Latency |
|----------|--------|----------|---------|
| **Data Streams** | Eventstream outputs | Slot events, weather readings, IoT telemetry | Sub-second |
| **Microsoft Sources** | Azure services | Event Hubs, IoT Hub, SQL DB CDC, Cosmos DB CDC | Seconds |
| **Fabric Events** | Fabric internal | Pipeline completed, Notebook failed, Refresh finished | Seconds |

---

## ⚙️ Event Sources

### Data Streams (Eventstream Outputs)

Any Eventstream output is automatically available in the Real-Time Hub:

```
Eventstream: casino-slot-events
  Input: Azure Event Hub (casino-events-hub)
  Output 1: Eventhouse (slot_analytics)     → appears in Real-Time Hub
  Output 2: Lakehouse (lh_bronze)           → appears in Real-Time Hub
```

### Microsoft Sources

Connect directly from the Hub:

| Source | Event Type | Use Case |
|--------|-----------|----------|
| **Azure Event Hubs** | Custom events | Application telemetry, IoT |
| **Azure IoT Hub** | Device telemetry | Sensor data, equipment monitoring |
| **Azure SQL Database** | CDC events | Transaction changes |
| **Azure Cosmos DB** | CDC | Document updates |
| **Azure Blob Storage** | Blob events | File arrival triggers |

### Fabric Events

Monitor Fabric platform activity:

| Event | Trigger | Use Case |
|-------|---------|----------|
| **Pipeline Run Completed** | Pipeline finishes (success/fail) | Trigger downstream processing |
| **Notebook Run Completed** | Notebook execution ends | Alert on failures |
| **Dataset Refresh Completed** | Semantic model refresh | Validate data freshness |
| **Lakehouse Table Updated** | Delta table modified | Trigger incremental processing |

### Connecting a Source

1. Open **Real-Time Hub** from the left nav
2. Click **+ Get events**
3. Select source type (Event Hub, IoT Hub, etc.)
4. Configure connection:
   ```
   Source: Azure Event Hub
   Event Hub namespace: casino-events.servicebus.windows.net
   Event Hub name: slot-events
   Consumer group: $Default
   Authentication: Shared Access Key
   ```
5. Preview data to verify schema
6. Choose destination: Create Eventstream, Send to Eventhouse, or Set Alert

---

## 🔄 Streams and Topics

### Derived Streams

Create filtered views of existing streams for specific consumers:

```
Parent stream: casino-slot-events (all machines, all casinos)

Derived stream 1: casino-a-high-value
  Filter: casino_id = "CASINO-A" AND coin_in > 1000

Derived stream 2: jackpot-events
  Filter: event_type = "JACKPOT"

Derived stream 3: compliance-monitoring
  Filter: amount >= 3000
```

### Stream Sharing

Share streams across workspaces:

```
Real-Time Hub → Stream → Share
  Share with:
    ☑ casino-floor-ops-workspace (Read)
    ☑ casino-compliance-workspace (Read)
    ☑ casino-analytics-workspace (Read)
```

---

## 🎰 Casino Implementation

### Casino Floor Event Topology

```mermaid
flowchart TB
    subgraph Floor["🏢 Casino Floor"]
        SM["Slot Machines"]
        TG["Table Games"]
        SEC["Security Cameras"]
        POS["POS Systems"]
    end

    subgraph Hub["📡 Real-Time Hub"]
        S1["slot-events stream"]
        S2["table-game-events stream"]
        S3["security-events stream"]
        S4["pos-events stream"]
        D1["high-value-slots<br/>(derived)"]
        D2["jackpot-events<br/>(derived)"]
        D3["compliance-events<br/>(derived)"]
    end

    subgraph Consumers["🎯 Consumers"]
        OPS["Floor Ops<br/>Dashboard"]
        COMP["Compliance<br/>Monitoring"]
        AI["AI/ML<br/>Models"]
        STORE["Lakehouse<br/>Storage"]
    end

    SM --> S1
    TG --> S2
    SEC --> S3
    POS --> S4
    S1 --> D1 --> OPS
    S1 --> D2 --> OPS
    S1 --> D3 --> COMP
    S1 --> AI
    S1 --> STORE
    S2 --> STORE
```

### Available Streams in Hub

| Stream | Source | Schema | Consumers |
|--------|--------|--------|-----------|
| `casino-slot-events` | Event Hub | machine_id, event_type, coin_in, coin_out, timestamp | All teams |
| `casino-table-events` | Event Hub | table_id, game_type, bet, payout, timestamp | Analytics |
| `casino-security-alerts` | IoT Hub | camera_id, alert_type, confidence, timestamp | Security |
| `jackpot-events` | Derived | machine_id, amount, player_id | VIP Services |
| `compliance-cash-events` | Derived | player_id, amount, transaction_type | Compliance |
| `fabric-pipeline-events` | Fabric Events | pipeline_name, status, duration | DataOps |

---

## 🏛️ Federal Implementation

### Multi-Agency Event Hub

| Agency | Stream | Source | Refresh |
|--------|--------|--------|---------|
| **NOAA** | `noaa-weather-observations` | Event Hub (MADIS feed) | Real-time |
| **NOAA** | `noaa-severe-alerts` | Derived (severity ≥ Warning) | Real-time |
| **EPA** | `epa-continuous-monitoring` | IoT Hub (CEMS sensors) | Real-time |
| **EPA** | `epa-aqi-exceedance` | Derived (AQI > 100) | Real-time |
| **DOI** | `usgs-earthquake-events` | Event Hub (USGS feed) | Real-time |
| **DOI** | `usgs-significant-quakes` | Derived (magnitude ≥ 4.0) | Real-time |
| **USDA** | `usda-market-prices` | Event Hub | Every 5 min |
| **DOT/FAA** | `faa-flight-delays` | Event Hub (SWIM feed) | Real-time |

### Cross-Agency Data Sharing

```
Real-Time Hub enables agencies to share event streams:

NOAA severe-weather-alerts → shared with:
  - DOT/FAA (flight impact assessment)
  - USDA (crop impact monitoring)
  - EPA (air quality correlation)
  - DOI (natural disaster response)
```

---

## ⚠️ Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **Preview status** | Fabric capacity operation events are public preview; the rest of the hub is GA (see the availability table) | Use GA features for production |
| **Derived Stream Limits** | Limited transform operations in derived streams | Use full Eventstream for complex transforms |
| **Cross-Tenant** | Cannot share streams across tenants | Use Event Hub as intermediary |
| **Retention** | Event data retention depends on the source (Event Hub: 1-90 days) | Archive to Lakehouse for long-term |
| **Schema registry** | Event Schema Registry / Event Schema Sets are GA (September 2026) and hold business event schemas; consumers must be in the same region as the Event Schema Set | See [Real-Time Intelligence](real-time-intelligence.md#business-events) |

---

## 📚 References

| Resource | URL |
|----------|-----|
| Real-Time Hub Overview | https://learn.microsoft.com/fabric/real-time-hub/real-time-hub-overview |
| Get Events | https://learn.microsoft.com/fabric/real-time-hub/get-started-real-time-hub |
| Fabric Events | https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-events |
| Microsoft Sources | https://learn.microsoft.com/fabric/real-time-hub/supported-sources |

---

## 📊 Capacity Events in Real-Time Hub { #capacity-events-in-real-time-hub-preview }

Real-Time hub exposes two capacity event groups with **different stages** (verified 2026-12-04):

| Event group | Stage | Official source |
|---|---|---|
| Fabric capacity overview events (`Microsoft.Fabric.Capacity.Summary` every 30 seconds, `Microsoft.Fabric.Capacity.State` on state change) | **GA** (August 2026) | [Capacity overview events](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-overview-events) |
| Fabric capacity operation events (`Microsoft.Fabric.CapacityOperationEvents.Operation`, one event per operation that consumes CUs) | **Public preview** | [Capacity operation events](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-fabric-capacity-operation-events) |

### How it works

1. In **Real-Time hub**, select **Fabric events**, then **Fabric capacity overview events**.
2. Choose **Create eventstream** or **Set alert**; alerts can start from a capacity alert template.
3. Route events to an Eventhouse for history (the stream is real time and does not backfill, so start storing early) or to Activator for alerts on throttling state changes.
4. For operation events, add **Fabric capacity operation events** as an eventstream source and select the capacity (capacity admin role required).

### Considerations

- Overview events report provisioned-capacity utilization only; on-demand billing consumption is not included.
- Delivery is best effort: duplicates and, rarely, missing events can occur. Remove duplicates with `summarize take_any(*) by windowStartTime, windowEndTime, capacityId`.
- State events emit only on a change in status, so long gaps are normal.
- Operation events do not support CI/CD (Git integration and deployment pipelines), and consumers must be in the same region as the source.

### Casino and federal use cases (illustrative)

Alert when a shared capacity enters interactive delay, correlate CU spikes with synthetic batch workloads, and build per-workspace consumption views for chargeback discussions.

---

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) — Eventstreams and Eventhouse for analytics
- [Data Activator](data-activator.md) — Alerting triggered from Real-Time Hub events
- [Data Sharing & Federation](../best-practices/data-sharing-federation.md) — Cross-workspace sharing
- [Architecture](../architecture.md) — System architecture

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Real-Time Intelligence, Platform
> - **Classification**: Internal
> - **Next Review**: 2026-07-21
