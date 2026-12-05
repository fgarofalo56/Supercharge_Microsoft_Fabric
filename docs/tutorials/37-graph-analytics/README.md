[Home](../../index.md) > [Tutorials](../index.md) > Graph Analytics for Fraud Detection

# 🔗 Tutorial 37: Graph Analytics for Fraud Detection

<div align="center" markdown>

**Detect Structuring, Money Laundering, and Procurement Fraud with KQL Graph Semantics in Eventhouse**

![Difficulty](https://img.shields.io/badge/Difficulty-Advanced-red?style=for-the-badge)
![Duration](https://img.shields.io/badge/Duration-90_min-blue?style=for-the-badge)
![Updated](https://img.shields.io/badge/Updated-December_2026-green?style=for-the-badge)

</div>

---

!!! warning "Two different graph technologies (reconciled 2026-12-04; not executed in Fabric)"
    This tutorial uses **KQL graph semantics** (`make-graph` and `graph-match`) over tables in an **Eventhouse**. That is a query-time projection and is a different technique from the **Graph in Microsoft Fabric item**.

    The Fabric Graph item is a separate item that models a labeled property graph over OneLake data and is queried with **GQL** (ISO/IEC 39075). Learn's Fabric IQ overview lists Graph as **preview**, so this repo labels it **preview** (the Graph articles themselves carry no stage banner, and NL2GQL through a data agent is labeled preview). It is **not** built on Eventhouse and it does not use KQL. Earlier versions of this tutorial described Graph in Fabric as GA and Eventhouse-based; that was incorrect.

    For the Fabric Graph item and GQL see [Graph in Fabric](../../features/graph-in-fabric.md) and the [IQ, ontology, graph, plan and twin walkthrough](../capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md). Nothing below was run in Fabric as part of this reconciliation.

---

## 📋 Prerequisites

| Requirement | Details |
|------------|---------|
| **Fabric Capacity** | F64 or higher with Eventhouse enabled |
| **Workspace** | Fabric workspace with Contributor+ access |
| **Eventhouse** | At least one Eventhouse provisioned |
| **Prior Tutorials** | [00 - Environment Setup](../00-environment-setup/README.md), [01 - Medallion Architecture](../01-bronze-layer/README.md), [04 - Real-Time Intelligence](../04-real-time-analytics/README.md) |
| **Knowledge** | Basic KQL, familiarity with graph concepts (nodes/edges) |

---

## 🎯 Learning Objectives

By the end of this tutorial you will be able to:

1. Model **node and edge tables** inside an Eventhouse KQL database
2. Define **entity types** — patrons, transactions, machines, employees, vendors
3. Write **KQL graph traversal queries** with the `make-graph` and `graph-match` operators
4. Detect **structuring patterns** ($8K–$9.9K transactions avoiding the $10K CTR threshold)
5. Identify **circular transaction paths** indicative of money laundering
6. Visualize **fraud networks** in Real-Time Dashboards
7. Apply graph analytics to **federal procurement fraud** scenarios

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Sources["Source Data"]
        S1[Bronze Transactions]
        S2[Patron Records]
        S3[Employee Logs]
        S4[Vendor Registry]
    end

    subgraph Eventhouse["Eventhouse (KQL Database)"]
        N[Node Tables]
        E[Edge Tables]
        G["make-graph / graph-match Queries"]
    end

    subgraph Output["Detection & Reporting"]
        D[Real-Time Dashboard]
        A[Data Activator Alerts]
        R[Fraud Case Queue]
    end

    S1 & S2 & S3 & S4 --> N & E
    N & E --> G
    G --> D & A & R

    style Sources fill:#e8f4fd,stroke:#0078d4
    style Eventhouse fill:#fff3e0,stroke:#f57c00
    style Output fill:#e8f5e9,stroke:#388e3c
```

**How it works:** Raw medallion data is modeled as nodes (entities) and edges (relationships) in Eventhouse tables. KQL `make-graph` projects an edge table into an in-memory graph at query time and `graph-match` traverses it to surface fraud patterns that are hard to see in flat tabular analysis. Graph projections are not persisted; each query rebuilds them. See [`make-graph`](https://learn.microsoft.com/kusto/query/make-graph-operator) and [`graph-match`](https://learn.microsoft.com/kusto/query/graph-match-operator).

---

## 🔧 Step 1: Create the Graph Schema

Navigate to your Eventhouse KQL database and run the following commands to create node and edge tables.

### 1.1 — Node Tables

```kql
// Patrons — casino customers
.create table Patrons (
    PatronId: string,
    FullName: string,
    TierLevel: string,
    JoinDate: datetime,
    RiskScore: int
)

// Machines — slot machines and table game positions
.create table Machines (
    MachineId: string,
    MachineType: string,
    Location: string,
    Zone: string
)

// Employees — floor staff, cashiers, supervisors
.create table Employees (
    EmployeeId: string,
    FullName: string,
    Role: string,
    Department: string,
    HireDate: datetime
)

// Transactions — cash-ins, cash-outs, fills, credits
.create table Transactions (
    TransactionId: string,
    TransactionType: string,
    Amount: real,
    Timestamp: datetime,
    CurrencyCode: string
)
```

### 1.2 — Edge Tables

```kql
// Patron played at a machine
.create table PlayedAt (
    PatronId: string,
    MachineId: string,
    SessionStart: datetime,
    SessionEnd: datetime,
    TotalWagered: real
)

// Patron cashed out a transaction
.create table CashedOut (
    PatronId: string,
    TransactionId: string,
    CashierId: string,
    Timestamp: datetime
)

// Employee served / approved a transaction
.create table ApprovedBy (
    TransactionId: string,
    EmployeeId: string,
    ApprovalType: string,
    Timestamp: datetime
)

// Patron-to-patron transfer (chip pass, marker co-sign)
.create table TransferredTo (
    FromPatronId: string,
    ToPatronId: string,
    Amount: real,
    Timestamp: datetime,
    Method: string
)
```

> ✅ **Checkpoint:** Run `.show tables` and confirm all 8 tables exist.

---

## 📦 Step 2: Populate with Sample Data

Insert a mix of **normal** and **suspicious** records so queries return meaningful results.

### 2.1 — Patrons

```kql
.ingest inline into table Patrons <|
P001,Alice Martinez,Gold,2024-01-15,12
P002,Bob Chen,Silver,2023-06-20,45
P003,Carlos Rivera,Platinum,2022-03-10,8
P004,Diana Okafor,Bronze,2024-09-01,72
P005,Evan Walsh,Gold,2023-11-11,65
P006,Fiona Patel,Silver,2024-04-22,38
```

### 2.2 — Machines

```kql
.ingest inline into table Machines <|
M101,Slot,Floor-A,Zone-1
M102,Slot,Floor-A,Zone-1
M201,Blackjack,Floor-B,Zone-2
M301,Roulette,Floor-C,Zone-3
```

### 2.3 — Employees

```kql
.ingest inline into table Employees <|
E01,James Lee,Cashier,Cage,2021-05-01
E02,Maria Santos,Supervisor,Cage,2019-08-15
E03,Kenji Tanaka,Floor Host,VIP,2022-01-10
```

### 2.4 — Transactions (includes structuring pattern)

```kql
.ingest inline into table Transactions <|
T1001,CashOut,9500,2026-04-20T10:15:00Z,USD
T1002,CashOut,9200,2026-04-20T14:30:00Z,USD
T1003,CashOut,8800,2026-04-20T18:45:00Z,USD
T1004,CashOut,2500,2026-04-20T11:00:00Z,USD
T1005,CashOut,15000,2026-04-19T09:00:00Z,USD
T1006,CashOut,9700,2026-04-20T20:10:00Z,USD
T1007,CashIn,50000,2026-04-18T08:00:00Z,USD
T1008,CashOut,9100,2026-04-20T22:00:00Z,USD
```

### 2.5 — Edges

```kql
// CashedOut edges — P002 (Bob) has five cash-outs between $8K–$9.9K in one day
.ingest inline into table CashedOut <|
P002,T1001,E01,2026-04-20T10:15:00Z
P002,T1002,E01,2026-04-20T14:30:00Z
P002,T1003,E01,2026-04-20T18:45:00Z
P002,T1006,E01,2026-04-20T20:10:00Z
P002,T1008,E01,2026-04-20T22:00:00Z
P003,T1004,E02,2026-04-20T11:00:00Z
P003,T1005,E02,2026-04-19T09:00:00Z
P001,T1007,E02,2026-04-18T08:00:00Z

// ApprovedBy edges
.ingest inline into table ApprovedBy <|
T1001,E01,Standard,2026-04-20T10:15:00Z
T1002,E01,Standard,2026-04-20T14:30:00Z
T1003,E01,Standard,2026-04-20T18:45:00Z
T1005,E02,HighValue,2026-04-19T09:00:00Z
T1006,E01,Standard,2026-04-20T20:10:00Z
T1008,E01,Standard,2026-04-20T22:00:00Z

// TransferredTo — circular path: P002 → P004 → P005 → P002
.ingest inline into table TransferredTo <|
P002,P004,5000,2026-04-19T15:00:00Z,ChipPass
P004,P005,4800,2026-04-19T16:30:00Z,ChipPass
P005,P002,4500,2026-04-19T18:00:00Z,ChipPass

// PlayedAt edges
.ingest inline into table PlayedAt <|
P002,M101,2026-04-20T09:00:00Z,2026-04-20T23:00:00Z,45000
P003,M201,2026-04-20T10:00:00Z,2026-04-20T12:00:00Z,8000
P001,M301,2026-04-18T07:00:00Z,2026-04-18T10:00:00Z,60000
```

> ✅ **Checkpoint:** Run `Patrons | count` — expect **6**. Run `CashedOut | count` — expect **8**.

---

## 🔍 Step 3: Basic Graph Queries

The pattern is: pick an edge table, project it into a graph with `make-graph <source> --> <target> with_node_id=<name>`, then traverse with `graph-match`. Node identifiers are available as the named property. Join to the node tables afterwards for display names.

### 3.1 — All transactions by a patron

```kql
CashedOut
| join kind=inner Transactions on TransactionId
| join kind=inner Patrons on PatronId
| where FullName == "Bob Chen"
| project FullName, TransactionId, Amount, Timestamp
| order by Timestamp asc
```

### 3.2 — Find patrons who used the same machine

```kql
PlayedAt
| make-graph PatronId --> MachineId with_node_id=NodeId
| graph-match (p1)-[e1]->(m)<-[e2]-(p2)
    where p1.NodeId < p2.NodeId
    project Machine = m.NodeId, Patron1 = p1.NodeId, Patron2 = p2.NodeId
| distinct Machine, Patron1, Patron2
```

With the sample data only one patron played each machine, so this returns no rows until you ingest a second `PlayedAt` row for the same machine. That is expected.

### 3.3 — Employee–patron connections (who approved whose transactions)

```kql
ApprovedBy
| join kind=inner CashedOut on TransactionId
| join kind=inner Transactions on TransactionId
| join kind=inner Employees on EmployeeId
| join kind=inner Patrons on PatronId
| summarize TxnCount = count(), TotalAmount = sum(Amount)
    by Employee = FullName, Patron = FullName1
| order by TxnCount desc
```

> ✅ **Checkpoint:** Query 3.3 should show **E01 / James Lee** approved 5 transactions for **Bob Chen** totaling ~$46,300.

---

## 🚨 Step 4: Fraud Pattern Detection

### 4.1 — Structuring Detection

Find patrons with **3 or more** cash-out transactions between **$8,000–$9,999** within a **24-hour window**. This is the classic pattern used to avoid the $10,000 Currency Transaction Report (CTR) threshold.

```kql
CashedOut
| join kind=inner Transactions on TransactionId
| join kind=inner Patrons on PatronId
| where TransactionType == "CashOut"
    and Amount >= 8000 and Amount < 10000
| order by PatronId, Timestamp asc
| partition by PatronId (
    extend PrevTimestamp = prev(Timestamp)
    | extend HoursDiff = datetime_diff('hour', Timestamp, PrevTimestamp)
)
| summarize
    TxnCount = count(),
    TotalAmount = sum(Amount),
    FirstTxn = min(Timestamp),
    LastTxn = max(Timestamp),
    Amounts = make_list(Amount)
    by PatronId, FullName
| where TxnCount >= 3
| extend WindowHours = datetime_diff('hour', LastTxn, FirstTxn)
| where WindowHours <= 24
| project
    PatronId,
    FullName,
    TxnCount,
    TotalAmount,
    WindowHours,
    Amounts,
    RiskLevel = case(TxnCount >= 5, "Critical", TxnCount >= 3, "High", "Medium")
| order by TxnCount desc
```

> 🔴 **Expected Result:** Bob Chen — 5 transactions, ~$46,300 total, all within 12 hours. **Risk Level: Critical.**

### 4.2 — Circular Transaction Paths (Money Laundering)

Detect closed loops where funds cycle back to the originator.

```kql
TransferredTo
| make-graph FromPatronId --> ToPatronId with_node_id=PatronId
| graph-match (a)-[t1]->(b)-[t2]->(c)-[t3]->(d)
    where a.PatronId == d.PatronId
        and a.PatronId < b.PatronId and a.PatronId < c.PatronId
    project
        Loop = strcat(a.PatronId, " → ", b.PatronId, " → ", c.PatronId, " → ", d.PatronId),
        TotalMoved = t1.Amount + t2.Amount + t3.Amount,
        Leakage = t1.Amount - t3.Amount,
        StartTime = t1.Timestamp,
        EndTime = t3.Timestamp
```

The closing node is matched as a separate variable `d` constrained to equal `a`; the `a.PatronId < ...` filter keeps one rotation of the loop instead of three. Confirm the cycle options on the [`graph-match` page](https://learn.microsoft.com/kusto/query/graph-match-operator) if you change the pattern.

> 🔴 **Expected Result:** P002 → P004 → P005 → P002 (Bob Chen → Diana Okafor → Evan Walsh → Bob Chen) — $14,300 moved, $500 leakage.

### 4.3 — Cashier Collusion Detection

Find a single employee who approved a disproportionate number of below-threshold transactions for the same patron.

```kql
ApprovedBy
| join kind=inner CashedOut on TransactionId
| join kind=inner Transactions on TransactionId
| join kind=inner Employees on EmployeeId
| join kind=inner Patrons on PatronId
| where Amount >= 8000 and Amount < 10000
| summarize
    TxnCount = count(),
    TotalAmount = sum(Amount),
    AvgAmount = avg(Amount)
    by EmployeeId, Employees_FullName = FullName, PatronId, Patrons_FullName = FullName1
| where TxnCount >= 3
| extend CollusionScore = TxnCount * 20
| project
    Employee = Employees_FullName,
    Patron = Patrons_FullName,
    TxnCount,
    TotalAmount,
    AvgAmount,
    CollusionScore,
    Alert = iff(CollusionScore >= 80, "🔴 Investigate", "🟡 Monitor")
```

> 🔴 **Expected Result:** James Lee approved 5 structuring-range transactions for Bob Chen. **CollusionScore: 100. Alert: 🔴 Investigate.**

---

## 📊 Step 5: Visualize Fraud Networks

### 5.1 — Create a Real-Time Dashboard

1. Open your Fabric workspace and select **+ New → Real-Time Dashboard**
2. Name it `Fraud Network Monitor`
3. Connect it to your Eventhouse KQL database

### 5.2 — Add a Structuring Heatmap Tile

Add a new tile with the following query:

```kql
CashedOut
| join kind=inner Transactions on TransactionId
| join kind=inner Patrons on PatronId
| where Amount >= 8000 and Amount < 10000
| summarize TxnCount = count(), Total = sum(Amount) by FullName, bin(Timestamp, 1h)
| render timechart with (title="Structuring Activity by Patron")
```

**Visual type:** Time chart — each patron as a separate series.

### 5.3 — Add a Network Graph Tile (optional)

Real-Time Dashboards offer a graph-style visual for edge lists; confirm the exact visual name and its settings in your tenant, because it was not verified against Learn for this reconciliation. Use this query to produce the edge list:

```kql
// Build an edge list for the graph visual
CashedOut
| join kind=inner Patrons on PatronId
| join kind=inner Employees on $left.CashierId == $right.EmployeeId
| project Source = FullName, Target = FullName1, Weight = 1
| union (
    TransferredTo
    | join kind=inner (Patrons | project PatronId, FromName = FullName) on $left.FromPatronId == $right.PatronId
    | join kind=inner (Patrons | project PatronId, ToName = FullName) on $left.ToPatronId == $right.PatronId
    | project Source = FromName, Target = ToName, Weight = 2
)
| summarize Weight = sum(Weight) by Source, Target
```

**Configuration (names may differ by UI version):**
- Source column → `Source`
- Target column → `Target`
- Weight column → `Weight`

### 5.4 — Add a Geographic Cluster Tile (optional)

If machine location data includes lat/long, use the **Map** visual to show geographic clustering of suspicious transactions by casino zone.

> ✅ **Checkpoint:** Dashboard shows at least 2 tiles — the time chart with Bob Chen's activity spike and the network graph linking patrons, employees, and transfers.

---

## 🔔 Step 6: Set Up Real-Time Alerts

### 6.1 — Create a Data Activator Reflex

1. From your Real-Time Dashboard, select the **Structuring Heatmap** tile
2. Click **Set alert** → this opens Data Activator
3. Configure the reflex:

| Setting | Value |
|---------|-------|
| **Trigger name** | Structuring Alert |
| **Object** | Patron (FullName) |
| **Property** | TxnCount |
| **Condition** | Greater than or equal to 3 |
| **Time window** | Rolling 24 hours |
| **Action** | Send email to compliance team / Teams channel |

4. Click **Save and Start**

### 6.2 — Stored function (alternative)

For programmatic checks, save the detection as a stored function and call it from a scheduled consumer. A materialized view cannot be used here because the detection joins two tables and materialized views take a single source table.

```kql
.create-or-alter function StructuringCandidates() {
    CashedOut
    | join kind=inner Transactions on TransactionId
    | where Amount >= 8000 and Amount < 10000
    | summarize
        TxnCount = count(),
        TotalAmount = sum(Amount),
        LastSeen = max(Timestamp)
        by PatronId
    | where TxnCount >= 3
}
```

Query it with `StructuringCandidates()` to feed downstream case management systems.

> ✅ **Checkpoint:** Trigger a test alert by re-ingesting a structuring-range transaction for Bob Chen and confirming the reflex fires.

---

## 🏛️ Federal Extension: Procurement Fraud

Graph analytics applies equally well to federal government fraud scenarios. Below are patterns for **SBA** and **DOI** procurement data.

### Vendor Relationship Graph

```kql
// Node tables (assume already ingested from federal Bronze layer)
// Vendors, Contracts, Agencies, Officers

// Edge: Vendor awarded contract
.create table AwardedTo (
    VendorId: string,
    ContractId: string,
    AwardDate: datetime,
    Amount: real
)

// Edge: Officer approved contract
.create table OfficerApproved (
    OfficerId: string,
    ContractId: string,
    ApprovalDate: datetime
)

// Edge: Vendor has relationship to another vendor (shared address, officers, phone)
.create table VendorLinkedTo (
    VendorId1: string,
    VendorId2: string,
    LinkType: string,
    Confidence: real
)
```

### Shell Company Detection

Find vendor clusters that share registered agents, addresses, or phone numbers — a classic indicator of shell company networks. The first query counts repeated links per vendor pair; the second projects the high-confidence links into a graph so you can walk multi-hop clusters.

```kql
VendorLinkedTo
| where Confidence >= 0.8
| join kind=inner (Vendors | project VendorId1 = VendorId, Vendor1 = VendorName) on VendorId1
| join kind=inner (Vendors | project VendorId2 = VendorId, Vendor2 = VendorName) on VendorId2
| summarize Links = count(), LinkTypes = make_set(LinkType) by Vendor1, Vendor2
| where Links >= 2
| order by Links desc
```

```kql
// Two-hop vendor clusters (vendor A linked to B linked to C)
VendorLinkedTo
| where Confidence >= 0.8
| make-graph VendorId1 --> VendorId2 with_node_id=VendorId
| graph-match (v1)-[l1]->(v2)-[l2]->(v3)
    where v1.VendorId != v3.VendorId
    project Vendor1 = v1.VendorId, Vendor2 = v2.VendorId, Vendor3 = v3.VendorId,
            LinkTypes = pack_array(l1.LinkType, l2.LinkType)
```

### Cross-Agency Vendor Overlap

Identify vendors receiving awards from multiple agencies — potential bid-rigging when combined with shell company links:

```kql
AwardedTo
| join kind=inner Contracts on ContractId
| summarize
    AgencyCount = dcount(AgencyId),
    Agencies = make_set(AgencyName),
    TotalAwarded = sum(Amount),
    ContractCount = count()
    by VendorId
| where AgencyCount >= 3
| order by TotalAwarded desc
```

> 💡 **Tip:** Combine the shell company and cross-agency queries — vendors that appear in both result sets represent the highest-risk targets.

---

## ✅ Verification Checklist

| # | Task | Status |
|---|------|--------|
| 1 | Node and edge tables created (8 tables) | ☐ |
| 2 | Sample data loaded — 6 patrons, 8 transactions, edges | ☐ |
| 3 | Basic graph traversal queries return expected results | ☐ |
| 4 | Structuring detection query flags Bob Chen (5 txns, Critical) | ☐ |
| 5 | Circular path query finds P002 → P004 → P005 → P002 loop | ☐ |
| 6 | Collusion query flags James Lee / Bob Chen pair | ☐ |
| 7 | Real-Time Dashboard created with ≥ 2 tiles | ☐ |
| 8 | Data Activator reflex configured and tested | ☐ |
| 9 | Federal vendor graph schema created (optional) | ☐ |

---

## 🧹 Cleanup

To remove the tutorial resources when finished:

```kql
// Drop edge tables first
.drop table PlayedAt
.drop table CashedOut
.drop table ApprovedBy
.drop table TransferredTo

// Drop node tables
.drop table Patrons
.drop table Machines
.drop table Employees
.drop table Transactions

// Drop stored function
.drop function StructuringCandidates
```

Delete the `Fraud Network Monitor` dashboard from your workspace manually.

---

## 🔗 Related Tutorials

| Tutorial | Relevance |
|----------|-----------|
| [04 - Real-Time Intelligence](../04-real-time-analytics/README.md) | Eventhouse setup and KQL fundamentals |
| [08 - Data Activator](../../features/data-activator.md) | Reflex and alert configuration |
| [14 - Compliance Reporting](../14-security-networking/README.md) | CTR/SAR threshold logic and FinCEN reporting |
| [29 - Federal Data Processing](../29-geolocation-analytics/README.md) | Federal agency medallion pipelines |

---

## 📚 References

- [Graph in Microsoft Fabric — Overview](https://learn.microsoft.com/fabric/graph/overview) — separate OneLake item queried with GQL; treated as **preview** here (Fabric IQ overview lists it as preview)
- [Graph in Fabric (this repo)](../../features/graph-in-fabric.md) and [Capability refresh: IQ, ontology, graph, plan and twin](../capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md)
- [KQL graph-match operator](https://learn.microsoft.com/kusto/query/graph-match-operator) — Pattern matching syntax
- [KQL make-graph operator](https://learn.microsoft.com/kusto/query/make-graph-operator) — Build a graph from an edge table
- [Real-Time Dashboards](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create) — Visualization setup
- [Data Activator](https://learn.microsoft.com/fabric/data-activator/data-activator-introduction) — Alerting and reflexes
- [NIGC MICS — Currency Transaction Reporting](https://www.nigc.gov/) — Compliance thresholds

---

<div align="center" markdown>

**[⬅️ Tutorial 36](../36-doi-interior/README.md)** · **[🏠 All Tutorials](../index.md)**

</div>
