---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Graph in Fabric — Relationship Modeling and Graph Analytics
type: feature
---
# 🔗 Graph in Fabric — Relationship Modeling and Graph Analytics

<div align="center" markdown>

**Native Graph Querying for Fraud Detection, Network Analysis, and Recommendations**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-02` | **Version:** 1.0.0

---

!!! warning "Not available in GCC High"
    Graph in Fabric (graph model and graph queryset, part of Fabric IQ items) is **not supported** in Microsoft Fabric for US Government GCC High (as of December 2026; see [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). It **is** available in Commercial Microsoft Fabric, including Commercial Fabric for eligible GCC customers (Azure public regions). See [Microsoft Fabric for US Government](fabric-us-government.md) for the environment comparison.

## ✅ Availability and Verification (2026-12-04)

> The **Status: Complete** badge describes authoring progress only. Verified **2026-12-04** against the [Graph in Microsoft Fabric overview](https://learn.microsoft.com/fabric/graph/overview). Commercial documentation does not establish GCC or FedRAMP availability; Graph is not supported in GCC High.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Graph in Microsoft Fabric item (labeled property graph over OneLake, GQL) | Public preview | [Graph overview](https://learn.microsoft.com/fabric/graph/overview) | Listed regions only (36 at verification time); compute pauses after about 20 minutes idle; 100 GB minimum storage; the Graph articles carry no stage banner, while the Fabric IQ catalog lists Graph with the IQ preview workload |
| NL2GQL: graph as a Fabric data agent source | Public preview | [Graph overview, graph-powered AI reasoning](https://learn.microsoft.com/fabric/graph/overview) | Preview terms apply |
| Ontology graph materialization | Public preview | [Materialize a graph from an ontology](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-graph) | Opt-in; see [Fabric IQ](fabric-iq.md) |
| KQL graph operators (`make-graph`, `graph-match`, `graph-shortest-paths`) in Eventhouse | GA (KQL language operators) | [Kusto graph semantics](https://learn.microsoft.com/kusto/query/graph-match-operator) | A different technique from the Fabric Graph item; see the note below |

!!! note "Earlier version of this page was incorrect"
    Before 2026-12-04 this page stated that Graph in Fabric is "generally available", was announced at FabCon Atlanta in March 2026 and is "built on Eventhouse and KQL databases" queried with KQL. Microsoft Learn describes Fabric Graph as its own item over OneLake queried with GQL. The KQL `make-graph` / `graph-match` operators documented in the sections below are real, but they are Eventhouse query-time projections, not the Fabric Graph item.

Hands-on walkthrough: [Ontology, graph, plan and twin](../tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md) (created by the tutorial lanes).

### Fabric Graph (GQL) in brief

1. Enable the graph item in a supported region on a Fabric capacity and create a **Graph model** in a workspace.
2. Load data from OneLake tables, define node types and edge types in terms of those tables, then refresh the graph.
3. Query with GQL in the query editor (pattern matching, path constructs, aggregations), use the low-code query builder, or add the graph as a data source to a [data agent](data-agents.md) for NL2GQL (preview).

For GQL syntax see the [GQL language guide](https://learn.microsoft.com/fabric/graph/gql-language-guide).

---

## 🎯 Overview

Graph in Microsoft Fabric is a **separate Fabric item** that models a **labeled property graph over structured data in OneLake** and queries it with the ISO/IEC 39075 **Graph Query Language (GQL)**. It is not built on Eventhouse or KQL databases. Nodes and edges are defined from tabular data in OneLake, with a scale-out engine, a no-code and low-code query builder, built-in graph algorithms and natural-language-to-GQL (NL2GQL) through a data agent. See the availability table above for the stage of each capability.

Traditional relational queries struggle with multi-hop relationship traversal. Finding whether two patrons share a common intermediary who also transacts at a specific machine requires complex self-joins that become expensive as hop depth increases. A graph represents entities as **nodes** and relationships as **edges**, so traversal, pattern matching and path questions become first-class operations.

### Key Capabilities (KQL graph semantics in Eventhouse)

| Capability | Description |
|-----------|-------------|
| **Node/Edge Modeling** | Define entities as nodes and relationships as edges with typed properties |
| **Graph Match Patterns** | Declarative pattern matching using ASCII-art syntax within KQL |
| **Shortest Path** | Find shortest paths between nodes with optional filters and constraints |
| **Variable-Length Paths** | Traverse 1..N hops to discover indirect relationships |
| **Property Filters** | Filter nodes and edges by property values during traversal |
| **Graph Projection** | Create named graph projections from existing KQL tables |
| **Integration** | Results flow into Data Activator alerts, Power BI visuals, and downstream KQL queries |

### Where Graph in Fabric Fits

Fabric Graph operates directly on OneLake, so there is no separate graph database to provision and no ETL into one. Compute pauses automatically after roughly 20 minutes of inactivity and graph storage has a 100 GB minimum (billed like OneLake cache). Governance follows OneLake security and workspace roles.

---

> **Scope of the sections below.** Everything from here to the end of the page demonstrates **KQL graph semantics in an Eventhouse** (`make-graph`, `graph-match`, `graph-shortest-paths`). That is a query-time projection technique that works on KQL tables. It is not the Fabric Graph item and it does not use GQL.

## 🏗️ Architecture Overview

```mermaid
flowchart TB
    subgraph Sources["📊 Data Sources"]
        ES["Eventstreams<br/>Real-Time Events"]
        LH["Lakehouse<br/>Delta Tables"]
        MR["Mirrored DBs<br/>Operational Data"]
    end

    subgraph Eventhouse["⚡ Eventhouse"]
        KDB["KQL Database"]
        NT["Node Tables<br/>Patrons, Machines,<br/>Vendors, Facilities"]
        ET["Edge Tables<br/>Transactions, Visits,<br/>Contracts, Shipments"]
    end

    subgraph Graph["🔗 Graph Engine"]
        MG["make-graph<br/>Graph Projection"]
        GM["graph-match<br/>Pattern Matching"]
        SP["graph-shortest-paths<br/>Path Finding"]
    end

    subgraph Output["📤 Output"]
        DA["Data Activator<br/>Fraud Alerts"]
        PBI["Power BI<br/>Network Visuals"]
        NB["Notebooks<br/>Graph Analytics"]
    end

    Sources --> Eventhouse
    KDB --> NT & ET
    NT & ET --> MG --> GM & SP --> Output

    style Sources fill:#2471A3,stroke:#1A5276,color:#fff
    style Eventhouse fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Graph fill:#8E44AD,stroke:#6C3483,color:#fff
    style Output fill:#27AE60,stroke:#1E8449,color:#fff
```

### Data Flow

1. **Ingestion**: Raw events flow from Eventstreams, Lakehouses, or Mirrored databases into Eventhouse KQL tables
2. **Node/Edge Tables**: Data is organized into node tables (entities) and edge tables (relationships)
3. **Graph Projection**: `make-graph` creates an in-memory graph from node and edge tables at query time
4. **Pattern Matching**: `graph-match` and `graph-shortest-paths` traverse the graph to find patterns
5. **Output**: Results feed into Data Activator (alerts), Power BI (visualization), or notebooks (analysis)

---

## ⚙️ Setup and Configuration

### Step 1: Create or Use an Existing Eventhouse

Graph in Fabric operates on KQL databases within an Eventhouse. If you already have an Eventhouse for real-time analytics, you can add graph capabilities to the same database.

```
Fabric Portal → + New → Eventhouse
  Name: evh-graph-analytics
  Workspace: ws-gaming-analytics
```

### Step 2: Define Node Tables

Create tables representing entities (nodes) in your graph. Each node table must have a unique identifier column.

```kql
// Patron node table
.create table Patrons (
    PatronId: string,
    Name: string,
    TierLevel: string,
    JoinDate: datetime,
    RiskScore: int
)

// Machine node table
.create table Machines (
    MachineId: string,
    MachineType: string,
    FloorLocation: string,
    Denomination: decimal
)

// Employee node table
.create table Employees (
    EmployeeId: string,
    Name: string,
    Role: string,
    Department: string
)
```

### Step 3: Define Edge Tables

Create tables representing relationships (edges) between entities. Each edge table must have source and target columns that reference node identifiers.

```kql
// Transaction edges: Patron → Machine
.create table Transactions (
    TransactionId: string,
    PatronId: string,      // Source node
    MachineId: string,     // Target node
    Timestamp: datetime,
    Amount: decimal,
    TransactionType: string
)

// Patron-to-Patron edges (shared sessions, referrals)
.create table PatronRelationships (
    RelationshipId: string,
    PatronId1: string,     // Source node
    PatronId2: string,     // Target node
    RelationshipType: string,
    FirstObserved: datetime
)
```

### Step 4: Ingest Data

Use Eventstreams or batch ingestion to populate node and edge tables:

```kql
// Batch ingest from Lakehouse (one-time or scheduled)
.set-or-append Patrons <|
    external_table('lh_gold.gold_player_profiles')
    | project PatronId = player_id, Name = player_name,
              TierLevel = tier_level, JoinDate = registration_date,
              RiskScore = risk_score

// Continuous ingestion via Eventstream mapping
// Configure Eventstream → Eventhouse destination with table mapping
```

### Step 5: Query the Graph

Use `make-graph` to project tables into a graph and `graph-match` to traverse:

```kql
// Basic graph query: Find all patrons who transacted on the same machine
Transactions
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron1)-[tx1]->(machine)<-[tx2]-(patron2)
    where patron1.PatronId != patron2.PatronId
    and tx1.Amount > 5000
    and tx2.Amount > 5000
| project patron1.PatronId, patron2.PatronId, machine.MachineId,
          tx1.Amount, tx2.Amount, tx1.Timestamp
```

---

## 🔍 Graph Query Patterns

### Pattern 1: Direct Relationship Query

Find all machines a specific patron has used:

```kql
Transactions
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron)-[tx]->(machine)
    where patron.PatronId == "P-12345"
| project machine.MachineId, machine.FloorLocation,
          tx.Amount, tx.Timestamp
| order by tx.Timestamp desc
```

### Pattern 2: Two-Hop Traversal

Find patrons connected through a shared machine (co-location pattern):

```kql
Transactions
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (p1)-[tx1]->(machine)<-[tx2]-(p2)
    where p1.PatronId != p2.PatronId
    and abs(datetime_diff('minute', tx1.Timestamp, tx2.Timestamp)) < 30
| summarize SharedMachines = dcount(machine.MachineId),
            CoLocationCount = count()
    by p1.PatronId, p2.PatronId
| where CoLocationCount >= 3
| order by CoLocationCount desc
```

### Pattern 3: Shortest Path

Find the shortest connection between two patrons:

```kql
Transactions
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-shortest-paths (source)-[e*1..5]->(target)
    where source.PatronId == "P-12345"
    and target.PatronId == "P-67890"
| project PathLength = array_length(e),
          PathNodes = e
```

### Pattern 4: Aggregated Graph Metrics

Calculate node degree (number of connections) for risk scoring:

```kql
Transactions
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron)-[tx]->(machine)
| summarize UniqueMachines = dcount(machine.MachineId),
            TotalTransactions = count(),
            TotalAmount = sum(tx.Amount)
    by patron.PatronId, patron.TierLevel, patron.RiskScore
| extend ConnectionDensity = TotalTransactions / UniqueMachines
| order by ConnectionDensity desc
```

### Pattern 5: Temporal Graph Pattern

Find patrons with rapid machine-hopping (structuring indicator):

```kql
Transactions
| where Timestamp > ago(24h)
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron)-[tx]->(machine)
| summarize Machines = make_set(machine.MachineId),
            Timestamps = make_list(tx.Timestamp),
            Amounts = make_list(tx.Amount)
    by patron.PatronId
| where array_length(Machines) >= 5
| extend AvgTimeBetween = datetime_diff('minute',
    Timestamps[array_length(Timestamps)-1], Timestamps[0]) / array_length(Timestamps)
| where AvgTimeBetween < 15
| project patron.PatronId, MachineCount = array_length(Machines),
          AvgTimeBetween, TotalAmount = array_sum(Amounts)
```

---

## 🎰 Casino Fraud Detection Use Case

Casino compliance teams face a critical challenge: identifying structuring patterns where patrons split transactions across multiple machines or time periods to stay below the $10,000 CTR threshold. Graph queries excel at detecting these multi-entity, multi-hop patterns that are nearly impossible to find with traditional SQL.

### Structuring Detection via Graph Traversal

```kql
// Detect structuring: patrons with multiple transactions $8K-$9.9K within 24 hours
Transactions
| where Timestamp > ago(24h)
| where Amount between (8000.0 .. 9999.99)
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron)-[tx]->(machine)
| summarize
    TransactionCount = count(),
    TotalAmount = sum(tx.Amount),
    MachinesUsed = dcount(machine.MachineId),
    Transactions = make_list(pack(
        "machine", machine.MachineId,
        "amount", tx.Amount,
        "time", tx.Timestamp
    ))
    by patron.PatronId, patron.Name, patron.RiskScore
| where TransactionCount >= 3 and TotalAmount >= 20000
| extend StructuringRisk = case(
    TotalAmount >= 30000 and MachinesUsed >= 4, "Critical",
    TotalAmount >= 25000 and MachinesUsed >= 3, "High",
    "Medium")
| order by TotalAmount desc
```

### Money Laundering Network Detection

```kql
// Find patron clusters: groups of patrons who share machines and have
// correlated transaction timing (potential coordinated activity)
Transactions
| where Timestamp > ago(7d)
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (p1)-[tx1]->(machine)<-[tx2]-(p2)
    where p1.PatronId != p2.PatronId
    and abs(datetime_diff('minute', tx1.Timestamp, tx2.Timestamp)) < 60
    and tx1.Amount > 2000
    and tx2.Amount > 2000
| summarize
    SharedMachines = dcount(machine.MachineId),
    Interactions = count(),
    CombinedAmount = sum(tx1.Amount) + sum(tx2.Amount)
    by p1.PatronId, p2.PatronId
| where Interactions >= 5
| order by CombinedAmount desc
```

### Employee-Patron Collusion Detection

```kql
// Detect suspicious employee-patron relationships
// Employees who authorize payouts for the same patron repeatedly
let PayoutAuthorizations = datatable(
    AuthId: string, EmployeeId: string, PatronId: string,
    PayoutAmount: decimal, Timestamp: datetime
) [/* populated from Eventstream */];
PayoutAuthorizations
| make-graph EmployeeId --> PatronId
    with Employees on EmployeeId, Patrons on PatronId
| graph-match (employee)-[auth]->(patron)
| summarize
    AuthorizationCount = count(),
    TotalPayout = sum(auth.PayoutAmount),
    AvgPayout = avg(auth.PayoutAmount)
    by employee.EmployeeId, employee.Name, employee.Role,
       patron.PatronId, patron.Name
| where AuthorizationCount >= 10
| extend SuspicionLevel = case(
    AuthorizationCount >= 20 and TotalPayout >= 50000, "Critical",
    AuthorizationCount >= 15, "High",
    "Medium")
| order by TotalPayout desc
```

### W-2G Jackpot Network Analysis

```kql
// Identify patrons with frequent high-value jackpots across multiple machines
// W-2G threshold: $1,200 (slots), $600 (table games), $5,000 (poker)
Transactions
| where Amount >= 1200 and TransactionType == "jackpot"
| where Timestamp > ago(30d)
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron)-[tx]->(machine)
| summarize
    JackpotCount = count(),
    TotalWinnings = sum(tx.Amount),
    MachinesHit = dcount(machine.MachineId),
    Locations = make_set(machine.FloorLocation)
    by patron.PatronId, patron.Name
| where JackpotCount >= 5
| extend AnomalyScore = JackpotCount * MachinesHit
| order by AnomalyScore desc
```

---

## 🏛️ Federal Use Cases

### DOI/SBA — Procurement Fraud Detection

Detect vendor collusion in government contracts by modeling vendors, contracts, and agencies as a graph:

```kql
// Node tables: Vendors, Agencies, Contracts
// Edge table: ContractAwards (Agency → Vendor)
ContractAwards
| make-graph AgencyId --> VendorId
    with Agencies on AgencyId, Vendors on VendorId
| graph-match (agency)-[c1]->(vendor1)-[sub]->(vendor2)<-[c2]-(agency)
    where vendor1.VendorId != vendor2.VendorId
    and c1.AwardAmount > 100000
| summarize
    SharedContracts = count(),
    TotalValue = sum(c1.AwardAmount)
    by vendor1.VendorName, vendor2.VendorName, agency.AgencyName
| where SharedContracts >= 3
| order by TotalValue desc
```

### USDA — Supply Chain Traceability

Model the food supply chain from farm to table, enabling rapid tracing during contamination events:

```kql
// Supply chain graph: Farm → Processor → Distributor → Retailer
SupplyChainShipments
| make-graph SourceFacilityId --> DestFacilityId
    with Facilities on FacilityId
| graph-shortest-paths (source)-[shipment*1..6]->(destination)
    where source.FacilityId == "FARM-12345"
    and source.FacilityType == "Farm"
| project
    PathLength = array_length(shipment),
    SourceFarm = source.FacilityName,
    Destination = destination.FacilityName,
    DestType = destination.FacilityType,
    Products = shipment[0].ProductType
| order by PathLength asc
```

### EPA — Facility Emission Relationship Mapping

```kql
// Map relationships between parent companies, facilities, and chemical releases
FacilityOwnership
| make-graph ParentCompanyId --> FacilityId
    with Companies on CompanyId, Facilities on FacilityId
| graph-match (company)-[owns]->(facility)
| summarize
    FacilityCount = dcount(facility.FacilityId),
    TotalReleases = sum(facility.AnnualReleaseLbs),
    States = make_set(facility.State)
    by company.CompanyName
| order by TotalReleases desc
```

---

## 🔌 Integration Points

### Data Activator — Alert on Graph Pattern Matches

Configure Data Activator to trigger alerts when graph queries detect suspicious patterns:

```kql
// Create a KQL queryset that runs every 15 minutes
// Data Activator monitors the output and triggers when StructuringRisk == "Critical"
Transactions
| where Timestamp > ago(1h)
| where Amount between (8000.0 .. 9999.99)
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (patron)-[tx]->(machine)
| summarize TransactionCount = count(), TotalAmount = sum(tx.Amount)
    by patron.PatronId
| where TransactionCount >= 3 and TotalAmount >= 25000
```

### Power BI — Network Visualization

Graph query results can be rendered in Power BI using the **Force-Directed Graph** custom visual or the native **Decomposition Tree**:

1. Create a KQL queryset with your graph query
2. Pin the queryset as a data source in a Power BI report
3. Map node and edge columns to the Force-Directed Graph visual
4. Use slicers for time range, risk level, and entity type filters

### Notebooks — Advanced Graph Analytics

For complex analytics (community detection, PageRank, centrality), export graph results to a Spark notebook:

```python
# In a Fabric notebook
df_graph_results = spark.sql("""
    SELECT * FROM eventhouse_graph_output
    WHERE pattern_type = 'structuring'
""")

# Use NetworkX or GraphFrames for advanced algorithms
import networkx as nx
G = nx.from_pandas_edgelist(df_graph_results.toPandas(),
    source='patron1', target='patron2', edge_attr='shared_machines')
centrality = nx.betweenness_centrality(G)
```

---

## ⚡ Performance Considerations

| Consideration | Recommendation |
|--------------|----------------|
| **Graph Size** | Keep projected graphs under 10M edges for interactive query performance |
| **Time Window** | Filter edge tables to a specific time window before `make-graph` to reduce projection size |
| **Hop Depth** | Limit variable-length paths to 5 hops maximum; deeper traversals degrade exponentially |
| **Materialized Views** | Use KQL materialized views to pre-aggregate edge tables for common graph patterns |
| **Caching** | Graph projections are not cached between queries; each `make-graph` rebuilds the projection |
| **Partitioning** | Partition edge tables by time to enable efficient pruning during graph construction |
| **Concurrent Queries** | Graph queries consume significant memory; limit concurrent graph queries per KQL database |

### Query Optimization Example

```kql
// ❌ Unoptimized: Projects entire transaction history into graph
Transactions
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (p1)-[tx]->(m)
| where tx.Timestamp > ago(24h) and tx.Amount > 5000

// ✅ Optimized: Filter BEFORE graph projection
Transactions
| where Timestamp > ago(24h) and Amount > 5000
| make-graph PatronId --> MachineId with Patrons on PatronId, Machines on MachineId
| graph-match (p1)-[tx]->(m)
```

---

## ⚠️ Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **Query-Time Projection** | Graphs are projected at query time from KQL tables; no persistent graph store | Use materialized views to speed up repeated projections |
| **KQL Only** | Graph semantics are available only in KQL; no SQL graph syntax in Lakehouse/Warehouse | Export graph results to Lakehouse for SQL-based consumers |
| **No Graph Mutations** | Cannot add/remove nodes or edges via graph operators; modify underlying tables instead | Use standard KQL `.set-or-append` or Eventstream ingestion |
| **Visual Tooling** | No native graph visualization in Fabric portal; requires Power BI custom visuals | Use Force-Directed Graph visual or export to third-party tools |
| **Max Path Length** | Variable-length paths limited to 10 hops by default | Adjust via query hint if needed; consider performance impact |
| **Property Types** | Edge and node properties must be scalar types; no nested objects | Flatten complex properties before ingestion |

---

## 📚 References

| Resource | URL |
|----------|-----|
| Graph in Fabric Overview | https://learn.microsoft.com/fabric/graph/overview |
| KQL graph-match Operator | https://learn.microsoft.com/kusto/query/graph-match-operator |
| KQL make-graph Operator | https://learn.microsoft.com/kusto/query/make-graph-operator |
| KQL graph-shortest-paths | https://learn.microsoft.com/kusto/query/graph-shortest-paths-operator |
| Eventhouse Documentation | https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse |
| FabCon Atlanta 2026 Announcements | https://azure.microsoft.com/en-us/blog/fabcon-and-sqlcon-2026-unifying-databases-and-fabric-on-a-single-data-platform/ |
| Data Activator Overview | https://learn.microsoft.com/fabric/data-activator/data-activator-introduction |

---

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) -- Eventhouse and KQL databases that power the KQL graph examples
- [Fabric IQ](fabric-iq.md) -- ontology, plan and the IQ item stages
- [Digital Twin Builder](digital-twin-builder.md) -- Entity-relationship modeling with real-time state tracking
- [Data Agents](data-agents.md) -- AI agents that can execute graph queries via MCP
- [Fabric MCP](fabric-mcp.md) -- MCP Server for programmatic graph query execution
- [OneLake Security](onelake-security.md) -- Security controls on graph data
- [Monitoring & Observability](../best-practices/monitoring-observability.md) -- Monitoring graph query performance
- [Architecture](../architecture.md) -- System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, Real-Time Intelligence, Security, Compliance
> - **Classification**: Internal
> - **Next Review**: 2026-07-22
