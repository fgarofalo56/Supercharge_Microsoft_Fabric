---
hero: assets/heroes/best-practices.svg
hero_alt: Best practice — Dataflows Gen2 Best Practices
type: deep-dive
---
[Home](../index.md) > [Best Practices](../best-practices.md) > Dataflows Gen2

# 🔀 Dataflows Gen2 Best Practices

> **Last Updated**: 2026-12-04 | **Version**: 2.1
> **Status**: ✅ Final | **Maintainer**: Documentation Team

<div align="center" markdown>

![Category](https://img.shields.io/badge/Category-Dataflow-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>
---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 📋 Overview

Dataflows Gen2 provides a low-code/no-code experience for data transformation using Power Query. This guide covers query folding, staging, fast copy, and performance optimization techniques.

---

## 🎯 Key Performance Areas

```mermaid
flowchart LR
    A[Data Source] --> B[Dataflow Engine]
    B --> C[Data Destination]

    A1[Query Folding] --> A
    B1[Staging<br/>Fast Copy<br/>Modern Evaluator] --> B
    C1[Destination<br/>Optimization] --> C
```

### Three Optimization Pillars

1. **Query Folding** - Push transformations to source
2. **Staging** - Use Fabric compute for complex transforms
3. **Fast Copy** - High-throughput data movement

---

## 📊 Query Folding

### What is Query Folding?

Query folding pushes transformation logic to the data source, reducing data transfer and leveraging source compute power.

### Folding Indicators

| Indicator | Icon | Description |
|-----------|------|-------------|
| Green | ✓ | Step will fold to source |
| Yellow | ⚠ | Partially foldable |
| Red | ✗ | Step doesn't fold |

### Transformations That Fold

| Transformation | Folds? |
|---------------|--------|
| Select columns | Yes |
| Filter rows | Yes |
| Sort | Yes |
| Group By (simple) | Yes |
| Join (same source) | Yes |
| Merge queries | Yes |
| Add calculated column | Depends |
| Custom functions | Usually No |
| Pivot/Unpivot | Depends |

### Checking Fold Status

1. Right-click on a step in Applied Steps
2. Select "View Data Flow Plan"
3. Check if operations happen at source or locally

---

## 🚀 Fast Copy

### What is Fast Copy?

Fast Copy uses optimized data movement paths for high-throughput ingestion with minimal transformations.

### Performance Comparison

| Capability | Without Fast Copy | With Fast Copy |
|------------|-------------------|----------------|
| 5 GB Parquet files | ~1 hour | ~8 minutes |
| Improvement | Baseline | **~9x faster** |

### Enabling Fast Copy

1. Open Dataflow Gen2
2. Select **Options** from Home tab
3. Go to **Scale** tab
4. Enable **Allow use of fast copy connectors**

### Supported Sources

- ADLS Gen2
- Azure Blob Storage
- Azure SQL Database
- Lakehouse
- PostgreSQL
- On-premises SQL Server (with gateway)
- Warehouse
- Oracle
- Snowflake
- Fabric SQL Database

### Supported Transformations

Fast Copy supports limited transformations:
- Column selection
- Column renaming
- Basic filtering
- Type conversion

### Requiring Fast Copy

For critical performance queries:
1. Right-click the query
2. Select **Require fast copy**
3. Query fails if fast copy cannot be used

---

## 🏗️ Staging for Complex Transformations

### When to Use Staging

Use staging when:
- Transformations don't fold to source
- Complex joins, aggregations, or filtering
- Source doesn't support query folding
- Need to leverage Fabric compute

### How Staging Works

```
Source → Staging Lakehouse → SQL DW Compute → Destination
```

### Enabling Staging

1. Right-click on the query
2. Select **Enable staging**
3. Query turns blue to indicate staging

### Split Query Pattern

For best performance with complex transformations:

1. **Query 1:** Data ingestion with Fast Copy (foldable steps only)
2. **Query 2:** Reference Query 1, apply complex transformations

```
Original Query:
  Source → Filter → Select → Group By (doesn't fold)

Split Queries:
  Query 1: Source → Filter → Select [Enable Staging + Fast Copy]
  Query 2: Reference Query 1 → Group By [Uses DW Compute]
```

### Staging Best Practices

- Enable staging for queries loading to Warehouse (required)
- Split queries at the first non-folding step
- Use "Extract previous" to automatically split

---

## 🔧 Modern Evaluator

### What is Modern Evaluator?

Modern Evaluator improves transformation performance for connectors that don't support full query folding.

### Supported Sources

- Azure Blob Storage
- ADLS Gen2
- Lakehouse
- Warehouse
- OData
- Power Platform Dataflows
- SharePoint Online List
- SharePoint folder
- Web

### When to Use

- Complex transformations on non-SQL sources
- Multi-file processing
- Power Query-heavy workloads

---

## 🧪 Partitioned Compute (Preview)

### What is Partitioned Compute?

Process multi-file sources in parallel partitions for improved performance.

### Use Cases

- Large multi-file datasets
- Files that don't support query folding
- High-volume transformations

### Recommendations

1. Choose partitioned compute over fast copy when source doesn't support folding
2. Load directly to staging or Warehouse for best performance
3. Use **Sample transform file** for consistent transformations across files

---

## 🎯 Data Destinations

### Destination Options

| Destination | Staging Required | Best For |
|-------------|------------------|----------|
| Lakehouse | No (but recommended) | Delta tables |
| Warehouse | Yes | T-SQL analytics |
| Azure SQL | No | Relational storage |
| Kusto Database | No | Time series analytics |

### Lakehouse Destination

```
Destination Settings:
├── Update method: Append or Replace
├── Table action: Overwrite schema, Append, Replace
└── Staging: Optional but improves performance
```

### Warehouse Destination

```
Destination Settings:
├── Update method: Append or Replace
├── Staging: Required
└── Schema: Auto-create or existing
```

---

## 📈 Performance Patterns

### Pattern 1: Simple EL (Extract-Load)

```mermaid
flowchart LR
    A[Source] -->|Fast Copy| B[Lakehouse]
```

**Settings:**
- Enable Fast Copy
- Minimal transformations
- Direct load

### Pattern 2: ETL with Staging

```mermaid
flowchart LR
    A[Source] -->|Fast Copy| B[Staging]
    B -->|DW Compute| C[Transformations]
    C --> D[Destination]
```

**Settings:**
- Enable Fast Copy on ingestion query
- Enable Staging
- Reference for transformations

### Pattern 3: Multi-Source Merge

```mermaid
flowchart LR
    A1[Source 1] --> B[Staging]
    A2[Source 2] --> B
    B --> C[Merge Queries]
    C --> D[Destination]
```

**Settings:**
- Stage each source
- Merge staged queries
- Leverage DW compute for joins

---

## 🆕 Capability Refresh (verified 2026-12-04)

Recommendations for newly covered Dataflow Gen2 capabilities. Stage labels follow the most specific Microsoft Learn article on 2026-12-04; nothing here has been executed in Fabric. Runnable steps: [Dataflow Gen2 authoring walkthrough](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md) and [migration assessment](../tutorials/capability-refresh/data-movement/05-migration-assessment/README.md). Feature references: [Dataflow Gen2](../features/dataflow-gen2.md), [migration and upgrade](../features/dataflow-gen2-migration-and-upgrade.md) and [AI prompt transform](../features/dataflow-gen2-ai-prompt-transform.md).

### Item type and migration

- **Create Dataflow Gen2 (CI/CD).** It is the default, and creation of classic (non-CI/CD) dataflows was removed in April 2026; existing classic items keep working. Use **Save as** to copy to a CI/CD item; Save As yields a separate item with a new logical id.
- **Gen1 to Gen2.** Options are export and import of a PQT, copy and paste, Save As, or the **Upgrade Wizard (public preview)**, an in-place upgrade that keeps id, name, schedule and connections. It is irreversible, carries no historic data or incremental refresh settings across, and the legacy Power BI Dataflows connector cannot read a Gen2 (CI/CD) item. Refresh each upgraded dataflow and rebind downstream consumers. Prefer Save As when you want to keep the Gen1.
- **Mapping data flow (MDF) transforms (GA).** Azure Data Factory and Synapse mapping data flows can be migrated or authored as Spark-based transforms in Dataflow Gen2, executed only through a pipeline Dataflow activity. This supersedes the older guidance that mapping data flows must always be rebuilt by hand in Power Query. There is no full parity: flowlets, the Data Flow Library and UDFs are unsupported, as are managed private endpoints and on-premises or VNet gateways. The built-in migration experience is generally available even though some in-product labels still read "(Preview)"; run the assessment first, because only eligible pipelines are offered and unsupported transformations need redesign. Spark-based execution bills under Dataflow Gen2 pricing. Compare with [migration patterns](./migration-patterns.md).

### Performance and destinations

- **Optimized copy to lakehouse (GA)** and the staged-data options change the engine path and duration, not the output. Compare both on your own volume instead of relying on the sample benchmark above.
- **Partitioned compute (public preview).** Prefer it over Fast Copy when the source does not fold; verify identical output to the single-pass run before adopting it.
- **Destinations.** Excel workbook and Snowflake destinations are GA (Snowflake is third-party; verify its behavior in the vendor's current documentation). Choose **Replace** for idempotent reruns because **Append** duplicates rows on a rerun.
- **Dynamic destination expressions and dynamic warehouse schema (public preview)** name a table from parameters. Test the resolved name in a non-production schema first.

### Reuse, authoring and operations

- **My queries (GA)** and **Shared queries (public preview)** both come from an `aka.ms` link that the matrix did not independently fetch; confirm feature names in the product, and never share queries that embed real connection details.
- **Authoring enhancements (public preview):** advanced edit for destination queries, data visuals, offset transform, custom sort, recent data, send email and query-result backup. They are UI-only, so keep them out of automated procedures.
- **Diagnostics download (GA)** and **refresh details in the Monitoring hub (public preview).** Download diagnostics for a slow refresh and compare per-step durations before changing staging or partitioning.
- **Public APIs with parameter values (public preview).** Dataflow with CI/CD only; use a Microsoft Entra user token because service principals are unsupported; a destination cannot be authored in the definition; and Learn lists a limitation where a Run API call can succeed while the refresh never completes. Refresh from the portal and use the API only for create, read, update and delete.
- **AI prompt transform (public preview).** Dataflow Gen2 (CI/CD) only, billed as Fabric AI Functions, VNet data gateway not supported, privacy levels required for other sources. Use a small sample first and review every output by hand; do not treat generated labels as authoritative.
- **Data Factory MCP (public preview)** for assistant-authored dataflows: see the [tooling note](./03-pipelines-data-movement.md#tooling-note-data-factory-mcp-public-preview). Verify the project before use; its repository link returned 404 on 2026-12-04.

---

## ✅ Optimization Checklist

### Before Publishing

- [ ] Check folding indicators (aim for all green)
- [ ] Enable Fast Copy for supported sources
- [ ] Enable Staging for complex transformations
- [ ] Split queries at first non-folding step
- [ ] Set appropriate update methods

### Query Design

- [ ] Filter early in the query
- [ ] Select only needed columns
- [ ] Avoid custom functions when possible
- [ ] Use native transformations over M code
- [ ] Test with representative data volumes

### Monitoring

- [ ] Check refresh history for errors
- [ ] Review execution times per query
- [ ] Monitor staging usage
- [ ] Track engine type (CopyActivity vs Mashup)

---

## ⚠️ Common Issues and Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| Slow refresh | No query folding | Enable staging, split queries |
| Memory errors | Large dataset in memory | Use fast copy, enable staging |
| Timeout | Complex transformations | Split queries, increase timeout |
| Failed refresh | Incompatible transformation | Check fast copy requirements |

---

## ⚖️ Dataflow vs Pipeline Decision

| Criterion | Use Dataflow Gen2 | Use Pipeline Copy |
|-----------|-------------------|-------------------|
| Transformation complexity | High | Low |
| Code preference | No-code/Low-code | Low-code/JSON |
| Data volume | Low to Medium | Medium to High |
| Power Query experience | Preferred | Not required |
| 150+ connectors needed | Yes | Use 50+ connectors |
| Fast Copy optimization | Yes | Yes (Copy activity) |

---

## 💡 Best Practices Summary

### Do's

- Enable Fast Copy for large data loads
- Use staging for complex transformations
- Split queries at non-folding steps
- Check folding indicators regularly
- Test with production-scale data

### Don'ts

- Don't use custom M functions when native exists
- Don't skip staging for Warehouse destinations
- Don't ignore folding indicators
- Don't combine Fast Copy with incompatible transforms
- Don't use inline transformations for heavy processing

---

## 🔗 Related Documents

| Document | Description |
|----------|-------------|
| [Pipelines & Data Movement](./03-pipelines-data-movement.md) | Pipeline-based data movement patterns |
| [Decision Guide](./10-decision-guide.md) | When to use Dataflow vs Pipeline |
| [Lakehouse Setup & Organization](./07-lakehouse-setup.md) | Lakehouse destination configuration |
| [Warehouse Setup & Configuration](./08-warehouse-setup.md) | Warehouse destination requirements |
| [Data Gateway Optimization](./02-data-gateway.md) | Gateway configuration for on-premises sources |

---

[⬆️ Back to Top](#dataflows-gen2-best-practices) | [📚 Best Practices](../best-practices.md) | [🏠 Home](../index.md)
