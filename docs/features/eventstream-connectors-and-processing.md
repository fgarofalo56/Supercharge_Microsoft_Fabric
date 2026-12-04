---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Eventstream Connectors, Processing and Private Networking
type: feature
---
# 🔌 Eventstream Connectors, Processing and Private Networking

<div align="center" markdown>

**Sources, Reference-Data Enrichment, Destinations and Private-Network Access for Real-Time Intelligence Eventstreams**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

An Eventstream connects **sources** to **destinations** and can transform events in between. This page is the connector-level companion to [Real-Time Intelligence](real-time-intelligence.md) and [Real-Time Hub](real-time-hub.md). It names third-party connectors (for example Cribl, Solace PubSub+, SAP Datasphere, Confluent Cloud, Amazon MSK and Kinesis, Google Cloud Pub/Sub) purely as factual connector names; Fabric supports them through documented connectors and makes no claim about them beyond that.

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Stage labels come from the [Eventstream supported sources index](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) and each connector article, verified **2026-12-04**. Commercial documentation does not establish GCC or FedRAMP availability.

### Sources

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| MQTT connector (TLS, mTLS, custom CA) | **GA** (August 2026 What's new; the connector article has no banner) | [Add MQTT source](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-mqtt) | **Discrepancy:** the supported-sources index still labels MQTT "(preview)". Single topic, MQTT V3 or V5, broker URL `ssl://`, `wss://` or `tcp://`, certificates as PEM in Azure Key Vault |
| Custom endpoint (Kafka or AMQP clients, connection string) | **GA** | [Custom endpoint](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-custom-app) | Counts toward the 11 combined sources and destinations limit |
| Azure Event Hubs source with workspace identity authentication | Public preview | [Event Hubs source](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-event-hubs) | Preview terms |
| Oracle Database CDC | Public preview | [Oracle CDC](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-oracle-database-change-data-capture) | Reachable Oracle source; private networking through connector virtual network injection |
| HTTP connector with pagination | Public preview (the index labels HTTP "(preview)") | [HTTP source](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-http) | Preview terms |
| Azure Data Explorer source | Public preview | [ADX source](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-data-explorer-database) | Needs an ADX database and table |
| Anomaly Detection events | Public preview | [Anomaly events source](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-anomaly-events) | Depends on the preview anomaly detector; see [Anomaly detection](anomaly-detection-rti.md) |
| Eventstream custom connector | Public preview | [Eventstream overview](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) | Preview terms |
| SAP Datasphere (Replication Flow to a Kafka endpoint) | **GA** (no preview label in the index; article has no banner) | [SAP Datasphere](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-sap-datasphere) | Premium Outbound Integration; target object name must equal the eventstream topic; "Delete All Before Loading" off; SASL_SSL PLAIN |
| Azure IoT Operations (data flow to a custom endpoint) | **GA** (no preview label) | [Azure IoT Operations to Fabric](https://learn.microsoft.com/azure/iot-operations/connect-to-cloud/howto-configure-fabric-real-time-intelligence) | Configured on the Azure IoT Operations side; Entra ID or SASL authentication |
| Sample data (Bicycles, Yellow Taxi, Stock Market, Buses, S&P 500, Semantic Model Logs) and real-time weather | **GA** | [Sample data](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-sample-data) | Best no-prerequisite way to demo streaming |
| Cribl (via Kafka endpoint, SASL OAUTHBEARER or PLAIN) | **GA** (index and article carry no preview label; earlier repo "Preview" stamp removed) | [Cribl](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-cribl) | No Git integration or deployment pipelines for an eventstream with this source; OAUTHBEARER needs Member or higher and a service principal as workspace Contributor |
| Solace PubSub+ (queue or topics, SMF `tcps://`) | **GA** (no preview label; earlier repo "Preview" stamp removed) | [Solace PubSub+](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-solace-pub-sub) | Broker public or reached through connector virtual network injection; TLS with a CA in the trusted list; Message VPN name required |

### Processing, destinations and networking

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Reference data enrichment (Join or SQL operator against a lakehouse Delta table) | Public preview | [Enrich with reference data](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/enrich-events-with-reference-data) | No column mapping or deletion vectors on the reference table; event stream must be the left join input |
| Multiple-schema inferencing | Public preview | [Eventstream overview](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) | Preview terms |
| Large Eventstream and Eventhouse messages | Public preview | same | Preview terms |
| Spark Notebook destination | Public preview | [Spark Notebook destination](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-spark-notebook) | Preview terms |
| Streaming-connector virtual network and on-premises support; custom CA and mTLS | **GA** (July 2026) | [Private network overview](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/streaming-connector-private-network-support-overview) | Per-connector support; needs a streaming virtual network data gateway |
| Eventstream workspace Private Link, workspace monitoring, processing logs | Public preview (three rows) | [Eventstream overview](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) | Private Link: Eventhouse direct ingestion and Activator destinations unsupported |

**Rows a reader may expect but which are not stated GA:** the index also lists Mirrored Database change feed (preview) and Azure Event Hubs, IoT Hub, Service Bus, Event Grid, Kafka, Confluent Cloud, Amazon MSK, Kinesis and Google Pub/Sub without a label; see [Real-Time Hub](real-time-hub.md).

Hands-on walkthrough: [Eventstream sources, processing and destinations](../tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md) (created by the tutorial lanes).

## 🔐 Prerequisites and Permissions

- A workspace on **Fabric capacity** or a Fabric Trial workspace with **Contributor** or higher.
- Source-specific prerequisites (credentials, networking, Key Vault certificates for mTLS).
- For private-network sources: an Azure virtual network connected to the source network (VPN, ExpressRoute, private endpoints or peering) and a **streaming virtual network data gateway** created under **Manage connections and gateways**.
- For service-principal authentication in the Cribl OAUTHBEARER mode: the principal must be a workspace Contributor.
- Never paste secrets into notebooks or docs: store broker passwords and certificates in a vault and reference them.

## ⚙️ How It Works

```mermaid
flowchart LR
    subgraph Sources
        S1["MQTT / custom endpoint / HTTP"]
        S2["Kafka-compatible:<br/>Cribl, SAP Datasphere,<br/>Confluent, MSK"]
        S3["CDC: SQL, PostgreSQL,<br/>Oracle (preview)"]
    end
    subgraph ES["Eventstream"]
        OP["Operators: filter, join,<br/>SQL, reference-data join"]
    end
    subgraph Dest["Destinations"]
        D1["Eventhouse"]
        D2["Lakehouse"]
        D3["Activator"]
        D4["Spark Notebook (preview)"]
    end
    S1 --> ES
    S2 --> ES
    S3 --> ES
    LH[("Lakehouse reference table")] --> OP
    ES --> Dest
```

## 🛠️ Configuration Steps (Portal)

### Add an MQTT source

1. In Real-Time Intelligence create or open an **Eventstream**, select **Add source**, and choose **MQTT** (or use **Real-Time hub** > **Add data** > **MQTT**).
2. Under **New connection** enter the **MQTT Broker URL** (`ssl://`, `wss://` or `tcp://`), a connection name, username and password.
3. Set the single **Topic name** and the **Version** (V3 or V5). If the broker needs mTLS, expand **TLS/mTLS settings** and point to the PEM certificates in Azure Key Vault (the person configuring needs a Key Vault role such as Certificate User).
4. Review, **Add**, then **Publish**.

### Enrich with reference data (preview)

1. In **Edit** mode select **Add source** > **Reference data sources**, name it, choose **Select from OneLake**, pick the lakehouse and Delta table, select columns, and optionally enable **Refresh periodically**.
2. Add the **Join** no-code operator (event stream as the left input, reference data as the right) or use the **SQL** operator for custom logic, choose Inner or Left outer, **Save**, and publish.

### Reach a private-network source

1. Create a **streaming virtual network data gateway** that references your Azure virtual network.
2. When adding a supported source (for example Solace or Oracle CDC), select that gateway in the connection so the connector is injected into the network.
3. Where the source needs TLS with a private CA, supply the CA certificate from Key Vault.

## ⚠️ Limitations

- One eventstream supports up to **11 combined sources and destinations** when you use a custom endpoint source and custom endpoint or direct-ingestion Eventhouse destinations.
- Cribl: no Git integration or deployment pipelines for an eventstream containing that source. Fabric capacity operation events likewise do not support CI/CD.
- MQTT: single topic per connector.
- Workspace Private Link: only a limited set of sources and destinations; Eventhouse (direct ingestion) and Activator destinations are unsupported.
- Eventstream APIs reject payloads with components that are unsupported under Private Link.

## 💰 Cost Considerations

Eventstream traffic is billed on Fabric capacity (Eventstream workload, reported as ES in the Capacity Metrics app). Connectors, processing operators and destinations contribute to consumption; the streaming virtual network data gateway needs no extra cluster or capacity. Reference-data refresh intervals trade freshness for resource use.

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) -- end-to-end RTI guide
- [Real-Time Hub](real-time-hub.md) -- catalogue of events and sources
- [Eventhouse Ingestion and Security](eventhouse-ingestion-and-security.md) -- Eventhouse side of ingestion
- [DeltaFlow](deltaflow-eventstreams.md) -- analytics-ready CDC output
- [Data Activator](data-activator.md) -- rules and actions on streaming data

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
