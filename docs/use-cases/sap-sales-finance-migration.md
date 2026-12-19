---
hero: assets/heroes/manufacturing.svg
hero_alt: SAP sales and finance analytics rebuilt on Microsoft Fabric
type: feature
---
# SAP Sales and Finance Migration: Rebuilding HANA Calculation Views on Microsoft Fabric

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Industry:** Industrial manufacturing (pumps and valves)
> **Source system:** SAP ECC, shown as synthetic SAP-shaped tables
> **Fabric SKU:** F64 for the POC, much less for this demo
> **Pattern:** Rebuild the analytics on Fabric, serve it through Direct Lake

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy sap-sales-finance-migration
    python -m scripts.demo_deploy validate sap-sales-finance-migration
    python -m scripts.demo_deploy local-run sap-sales-finance-migration
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** a workspace for the use case, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (bronze, silver, gold), a bronze-silver-gold pipeline, a Direct Lake model over `gold_sap_sales_revenue` and `gold_sap_gl_pnl`, a report, and a published Data Agent.

![Status](https://img.shields.io/badge/status-demo-green)
![Source](https://img.shields.io/badge/source-SAP%20ECC%20(synthetic)-blue)
![Fabric](https://img.shields.io/badge/platform-Microsoft%20Fabric-purple)

---

## Summary

Halvorne Flow Technologies is a made-up mid-size maker of industrial pumps and valves. It runs SAP ECC across four company codes in four currencies. Its sales and finance reporting lives in two places: a pair of HANA calculation views that the sales team uses, and a set of BW reports that finance uses at month end. The company wants both on Fabric, and it wants to retire the BW system.

This page follows that migration for two calculation views: a sales revenue view with currency conversion, and a general ledger profit and loss view over an account hierarchy. It shows which SAP tables feed them, how the data moves through bronze, silver and gold, how each HANA construct is rebuilt, what the report shows, and how to deploy the whole thing into a demo tenant.

The pattern is a rebuild. The SAP tables are extracted into a Lakehouse. The logic that used to sit inside calculation views becomes notebook code that anyone with Spark skills can read and change. The result is two gold tables behind a Direct Lake model. A migration team can use the demo as a worked example of the decisions involved, and a customer can use it to see what the end state looks like before any real SAP system is touched.

Everything here is synthetic. There is no SAP system behind the demo, no SAP connector was run, and no HANA view was exported. The tables are generated with the names and shapes SAP uses, so the mapping work is realistic even though the rows are invented. [What the demo does not show](#9-what-the-demo-does-not-show) says exactly where that line is.

---

## 1. Business context

### 1.1 Company profile

Halvorne Flow Technologies is fictional, and so is every customer and person in the data. The profile below is what the generator encodes.

| Attribute | Value |
|-----------|-------|
| Business | Industrial pumps, valves and the parts and service that go with them |
| ERP | SAP ECC, one production client |
| Company codes | 1000 (United States, USD), 2000 (Germany, EUR), 3000 (United Kingdom, GBP), 4000 (Japan, JPY) |
| Sales organizations | 1010, 2010, 3010 and 4010, one per company code |
| Material groups | ZPUMPS, ZVALVES, ZSENSORS, ZDRIVES, ZSEALS, ZSPARES, ZSERVICE |
| History | About 24 months of billing and ledger postings |
| Reporting today | Two HANA calculation views for sales, BW queries for finance |
| Group reporting currency | USD |

Each sales organization bills in its own currency. A German customer is invoiced in euros, a Japanese customer in yen. The group reports in dollars, so every revenue number that leaves the regional view has to be converted, and the rate that applies depends on the date.

### 1.2 What is wrong with the current setup

These are the problems that usually start an SAP analytics migration. None of them is specific to this company.

1. The sales calculation view converts currency inside the view. Nobody on the sales team can say which rate it uses without opening the view definition, and the person who built it left two years ago.
2. Finance runs its P&L from BW. The account hierarchy is maintained in a financial statement version in SAP, and the BW queries copy it. When the two drift, the P&L stops matching the ledger.
3. The currency effect is invisible. A regional head sees revenue in dollars rise or fall and cannot tell how much of that is selling more and how much is the euro moving against the dollar.
4. Every new question needs a developer. Adding a column to a calculation view means a change request, a transport and a wait.
5. The HANA licence and the BW system are expensive to keep for what is, in the end, two sets of reports.
6. Order intake and billing sit in different views, so nobody can easily see what has been ordered but not yet billed.

### 1.3 What the company wants

The sales and finance teams asked for the same numbers they have today, in dollars at the right rate, with the hierarchy intact, in a tool they already use. They also asked for two things the old setup could not do well: a clear split between volume and currency, and the ability to ask questions in plain English.

The IT team has a constraint. SAP stays. ECC remains the system of record, and nothing in this project changes how documents are posted. Fabric reads from SAP and never writes back.

---

## 2. Solution architecture

### 2.1 Data flow

```mermaid
graph LR
    subgraph SAP["SAP ECC (synthetic here)"]
        SD[Sales and billing<br/>VBAK VBAP VBRK VBRP]
        MD[Master data<br/>T001 TVKO MARA KNA1]
        FI[Finance<br/>BKPF BSEG]
        FX[Rates<br/>TCURR]
        HI[Account hierarchy]
    end

    subgraph Fabric
        BRZ[Bronze<br/>lh_bronze]
        SLV[Silver<br/>lh_silver]
        GLD[Gold<br/>lh_gold]
        SM[Direct Lake<br/>semantic model]
        RPT[Report]
        DA[Data Agent]
    end

    SD --> BRZ
    MD --> BRZ
    FI --> BRZ
    FX --> BRZ
    HI --> BRZ
    BRZ --> SLV --> GLD --> SM
    SM --> RPT
    SM --> DA
```

In a real migration the arrows on the left are extraction jobs. Which connector fits depends on the SAP release and the licence, and the tutorial covers the options. In the demo, the arrows on the left are a data generator that writes twelve parquet files, one per bronze table. Everything from bronze onward is the same code you would run against extracted data.

### 2.2 Medallion layers

The three layers do different jobs here, and the split follows the work a migration team has to do.

Bronze keeps SAP as SAP spells it. Table names, field names and formats are untouched: uppercase column names, dates as eight-character strings, amounts as stored. A reader who knows SAP can open a bronze table and recognize it. A reader who does not can look the field up. Nothing is renamed, because renaming at the point of extraction hides the mapping that someone will need later.

Silver is where SAP's conventions are undone. Column names become snake_case. Date strings become dates. Header and item tables are joined. The debit and credit indicator becomes a signed number. The rate table, which SAP stores in a way that surprises people, becomes a clean table of rates with a start and an end date.

Gold is where the two calculation views live. Each is one table with one clear grain, built by a notebook with a parameter cell at the top.

### 2.3 Notebooks

The demo ships three notebooks, one per layer, all numbered 91 so they sort together and stay clear of the other use cases.

| Layer | Notebook | What it does |
|-------|----------|--------------|
| Bronze | `notebooks/bronze/91_sap_erp_extract` | Loads the twelve parquet files as they are into `lh_bronze.bronze_sap_*` and adds load metadata |
| Silver | `notebooks/silver/91_sap_erp_conformed` | Builds the four silver tables: billing items, order items, GL lines and FX rates |
| Gold | `notebooks/gold/91_sap_calc_views` | Takes the target currency and rate type as parameters and builds the two gold tables |

The notebooks are Databricks-format source files, the same format the other use cases use, so they import into Fabric the same way.

---

## 3. The source data model

SAP ECC has thousands of tables. A sales and finance rebuild needs a dozen. This section goes through them in the order a migration team would meet them: organization, master data, sales documents, billing documents, ledger, rates and hierarchy.

### 3.1 Organization and master data

| Bronze table | SAP table | Key fields | What it holds |
|--------------|-----------|------------|---------------|
| `bronze_sap_t001` | T001, company codes | BUKRS, BUTXT, WAERS, LAND1 | The four legal entities, their local currency and country |
| `bronze_sap_tvko` | TVKO, sales organizations | VKORG, VTEXT, BUKRS | Which company code each sales organization posts to |
| `bronze_sap_mara` | MARA, general material data | MATNR, MAKTX, MTART, MATKL, MEINS | The product master: description, material type, material group, base unit |
| `bronze_sap_kna1` | KNA1, customer master | KUNNR, NAME1, LAND1, ORT01, KDGRP | Customer name, country, city and customer group |

Two details are worth knowing before looking at the others.

MATNR is 18 characters and KUNNR is 10, both padded with leading zeros. A material number that looks like 12345 on screen is stored as 000000000000012345. SAP shows the short form in the interface and stores the long one. Any join between tables has to use the stored form, and any export that strips the zeros in one table and not another will silently lose rows. The generator pads the same way SAP does, so the joins in silver behave the way they do on a real extract.

T001 is small, but it is the table that carries the local currency. The gold P&L reports in the company code's own currency before it converts, so the currency in WAERS follows every ledger line through the pipeline.

The generator invents all names. No real company, person or plant appears in any table, and the fictional-names test in the repository checks that.

### 3.2 Sales documents

| Bronze table | SAP table | Key fields | What it holds |
|--------------|-----------|------------|---------------|
| `bronze_sap_vbak` | VBAK, sales document header | VBELN, AUDAT, VKORG, VTWEG, SPART, KUNNR, NETWR, WAERK | One row per sales order: date, sales organization, distribution channel, division, sold-to customer, net value and document currency |
| `bronze_sap_vbap` | VBAP, sales document item | VBELN, POSNR, MATNR, KWMENG, NETWR | One row per order line: material, ordered quantity and net value |

VBAK and VBAP are the order side. They answer how much customers ordered and when. The order date AUDAT is a string in the form YYYYMMDD, which is how SAP hands dates to an extractor.

NETWR appears on both the header and the item. On the item it is the net value of that line in the document currency. On the header it is the total. The silver notebook uses the item value, because the item carries the material and the material group, and the group is what the report slices by.

WAERK is the document currency. For this company it is always the currency of the sales organization's company code. Real systems are less tidy, and a customer can be invoiced in a currency that is neither the local nor the group currency. The conversion logic in this demo does not assume the document currency equals the local one; it looks the rate up by the document currency every time.

### 3.3 Billing documents

| Bronze table | SAP table | Key fields | What it holds |
|--------------|-----------|------------|---------------|
| `bronze_sap_vbrk` | VBRK, billing document header | VBELN, FKART, FKDAT, VKORG, KUNAG, NETWR, WAERK | One row per invoice: billing type, billing date, sales organization, payer, net value, currency |
| `bronze_sap_vbrp` | VBRP, billing document item | VBELN, POSNR, MATNR, FKIMG, NETWR, AUBEL, AUPOS | One row per invoice line: material, billed quantity, net value and the order and order item it came from |

Billing is the revenue side. The billing date FKDAT is the date the rate has to match: revenue is converted at the rate in force on the day it was billed, not on the day it was ordered and not at month end.

AUBEL and AUPOS are the link back to the order. A billing item records the sales order number and item it was created from, which is how the demo ties billed value to ordered value. In the generated data, billing follows the order by zero to thirty days. That lag is what makes the order intake against billing page worth looking at: orders placed late in a month show up as billing in the next one.

VBRP is the largest sales table in the demo, at roughly 40,000 rows over two years. That is small by SAP standards and large enough that the month-by-month aggregates are not trivial.

### 3.4 The ledger

| Bronze table | SAP table | Key fields | What it holds |
|--------------|-----------|------------|---------------|
| `bronze_sap_bkpf` | BKPF, accounting document header | BUKRS, BELNR, GJAHR, BLART, BUDAT, WAERS | One row per posted document: company code, number, fiscal year, document type, posting date, currency |
| `bronze_sap_bseg` | BSEG, accounting document segment | BUKRS, BELNR, GJAHR, BUZEI, HKONT, SHKZG, DMBTR, WRBTR | One row per line: account, debit or credit, amount in local currency and amount in document currency |

BKPF and BSEG are the finance side. A document posts as a set of lines that sum to zero: whatever is debited is credited somewhere else. The generator builds every document that way, and the tests check that each one balances. The segment table holds around 125,000 lines.

Three document types appear in the generated data.

| BLART | Meaning in the demo | Typical posting |
|-------|---------------------|-----------------|
| RV | Billing document transferred to accounting, so revenue | Credit revenue, debit receivables |
| WL | Goods issue, so cost of sales | Debit cost of sales, credit inventory |
| SA | General ledger posting, so operating expenses | Debit an expense account, credit a bank or accrual account |

The revenue documents line up with the billing documents. The cost of sales and operating expense postings are sized so that the margin looks like an industrial manufacturer's and not like a retailer's.

SHKZG is the field that most often goes wrong in a rebuild. It holds S for debit and H for credit, and the amount fields DMBTR and WRBTR are always positive. The sign is in the indicator, not in the number. Anyone who sums DMBTR without looking at SHKZG gets a total that adds debits and credits together. Section 5 shows how the silver layer handles it.

DMBTR is the amount in the local currency of the company code. WRBTR is the amount in the document currency. For the P&L the demo uses DMBTR and then converts to the target currency, so a euro posting in company code 2000 is a euro amount by the time it reaches gold.

### 3.5 Rates and hierarchy

| Bronze table | SAP table | Key fields | What it holds |
|--------------|-----------|------------|---------------|
| `bronze_sap_tcurr` | TCURR, exchange rates | KURST, FCURR, TCURR, GDATU, UKURS, FFACT, TFACT | Rates by type, from currency, to currency and valid-from date |
| `bronze_sap_gl_hierarchy` | Financial statement version (modelled as a tree) | node_id, parent_node_id, node_text, level, HKONT | The account hierarchy: nodes, their parents, their level, and the account on each leaf |

The rate table holds more surprises than any other table in the model, and the next section is about it. The hierarchy is not a single SAP table. In ECC it is a financial statement version, stored in a few configuration tables, and in a real project the extraction step flattens it into a node table. The demo skips the configuration tables and starts at the flattened node table, which is what a migration team would want to land in bronze.

---

## 4. Currency rates: the part that goes wrong

Currency conversion is where a rebuilt calculation view most often gives numbers that look plausible and are wrong. The demo's TCURR table keeps three of SAP's habits on purpose.

### 4.1 Inverted dates

GDATU is the date from which a rate is valid. SAP stores it inverted: the stored value is 99999999 minus the date written as YYYYMMDD. A rate valid from 1 March 2025 is stored as 79749698 in a string field. The reason is old: it lets a database read the newest rate first with an ascending sort.

An extractor that does not know this delivers the raw string. The silver notebook turns it back into a date and calls the column valid_from. Without that step, a join on date compares an inverted number with a real date and matches nothing, or matches the wrong row.

### 4.2 Indirect quotes

UKURS is the rate. In SAP's convention a positive value is a direct quote: units of the local currency per unit of the foreign one. A negative value is an indirect quote, and its meaning is the reciprocal. In the demo data the euro rate is stored directly, and the pound is stored as an indirect quote, with a negative UKURS.

The silver rule is short. If UKURS is positive, the rate is UKURS. If it is negative, the rate is 1 divided by the absolute value. A table that mixes both conventions, as a real TCURR does, gives wrong results if the negative sign is read as a minus. The pound would convert to negative revenue.

### 4.3 Ratio factors

FFACT and TFACT scale the rate. Japanese yen is the usual example. A rate of 0.0067 dollars to the yen is awkward to store and to read, so SAP stores a rate for 100 yen, with FFACT set to 100. The conversion is amount times rate times TFACT divided by FFACT. If the factors are ignored, yen revenue comes out a hundred times too large.

In the demo the yen rows carry an FFACT of 100, and the silver notebook applies the factors when it resolves each row into rate_to_target.

### 4.4 Which rate is in force

A rate is valid from its date until the next rate's date. The silver table silver_sap_fx_rate has a valid_from and a valid_to for every row, and valid_to is the next row's valid_from minus one day. The rate for a billing date is the row with the latest valid_from on or before that date, for the right currency pair and rate type.

The demo carries monthly rates with real movement, so the rate changes inside the history and the choice of rate matters. A fixed rate would give the same revenue as the real one only if the currencies did not move, and they do.

---

## 5. Silver: conforming SAP

The silver notebook produces four tables. Each answers a specific question a report asks, and each hides one piece of SAP knowledge so the gold notebook does not need it.

### 5.1 silver_sap_billing_item

This table joins the billing header VBRK to the billing item VBRP, then to the material master MARA, the sales organization TVKO and the customer master KNA1. One row is one invoice line, with the material group, the sales organization, the company code the sales organization belongs to, the customer's country, the billing date as a real date, the net value in document currency and the billed quantity. Columns are snake_case, and the SAP source field is named in a comment beside each one, so a person comparing against the old calculation view can find the original.

### 5.2 silver_sap_order_item

This table joins the order header VBAK to the order item VBAP. One row is one order line, with the order date, the sales organization, the material, the ordered quantity and the net value in document currency. The gold view uses it to answer how much was ordered each month, which is a different number from how much was billed.

### 5.3 silver_sap_gl_line

This table joins the accounting header BKPF to the segment BSEG, and attaches the hierarchy leaf for the account. The column signed_amount_local holds the debit and credit logic: plus DMBTR where SHKZG is S, and minus DMBTR where it is H. That is the one place in the pipeline where SHKZG is read.

After this step, sums behave. The signed amounts of every document add up to zero, and any subtotal of the ledger is an ordinary sum.

### 5.4 silver_sap_fx_rate

This table resolves TCURR as described in section 4. Each row has a currency pair, a rate type, valid_from, valid_to and rate_to_target, the rate with indirect quotes and factors already applied. A join on this table needs no knowledge of SAP's storage rules.

---

## 6. Gold: two calculation views rebuilt

The gold notebook has a parameter cell at the top.

```python
TARGET_CURRENCY = "USD"
RATE_TYPE = "M"
```

Those two values are the notebook's version of HANA input parameters, and section 7 comes back to them. Everything below reads them, so changing the reporting currency to euros means changing one line and rerunning.

### 6.1 The sales revenue view: gold_sap_sales_revenue

The original HANA view answers a plain question: what did we bill, by sales organization, material group and customer country, in a currency of my choice? The rebuilt table has this grain: one row per month, sales organization, company code, material group, customer country and document currency.

| Column | Meaning |
|--------|---------|
| month | Billing month |
| sales_org | VKORG |
| company_code | BUKRS of the sales organization |
| material_group | MATKL from the material master |
| customer_country | LAND1 from the customer master |
| document_currency | The currency the invoice was issued in |
| target_currency | The notebook parameter, USD by default |
| billed_net_doc | Net billed value in the document currency |
| billed_net_target | Net billed value converted at the rate in force on each billing date |
| billed_net_target_constant | The same value converted at the first month's rate |
| ordered_net_target | Net ordered value, grouped by order month, converted the same way |
| billed_quantity | Billed quantity, from FKIMG |
| billing_documents | Count of distinct billing documents |

The conversion happens at the item level, before the aggregation. Each invoice line is joined to silver_sap_fx_rate on the currency pair, the rate type and the condition that its billing date falls between valid_from and valid_to. The converted value is computed per row and then summed. Aggregating first and converting the monthly total at an average rate would be wrong, because a month with a rate change in the middle has two rates, and the total hides that.

The two target columns are the useful part. billed_net_target is what the group reports. billed_net_target_constant converts the same lines at the rate of the first month in the history, so the difference between the two is the effect of currency movement alone. Say euro revenue was flat in euros and the euro weakened. Then billed_net_target falls and billed_net_target_constant does not. A regional head can read the gap as the part of the change that was not selling.

ordered_net_target sits in the same table so that the order intake page can compare ordered and billed values by month without a join across tables.

### 6.2 The GL P&L view: gold_sap_gl_pnl

The original BW query answers: what is operating profit by company code and month, and what is it made of? The rebuilt table has this grain: one row per month, company code and account, with the account's place in the hierarchy carried as columns.

| Column | Meaning |
|--------|---------|
| month | Posting month |
| company_code | BUKRS |
| local_currency | WAERS from T001 |
| target_currency | The notebook parameter |
| level1_node, level1_text | The top node |
| level2_node, level2_text | The middle node |
| level3_node, level3_text | The node just above the account |
| gl_account | HKONT |
| amount_local | Signed amount in the company code's currency, with the reporting sign |
| amount_target | The same amount converted to the target currency |

The hierarchy has three levels in the profit and loss branch.

| Level 1 | Level 2 | Level 3 | Account |
|---------|---------|---------|---------|
| PL, Operating profit | GM, Gross margin | REV, product revenue | 0000800000 |
| | | REVS, service revenue | 0000810000 |
| | | COGS, cost of goods sold | 0000500000 |
| | OPEX, Operating expenses | PERS, personnel | 0000620000 |
| | | SELL, selling | 0000640000 |
| | | ADMIN, administration | 0000660000 |

The bronze hierarchy also has a balance sheet branch, BS. The gold notebook keeps only the profit and loss branch, because the demo's question is operating profit and a balance sheet needs different logic: balances at a point in time, not flows over a period.

Each ledger line is joined to its leaf and then flattened up the tree so that every row carries all three levels. A node total is then a plain group by on a level column. There is no recursive query at report time.

The reporting sign reverses the ledger's sign. In the ledger a revenue posting is a credit, so signed_amount_local is negative for revenue and positive for costs. A P&L is read the other way: revenue positive, costs negative, operating profit equal to the sum of everything. The gold notebook applies that flip once, when it builds amount_local, and operating profit is then simply sum(amount_local) for any slice.

amount_target converts amount_local with the same rate table as the revenue view, and for the same reason: the rate in force on the posting date, per row, before aggregation. The amount in local currency stays alongside it, so finance can reconcile to the ledger in the currency the ledger uses.

### 6.3 What gold promises

A gold table is a contract. These two make four promises, and each is tested.

1. Converting a billing line uses the rate in force on its billing date. A unit test checks this against values worked out by hand on a fixture that crosses a rate change, so a wrong join condition fails the test.
2. At every level of the hierarchy, the total equals the sum of the BSEG lines for the same company code and period, after the sign handling. If the roll-up drops a leaf or double counts one, the test fails.
3. The target currency and rate type are parameters, not constants buried in a query.
4. Re-running the notebook produces the same tables. The generator is seeded, and the notebooks overwrite their targets.

---

## 7. How each HANA construct maps

The most useful thing in a rebuild is a list of what each thing in the old view became. This table covers the constructs these two views use. The tutorial has the complete mapping across all the HANA object types.

| HANA construct | Where it lives in the rebuild | Same behaviour? |
|----------------|-------------------------------|-----------------|
| Input parameter (target currency, rate type) | Parameter cell of the gold notebook | Partly: set at run time, not at query time |
| Currency conversion node | silver_sap_fx_rate plus a date-range join | Yes for the result, no for the mechanism |
| Level hierarchy | level1 to level3 columns on gold_sap_gl_pnl | Yes, for a fixed depth |
| Debit and credit indicator logic | signed_amount_local in silver | Yes |
| Calculated column for reporting sign | amount_local in gold | Yes |
| Aggregation node | Group by in the gold notebook | Yes |
| Join node between document and master data | Joins in the silver notebook | Yes |
| Variable (interactive selection) | Report slicers | Partly |

### 7.1 Input parameters

A HANA input parameter asks the user for a value when the view is queried, and the view uses it in its calculations. The sales view takes a target currency that way, and a date for the exchange rate.

In the rebuild those become the two lines in the gold notebook's parameter cell. The difference is when the choice is made. HANA evaluated the parameter at query time, so two users could ask for two currencies in the same minute and each got an answer. A gold table is computed ahead of time for one value of each parameter, so a table built for USD answers in USD.

For most reporting this is the right trade. A group reports in one currency, and the dollar table is what almost everybody reads. If a second reporting currency is needed, the notebook runs again with a different value and the target_currency column tells the results apart, or a second table is written. The columns for that are already in both gold tables. A fully interactive currency choice at query time is possible in Fabric, but it is a different design: store the amounts in the local currency and convert in the semantic model with a measure over a rate table. That is more flexible and costs more at query time, and the demo does not use it.

### 7.2 The currency conversion node

In a calculation view, currency conversion is a setting on a measure. It names the source currency, the target currency, the rate type and the date. HANA reads TCURR and applies the rules from section 4. It is compact, and it hides everything.

The rebuild shows the work. silver_sap_fx_rate holds the rules once, resolved. The gold join uses the rate in force on the billing date. Anyone can query the rate table to see what rate a given invoice used, which was not possible when the logic lived inside the conversion node.

The cost of moving it out is that the rebuild has to get the rules right. TCURR has more cases than this demo generates: other rate types, triangulation through a third currency, rates with a time of day on some configurations. A migration that depends on those has to check them against the real table. The tutorial lists that check among its reconciliation steps.

### 7.3 The hierarchy

HANA supports level hierarchies and parent-child hierarchies as objects of a view. A level hierarchy has a fixed set of levels. A parent-child hierarchy has any depth, defined by a table of parents and children.

The demo's financial statement structure has three levels, so level columns suit it. Each row of gold_sap_gl_pnl carries the node and text of each level, and a Power BI matrix with the three level columns on the rows drills down from operating profit to gross margin and operating expenses and then to the node above the account. No recursion is needed.

A parent-child hierarchy of unknown depth would need another approach: flatten it to a maximum depth in a notebook, or use a path column and the DAX PATH functions in the semantic model. The tutorial discusses both. One limit matters for anyone planning to keep HANA as a live source: DirectQuery against a HANA parent-child hierarchy does not show the hierarchy in Power BI. That is one reason the rebuild is the primary pattern here.

### 7.4 Debit and credit

In a HANA view, the debit and credit logic usually shows up as a calculated column or a case expression on SHKZG. The rebuild moves it to the silver notebook, where it is applied once, to the line. From then on nothing downstream reads SHKZG, so no later notebook can get it wrong.

### 7.5 The reporting sign

A ledger holds revenue as credits. A P&L shows revenue as positive. If the first rule is applied and the second is forgotten, a report shows revenue as negative and costs as positive, and operating profit has the wrong sign. The reporting sign flip is in the gold notebook, in one line, with a comment. It sits apart from the debit and credit rule on purpose, because they answer different questions: one is about bookkeeping, the other about presentation. An accountant who asks why revenue is negative in silver and positive in gold has a clear answer.

### 7.6 Constructs the demo does not rebuild

The two views leave out several things a real migration meets: analytic privileges (row-level access in HANA), unit conversion nodes, SQL-script views, table functions, restricted columns and variables with default values. The tutorial has a row for each and says which ones map one to one. This page does not claim the demo covers them.

---

## 8. The report

The report sits on a Direct Lake semantic model over the two gold tables. It is planned as four pages. The page titles state a finding with a measured value, and those values are measured on the deployed data and recorded in the repository's report-titles evidence file. This page describes what each page shows and leaves the numbers to the report.

### 8.1 Revenue by sales organization and material group

The first page answers the question the old sales view existed to answer: what was billed, and where. It shows billed revenue in the target currency by sales organization and by material group, with slicers for month, company code and customer country. The numbers come from billed_net_target. A reader can see which region carries the most revenue, which product group leads, and whether the leader is clear or close.

This page is the nearest match to the old calculation view. A migration team would put the two side by side for the same month and the same currency and compare the totals. That comparison is the first reconciliation step in the tutorial.

### 8.2 Currency effect

The second page puts document-currency revenue and target-currency revenue on a timeline. A line for billed_net_target and a line for billed_net_target_constant, by month, shows the currency effect as the gap. A second view splits it by sales organization, so each region with a foreign currency shows its own gap, and the dollar region, whose gap is nil, shows what no currency effect looks like.

The old setup could not offer this page, and it follows directly from the extra column in the gold table. It also shows why the rates were worth resolving properly. If silver had misread the pound's indirect quotes, this page would show it at once.

### 8.3 Profit and loss by hierarchy

The third page is a matrix. Rows are the hierarchy: operating profit at the top, with gross margin and operating expenses under it, and the six level 3 nodes under those. Columns are months or company codes. Values are amount_target, with amount_local available for finance's reconciliation.

Drilling down from the top node reveals the lower levels, and each level's total is the sum of its children, because it is computed from the same rows. A card shows operating profit for the selected slice. Revenue is positive and costs are negative, so the top figure is the plain sum.

### 8.4 Order intake against billing

The fourth page compares ordered_net_target with billed_net_target by month. Because billing follows the order by up to thirty days, the two lines are close and offset in time: a month of heavy ordering is followed by a month of heavy billing. The page shows the gap and its direction, and it can be cut by sales organization and material group.

### 8.5 Layout notes

Each page keeps its slicers at a grid height of two rows, the height the repository's other reports use, because a taller slicer clips its list in the rendered report. Visuals that would show a placeholder when they find nothing are left out. The page titles are checked against the live data after deployment, and any title the live data does not support is changed.

---

## 9. What the demo does not show

Anyone planning a real migration should treat this list as the work that remains.

There is no SAP system. The demo has no ECC, no HANA database and no BW. Every table is generated. The names and the shapes follow SAP, but a generator cannot reproduce the surprises of a real system: custom Z fields, twenty years of configuration, documents posted in ways nobody remembers, clients with test data mixed in.

There is no live connector. No SAP Table, SAP HANA, SAP BW Open Hub or Datasphere connection runs anywhere in the demo. Which extraction path fits a given SAP system depends on its release and its licence, and on the network, and the tutorial has a table of the paths and what Microsoft's documentation says about each one's status.

There is no DirectQuery to HANA. The demo tenant has no HANA system, so the interim pattern, a Fabric semantic model that queries HANA directly, is described in the tutorial as a checklist and is not demonstrated. That pattern has limits, such as one view per report in multidimensional mode, and the tutorial states them.

S/4HANA changes the finance model. The demo uses the ECC pair BKPF and BSEG. In S/4HANA the universal journal ACDOCA carries those postings, and a rebuild reads one table where this demo reads two. The tutorial explains the difference. The gold logic carries over, and the silver notebook is the part that changes.

There is also no row-level security, no analytic privilege migration and no delta handling. Extraction schedules and change data capture from SAP are out of scope too.

For these, go to [Tutorial 58: SAP to Fabric](../tutorials/58-sap-to-fabric/README.md). For the general method behind a platform migration, see the [migration patterns](../best-practices/migration-patterns.md) page, which has an SAP section.

---

## 10. The Data Agent

The deployment publishes a Data Agent over the two gold tables. It answers questions in plain English, and it carries a set of worked example questions with the answers they should give, so it has seen the shape of a good one.

The questions it is built for are the ones the old views were asked every month.

- Which material group had the highest billed revenue in USD over the last 12 months, and what share of the total was it? (The Demo Hub card asks this one.)
- How much did exchange rates add to or take from billed revenue by sales org?
- What is the profit and loss by gross margin and operating expenses?
- Which company code has the best operating margin?
- How do orders compare with billing by month for the latest six months?

The agent can only be as good as the tables beneath it. It reads gold_sap_sales_revenue, gold_sap_gl_pnl and the small gold_sap_company lookup of company codes and nothing else, so a question about payment terms or credit limits has no answer, and the agent should say so. The deployment checks the agent by asking it a question through its endpoint and reading the answer in full, not by checking that the call succeeded.

One point is easy to miss: the agent inherits the signs. Because the gold P&L has revenue positive and costs negative, "total costs" is a negative number. The example questions show wording that gives a sensible answer, such as stating costs as an amount and noting the sign convention.

---

## 11. Deploying the demo

### 11.1 Locally

The local run needs no Fabric tenant. It generates the data, runs the pipeline's logic locally and checks the gold tables. It needs Docker.

```bash
export FABRIC_POC_HASH_SALT=local
python -m scripts.demo_deploy local-run sap-sales-finance-migration
```

The generator requires the salt for any column it hashes, and any local value works for a local run. In a real deployment it is a secret and stays in the environment, never in a file.

### 11.2 Into a tenant

```bash
python -m scripts.demo_deploy deploy sap-sales-finance-migration
python -m scripts.demo_deploy validate sap-sales-finance-migration
```

`deploy` creates the workspace and its lakehouses, then the notebooks and pipeline, then the model, report and Data Agent. It runs the pipeline and publishes. `validate` checks that the tables exist with the expected shape and that the semantic model answers its DAX smoke queries.

Run `deploy` with system Python and not through `uv run`, because the model step needs the SQL driver that the system Python has. The environment variables and the capacity requirement are in the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md).

A Fabric capacity bills while it runs. Pause it when the demo is over.

### 11.3 Where the pieces are

| Piece | Location |
|-------|----------|
| Manifest | `scripts/demo_deploy/usecases/sap-sales-finance-migration.yaml` |
| Generator | `data_generation/generators/sap/` |
| Notebooks | `notebooks/bronze/91_sap_erp_extract`, `notebooks/silver/91_sap_erp_conformed`, `notebooks/gold/91_sap_calc_views` |
| Unit tests | `validation/unit_tests/sap/` |
| Report title evidence | `validation/report_titles/sap-sales-finance-migration.md` |

---

## 12. Reading this as a migration plan

A migration team can use the demo as a template for the order of work.

1. Inventory the objects. List every calculation view and report, BW queries included, and note what each reads and who uses it. Many are unused, and a rebuild is a good point to drop them.
2. Pick two views that between them cover the constructs that matter: one with currency, one with a hierarchy. That is what this demo does.
3. Land the source tables in bronze unchanged. Name the SAP field next to every column you rename later.
4. Resolve the SAP storage rules in silver. They are the inverted dates, indirect quotes, factors, padded keys and the debit and credit indicator.
5. Build gold with the same grain as the old view and with parameters where the old view had input parameters.
6. Reconcile before anyone looks at a report. Totals by company code and period should match the SAP source in the local currency first and in the target currency second. The currency effect page is a good diagnostic: if it shows a gap where the dollar region should have none, something is wrong in the rates.
7. Run the old and new reports in parallel for a month end, and move users one report at a time.

The tutorial expands each step and adds the extraction and cutover detail.

---

## 13. Limits

The report values, the table sizes and the rates in this demo are generated. They look like a business, and they are not one. Any conclusion drawn from them, such as which material group leads or how large the currency effect is, is a conclusion about the generator. What carries over to a real project is the method: where the SAP storage rules bite, which logic belongs in which layer, what to test, and how to read the result.

Nothing here was checked against a real SAP system, and this page makes no claim to SAP expertise. The SAP details come from public documentation and from the way the generator is built. A team with an SAP landscape should treat them as questions for its SAP specialists.

---

## 14. Related reading

- [Tutorial 58: SAP to Fabric](../tutorials/58-sap-to-fabric/README.md), for extraction paths, the full HANA-object mapping, the DirectQuery pattern and cutover
- [Migration patterns](../best-practices/migration-patterns.md), for the general method
- [Retail demand forecasting](retail-demand-forecasting.md) and [manufacturing predictive maintenance](manufacturing-predictive-maintenance.md), two other deployable use cases built the same way
