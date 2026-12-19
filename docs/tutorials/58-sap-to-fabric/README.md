[Home](../../index.md) > [Tutorials](../index.md) > SAP to Fabric Migration

# 🟦 Tutorial 58: SAP analytics → Microsoft Fabric migration

> **Last Updated**: 2026-12-18 | **Status**: ✅ Final | **Maintainer**: Platform Team

<div align="center" markdown>

![Difficulty](https://img.shields.io/badge/Difficulty-Advanced-red?style=for-the-badge)
![Category](https://img.shields.io/badge/Category-Migration-blue?style=for-the-badge)
![Time](https://img.shields.io/badge/Time-240--420%20min-orange?style=for-the-badge)
![Track](https://img.shields.io/badge/Track-Cloud%20Migration-purple?style=for-the-badge)

</div>

---

|  |  |
|---|---|
| **Difficulty** | ⭐⭐⭐⭐ Advanced |
| **Time** | ⏱️ 240-420 minutes (depends on how many calculation views and reports you inventory) |
| **Focus** | SAP ECC, S/4HANA, BW and HANA calculation-view analytics → Lakehouse tables and gold notebooks, served by a Direct Lake semantic model |

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## Table of contents

- [Overview](#overview)
- [What moves and what does not](#what-moves-and-what-does-not)
- [Assess the estate](#assess-the-estate)
- [Extraction paths into Fabric](#extraction-paths-into-fabric)
- [HANA object to Fabric mapping](#hana-object-to-fabric-mapping)
- [Rebuild pattern: the demo walkthrough](#rebuild-pattern-the-demo-walkthrough)
- [Interim pattern: DirectQuery to SAP HANA](#interim-pattern-directquery-to-sap-hana)
- [Validation and cutover](#validation-and-cutover)
- [Related reading](#related-reading)

---

## Overview

Many SAP analytics estates have the same shape. Transactional data sits in SAP ECC or S/4HANA. Reporting logic sits in BW queries or in HANA calculation views. A set of reports reads from those. Moving the analytics to Fabric means moving the data and then rebuilding the logic that turns SAP tables into numbers a finance or sales team trusts.

This tutorial covers two patterns.

1. **Rebuild** (the main one). Extract SAP tables into a Lakehouse, rebuild each calculation view as a gold table, and serve the gold tables through a Direct Lake semantic model.
2. **DirectQuery to SAP HANA** (interim or coexistence). A Power BI semantic model queries HANA live while the rebuild is under way, or for the reports that stay on HANA.

The rebuild pattern is shown against a demo that ships in this repo: [SAP sales and finance migration](../../use-cases/sap-sales-finance-migration.md). It has synthetic, SAP-shaped tables and two rebuilt calculation views, built by three notebooks. The demo tenant has no HANA system, so the DirectQuery pattern is a checklist and nothing in this tutorial claims it was run.

This is a personal project written from a Microsoft Fabric perspective. It does not claim SAP expertise. SAP table names and field names below are product schema and are spelled the way SAP spells them. Check any SAP-side detail with your own SAP team.

---

## What moves and what does not

| SAP side | What it holds | What happens in Fabric |
|---|---|---|
| ECC tables (`VBAK`, `VBAP`, `VBRK`, `VBRP`, `MARA`, `KNA1`, `BKPF`, `BSEG`, `TCURR`) | Orders, billing, materials, customers, FI documents, exchange rates | Extracted as-is into bronze, then conformed in silver |
| S/4HANA `ACDOCA` (universal journal) | One table of journal entry line items. In S/4HANA it takes the place of the `BKPF` and `BSEG` pair for reporting | Extracted as one bronze table. The silver step that joins `BKPF` and `BSEG` in the demo becomes a read of `ACDOCA` plus the header fields you need |
| BW InfoProviders and queries | Modelled data with query-level logic | The data is extracted (Open Hub, or the SAP tables underneath). Query logic is rebuilt in gold or in the semantic model |
| HANA calculation views | Joins, aggregations, currency conversion, hierarchies, parameters | Rebuilt as notebooks that write gold tables. See the mapping table below |
| SAP business logic in ABAP | Pricing, posting rules, authorizations | Stays in SAP. This tutorial does not move it |
| Reports on BW or HANA | Dashboards, exports, scheduled outputs | Rebuilt on a semantic model, report by report |

The demo uses ECC shapes because they are the tables most estates still extract from. `ACDOCA` is described here and not generated.

---

## Assess the estate

Do the inventory before choosing an extraction path. A calculation view that nobody opens is a candidate to retire, not to rebuild.

1. List the calculation views and BW queries that someone still uses, and the reports built on them. Record the owner, the last time it ran, and how many people open it.
2. For each calculation view, note its type (graphical, SQL script, table function), the tables it reads, whether it has input parameters or variables, and whether it converts currency or units.
3. List the hierarchies it uses and whether each is a level hierarchy or a parent-child hierarchy.
4. List the analytic privileges that restrict who sees which rows.
5. List the extractors and the schedules that feed BW, and which ones nobody has looked at in years.
6. Size the source tables: row counts and yearly growth. The document tables (`BSEG` or `ACDOCA`) are usually the largest.
7. Record which SAP releases you run (ECC 6.0 enhancement pack, S/4HANA version, BW or BW/4HANA), because the extraction paths below depend on them.
8. Ask who owns the SAP licence and whether it covers the extraction method you pick. See the licensing note under the extraction table.

The output is a table with one row per object and a decision: rebuild, retire, or leave on HANA for now.

---

## Extraction paths into Fabric

Statuses below were checked on Microsoft Learn on 2026-12-18. Where Learn states no status, the table says so, and the matrix row records what the repo knows from other sources. The matrix is [`fabric-capability-coverage.yaml`](../../validation/fabric-capability-coverage.yaml). Check Learn again before you commit to a path, because these features change.

| Path | Runs in | Status on Learn (2026-12-18) | Matrix row id |
|---|---|---|---|
| [SAP HANA connector](https://learn.microsoft.com/power-query/connectors/sap-hana/overview) | Dataflow Gen2 | General availability | `dm-connector-sap-hana-dataflow` |
| [SAP HANA connector](https://learn.microsoft.com/fabric/data-factory/connector-sap-hana-overview) | Pipeline Copy and Lookup, Copy job (full and incremental) | No status stated | `dm-connector-sap-hana-pipeline-copyjob` |
| [SAP BW Application Server and Message Server](https://learn.microsoft.com/power-query/connectors/sap-bw/application-setup-and-connect) | Dataflow Gen2 | General availability | `dm-connector-sap-bw-dataflow` |
| [SAP Table Application Server and Message Server](https://learn.microsoft.com/fabric/data-factory/connector-sap-table-application-server-overview) | Pipeline, Copy job | No status stated | `dm-connector-sap-table` |
| [SAP BW Open Hub](https://learn.microsoft.com/fabric/data-factory/connector-sap-bw-open-hub-application-server-overview) | Pipeline, Copy job (Copy job does full load only) | No status stated | `dm-connector-sap-bw-open-hub` |
| [Mirroring for SAP](https://learn.microsoft.com/fabric/mirroring/sap) through SAP Datasphere (S/4HANA, ECC, BW/4HANA, BW, Datasphere). SAP Datasphere Premium Outbound Integration pricing applies | Mirrored database | No status stated on the Learn page. The matrix records GA from earlier sources | `dm-mirror-sap-datasphere` |
| Copy job from SAP Datasphere Outbound (change data capture) | Copy job | No status stated on Learn. The matrix records GA | `dm-copyjob-cdc-sap-datasphere` |
| Copy job with the SAP ABAP add-on (S/4HANA, ECC 6.0 EhP 8, BW/4HANA, BW 7.50; needs a gateway from May 2026; full and watermark copy, no change data capture) | Copy job | No status stated on Learn. The matrix records public preview, from the June 2026 Fabric feature summary | `dm-copyjob-sap-abap-addon` |
| [Open Mirroring partners](https://learn.microsoft.com/fabric/mirroring/open-mirroring-partners-ecosystem) for SAP | Partner product writing to an open mirrored database | Partner products, so no Fabric status | `dm-open-mirroring-sap-partners` |
| [SAP Datasphere Premium Outbound Integration](https://learn.microsoft.com/azure/sap/workloads/extract-sap-data) to ADLS Gen2, then OneLake shortcuts | SAP Datasphere, storage, Lakehouse shortcut | No status stated | `dm-sap-datasphere-outbound-shortcuts` |
| [DirectQuery to SAP HANA](https://learn.microsoft.com/power-query/connectors/sap-hana/overview) in a Power BI semantic model (not an extraction path; see the interim pattern) | Power BI semantic model | General availability for the connector | `analytics-pbi-directquery-sap-hana` |

The partner products for Open Mirroring are listed on the Learn page linked in the table. This tutorial does not compare them.

Licensing note: The Learn page on [extracting SAP data](https://learn.microsoft.com/azure/sap/workloads/extract-sap-data) cites SAP Note 3255746, "Unpermitted usage of ODP Data Replication APIs", and tells readers to check it against their SAP licensing. This tutorial gives no reading of that note. Ask the team that owns your SAP contract before you pick an extraction method that uses ODP.

Existing pages cover the SAP setup steps and the gateway side, so they are not repeated here: [Mirroring](../../features/mirroring.md), [Copy job CDC](../../features/copy-job-cdc.md), [VNet data gateway](../../features/vnet-data-gateway.md) and [Tutorial 23](../23-shir-data-gateways/README.md). SAP HANA listens on port 30015 by default, and the gateway page lists it.

---

## HANA object to Fabric mapping

"One to one?" means the Fabric construct does the same job with the same behaviour. "Partly" and "no" rows say why. None of these rows is an automatic conversion: you read the HANA object and write its replacement.

| HANA object | Fabric target | One to one? | What changes |
|---|---|---|---|
| Graphical calculation view | A notebook that reads silver tables and writes a gold table | Partly | Joins, projections, unions and aggregations map directly to Spark. The graph itself is not imported, so you read each node and write the code. |
| SQL-script calculation view and table function | A notebook using Spark SQL or PySpark | Partly | Plain `SELECT` logic ports with small syntax changes. SQLScript is not Spark SQL, and anything procedural (variables, loops, cursors) has to be rewritten. |
| Attribute view | A dimension table in silver or gold, related to the fact table in the semantic model | Yes | An attribute view is a set of descriptive fields joined to a key. A dimension table plus a relationship does the same job. |
| Analytic view | A gold fact table joined to dimensions, with measures defined in the semantic model | Yes | The star join becomes a gold table or model relationships. Measure definitions move to DAX. |
| Level hierarchy | Level columns in the gold table, and a hierarchy defined in the semantic model | Yes | The levels become real columns, which is how the demo carries account level 1, 2 and 3. |
| Parent-child hierarchy | Level columns flattened in a notebook, or DAX path functions in the model | Partly | A parent-child tree has no fixed depth. You either flatten it to a fixed number of levels (the demo does this for the GL hierarchy) or handle depth in DAX. Ragged branches need a decision on how to fill missing levels. |
| Currency conversion | A silver rate table (`silver_sap_fx_rate`) joined to the fact in a gold notebook | Partly | HANA converts inside the view. In Fabric you build the rate lookup yourself. `TCURR` stores the valid-from date inverted (`GDATU` is `99999999` minus the date, as text), and `UKURS` is negative when the rate is an indirect quote. Convert `GDATU` back to a date, turn a negative `UKURS` into `1 / abs(UKURS)`, apply `TFACT / FFACT`, and take the latest rate on or before the document date. Get this wrong and the totals look plausible and are wrong. |
| Unit conversion | A conversion-factor table (from the SAP unit tables) joined in a notebook | Partly | HANA uses its configured conversion tables inside the view. In Fabric you extract those tables and join them, and you decide what happens when a factor is missing. The demo does not convert units. |
| Input parameter | A parameter cell at the top of the gold notebook | Partly | A HANA input parameter is chosen when the view is queried. A notebook parameter is chosen when the notebook runs, so the result is fixed until the next run. For a choice the report user makes, keep both values in the gold table or use a field parameter in the model. |
| Variable | A slicer or report filter | Yes | A variable filters rows. A slicer does the same on the report, with the difference that default and mandatory-value behaviour is something you set up by hand. |
| Calculated column | A column computed in the notebook, or a DAX measure | Yes | Signed amounts are the standard example. In FI line items `SHKZG` is `S` for debit and `H` for credit, and the demo turns that into a signed amount in silver (debit positive, credit negative) so every later sum is correct. |
| Restricted column | A DAX measure using `CALCULATE` with a filter | Yes | A restricted column is a measure limited by a filter value, for example revenue for one material group. |
| Analytic privilege | Row-level security roles on the semantic model, and OneLake security where the Lakehouse is queried directly | No | Privileges are defined in HANA against attribute values and assigned to SAP users. Fabric roles are defined on the model and mapped to Entra users or groups, so the rules and the user mapping are rewritten, not carried across. See [OneLake security](../../features/onelake-security.md). |

Rows marked "Yes" still need testing. The reconciliation section below is how you test them.

---

## Rebuild pattern: the demo walkthrough

The demo is [SAP sales and finance migration](../../use-cases/sap-sales-finance-migration.md). It rebuilds two calculation views, a sales revenue view with currency conversion and a general-ledger P&L over an account hierarchy. The numbers in it are synthetic and every company, customer and plant name is invented.

The demo company codes are 1000 (USD, US), 2000 (EUR, DE), 3000 (GBP, GB) and 4000 (JPY, JP). Sales organizations 1010, 2010, 3010 and 4010 map to those codes. There are seven material groups: `ZPUMPS`, `ZVALVES`, `ZSENSORS`, `ZDRIVES`, `ZSEALS`, `ZSPARES` and `ZSERVICE`.

### Step 1: land the SAP tables in bronze

[`notebooks/bronze/91_sap_erp_extract.py`](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/bronze/91_sap_erp_extract.py) loads the SAP-shaped parquet files as they are into `lh_bronze.bronze_sap_*` tables: `t001`, `tvko`, `mara`, `kna1`, `vbak`, `vbap`, `vbrk`, `vbrp`, `bkpf`, `bseg`, `tcurr` and `gl_hierarchy`. Column names stay as SAP spells them. In a real migration this notebook is replaced by one of the extraction paths above. Everything after it stays the same.

### Step 2: conform in silver

[`notebooks/silver/91_sap_erp_conformed.py`](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/silver/91_sap_erp_conformed.py) renames to snake_case, types the dates and builds four tables.

| Silver table | Built from | What it does |
|---|---|---|
| `silver_sap_billing_item` | `VBRK`, `VBRP`, `MARA`, `TVKO` | One row per billing item, with material group, sales organization and company code attached |
| `silver_sap_order_item` | `VBAK`, `VBAP` | One row per order item |
| `silver_sap_gl_line` | `BKPF`, `BSEG` | One row per GL line, with a signed amount from `SHKZG` (`S` debit positive, `H` credit negative) |
| `silver_sap_fx_rate` | `TCURR` | `GDATU` turned back into a valid-from date, indirect quotes resolved to a direct rate, and a valid-to date derived |

This is where the field-name mapping a migration team has to document is written down in code.

### Step 3: rebuild the calculation views in gold

[`notebooks/gold/91_sap_calc_views.py`](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/gold/91_sap_calc_views.py) starts with a parameter cell:

```python
TARGET_CURRENCY = "USD"
RATE_TYPE = "M"
```

These two values play the part of HANA input parameters. Change them and rerun to get the same views in another currency or rate type.

The conversion rule is the one in the mapping table. A rate is `UKURS` when `UKURS` is positive and `1 / abs(UKURS)` when it is negative. The converted amount is `amount * rate * TFACT / FFACT`. The rate used is the latest one whose valid-from date is on or before the billing date. In the demo, the pound is stored as an indirect quote (negative `UKURS`) and the yen has `FFACT` of 100, so both special cases are exercised.

The notebook writes two tables.

- `gold_sap_sales_revenue`: month by sales organization by company code by material group by customer country. It holds billed net in document currency and in the target currency, ordered net in the target currency, quantity and billing document count.
- `gold_sap_gl_pnl`: month by company code by hierarchy level 1, 2 and 3 by account. It holds the signed amount in local currency and in the target currency.

The GL hierarchy is a flattened parent-child tree. Level 1 is "Operating profit" (`PL`) or "Balance sheet" (`BS`). Level 2 is "Gross margin" (`GM`) or "Operating expenses" (`OPEX`). Level 3 is one of `REV`, `COGS`, `PERS`, `SELL` and `ADMIN`. The leaves are `HKONT` accounts.

### Step 4: serve through Direct Lake

The gold tables are the only tables the semantic model reads. Connect the model with [Direct Lake](../../features/direct-lake.md), define the measures there, add the hierarchy on the three level columns, and build the report on it. The use-case page lists the report pages and the questions the Data Agent is set up to answer. The deployment manifest is [`sap-sales-finance-migration.yaml`](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/usecases/sap-sales-finance-migration.yaml).

### What to carry over to your own estate

- Keep bronze as extracted, with SAP names. It is the proof of what SAP sent.
- Put every renaming and every sign or date fix in silver, in one place.
- Put business logic (conversion, roll-ups, parameters) in gold, one notebook per calculation view or per small group of them.
- Give each gold table a grain you can state in one sentence.

---

## Interim pattern: DirectQuery to SAP HANA

Use this when the rebuild is not finished and reports must keep working, or for reports that stay on HANA. It is a checklist for the Power BI service and Desktop. The demo tenant has no HANA system, so none of these steps were run for this tutorial.

Checklist

1. Confirm the HANA release and that the calculation view you want is activated and exposed.
2. In Power BI Desktop, connect with the SAP HANA connector and choose DirectQuery.
3. Choose the mode before you build anything. Multidimensional mode is the default. Relational mode is the alternative. You cannot switch the mode of an existing report.
4. Select the calculation view and let HANA do the aggregation.
5. Publish to a Fabric workspace.
6. Install and register an on-premises data gateway that can reach HANA (port 30015 by default; see the [VNet data gateway page](../../features/vnet-data-gateway.md) and [Tutorial 23](../23-shir-data-gateways/README.md)).
7. Map the data source to the gateway in the semantic model settings, set credentials, and test a refresh of the connection.
8. Record who owns the HANA-side privileges, since users query HANA through the model.

Limits (from [Microsoft Learn, DirectQuery and SAP HANA](https://learn.microsoft.com/power-bi/connect-data/desktop-directquery-sap-hana), updated 2025-11-11)

- Multidimensional mode queries a single view per report. It has no calculated columns and no relationships. All aggregation happens in HANA.
- Parent-child hierarchies are not visible in Power BI.
- SAP HANA variables cannot be changed in the Power BI service after you publish.
- Relational mode allows several views, calculated columns and relationships. Non-additive measures can give wrong results there.
- Relational mode cannot connect to a HANA system configured with TLS.
- The mode cannot be switched for an existing report.

The practical reading is that this pattern keeps today's reports running but puts a ceiling on what you can model, and it keeps HANA in the query path. Treat it as a bridge. The GL hierarchy in the demo is an example of what the rebuild pattern handles that multidimensional DirectQuery cannot show.

---

## Validation and cutover

Compare the rebuilt gold tables with SAP before anyone is asked to trust them. Run the checks for each calculation view you rebuild.

1. **Totals.** For each company code and period, compare gold totals with the SAP source: billed net from `VBRP` for sales, and `BSEG` amounts for finance.
2. **Currency.** Pick documents from every currency, including any with an indirect rate or a factor other than 1. Recompute the converted amount by hand from `TCURR` and compare. Include a document dated just before and just after a rate change.
3. **Sign.** Confirm that revenue and expense accounts come out with the sign the finance team expects, and that each document's debits and credits net to zero.
4. **Hierarchy.** Check that the total at every level equals the total of its children, and that the sum at level 1 equals the source total for the company code.
5. **Parameters.** Rerun with another target currency and check the numbers again.
6. **Row-level security.** Sign in as users from different roles and compare what they see with what they see in HANA today.

Then run both systems side by side for at least one full close cycle, with a named person comparing the two on agreed reports. Cut over report by report, not all at once. After a report has moved, keep its HANA view available for a set period, then retire it.

---

## Related reading

- [Migration patterns](../../best-practices/migration-patterns.md): the general method table and the SAP section that points here
- [Mirroring](../../features/mirroring.md): SAP mirroring through SAP Datasphere
- [Copy job CDC](../../features/copy-job-cdc.md)
- [VNet data gateway](../../features/vnet-data-gateway.md): HANA port 30015 and gateway setup
- [Tutorial 23: SHIR and data gateways](../23-shir-data-gateways/README.md)
- [Direct Lake](../../features/direct-lake.md)
- [OneLake security](../../features/onelake-security.md)
- [Tutorial 13: Migration planning](../13-migration-planning/README.md)
- [SAP sales and finance migration use case](../../use-cases/sap-sales-finance-migration.md)

---

> **Navigation:** [⬅️ 57: Databricks Better Together](../57-databricks-better-together/README.md) | [Tutorials Home](../index.md) | [Migration Planning ➡️](../13-migration-planning/README.md)
