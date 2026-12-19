# Report titles: SAP Sales and Finance Migration

Measured on 2026-12-18 from a local run (`python -m scripts.demo_deploy local-run sap-sales-finance-migration --count 40000 --keep`, synthetic data, 25 months from 2024-12 to 2026-12, target currency USD). The values below were computed over the local `lh_gold` Delta tables. The DAX is what the visual plots on the deployed semantic model.

Re-measured live on 2026-12-18 (deploy at about 21:05 EST on an F8 capacity): every DAX query below was run through `executeQueries` on the deployed model, and the SQL through the gold SQL endpoint. Every live value equals the local value at the precision shown, so every page title holds. The live check is under "Live check" at the end. Regenerating the data can change these values, so recheck the titles after a full deploy.

The first month (2024-12) and the last (2026-12) are partial: the generator starts on the run date minus 730 days and ends on the run date, and billing follows an order by 0 to 30 days.

## Page: Pumps bill the most, 27% of $405M; North America is the largest sales org at 40%

### Headline measures

```dax
EVALUATE ROW("Billed Net Target", [Billed Net Target], "Ordered Net Target", [Ordered Net Target], "Currency Effect", [Currency Effect], "Billed Quantity", [Billed Quantity])
```

```text
4.048e+08 | 4.136e+08 | -4.447e+06 | 1636442
```

### Billed revenue by material group (27% claim)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[material_group], "Billed Net Target", [Billed Net Target], "Billed Share", [Billed Share]) ORDER BY [Billed Net Target] DESC
```

```text
ZPUMPS | 1.092e+08 | 0.2697
ZVALVES | 7.066e+07 | 0.1745
ZDRIVES | 6.739e+07 | 0.1665
ZSENSORS | 5.737e+07 | 0.1417
ZSEALS | 4.19e+07 | 0.1035
ZSPARES | 3.891e+07 | 0.0961
ZSERVICE | 1.943e+07 | 0.0480
```

ZPUMPS is 55% above the runner-up (ZVALVES), so the title names the leader.

### Billed revenue by sales org (40% claim)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[sales_org], "Billed Net Target", [Billed Net Target]) ORDER BY [Billed Net Target] DESC
```

```text
1010 | 1.621e+08   (share 0.4005)
2010 | 1.223e+08   (share 0.3021)
3010 | 5.985e+07   (share 0.1478)
4010 | 6.054e+07   (share 0.1495)
```

### Billed revenue by month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[month], "Billed Net Target", [Billed Net Target]) ORDER BY 'gold_sap_sales_revenue'[month]
```

```text
2024-12-01 | 1.909e+06   (partial month)
2025-01-01 | 1.579e+07
2025-02-01 | 1.607e+07
2025-03-01 | 1.716e+07
... 25 rows, last: 2026-12-01 | 9.021e+06   (partial month)
```

## Page: A weaker yen cost $4.4M of billed revenue; euro and pound moved by under $0.2M

### Currency effect by document currency

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[document_currency], "Currency Effect", [Currency Effect]) ORDER BY [Currency Effect]
```

```text
JPY | -4.4215e+06
EUR | -1.987e+05
USD | 0
GBP | 1.7295e+05
```

The currency effect is billed revenue at the rate in force on the billing date minus the same items at the first-month rate. The total is -4.447e+06, of which JPY is 99%.

### Currency effect by month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[month], "Currency Effect", [Currency Effect]) ORDER BY 'gold_sap_sales_revenue'[month]
```

```text
2024-12-01 | 0
2025-01-01 | -2.094e+04
2025-02-01 | 3.964e+04
... 25 rows, lowest: 2026-09-01 | -7.175e+05
```

## Page: Gross margin is 39% in every company code; operating margin is 17% overall

### Headline measures

```dax
EVALUATE ROW("Revenue PnL", [Revenue PnL], "Gross Margin", [Gross Margin], "PnL Amount", [PnL Amount], "Operating Margin Pct", [Operating Margin Pct])
```

```text
4.048e+08 | 1.576e+08 | 6.923e+07 | 0.1710
```

The P&L revenue equals the billed revenue to the cent in the target currency, which is the reconciliation between the GL and the billing documents. Operating expenses are 21.8% of revenue.

### Gross margin by company code (39% claim)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_gl_pnl'[company_code], "Gross Margin Pct", [Gross Margin Pct], "Operating Margin Pct", [Operating Margin Pct]) ORDER BY 'gold_sap_gl_pnl'[company_code]
```

```text
1000 | 0.3890 | 0.1722
2000 | 0.3892 | 0.1683
3000 | 0.3896 | 0.1756
4000 | 0.3897 | 0.1688
```

### Operating profit by company code

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_gl_pnl'[company_code], "PnL Amount", [PnL Amount]) ORDER BY [PnL Amount] DESC
```

```text
1000 | 2.793e+07
2000 | 2.058e+07
3000 | 1.051e+07
4000 | 1.022e+07
```

### Profit and loss by hierarchy level

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_gl_pnl'[level2_text], 'gold_sap_gl_pnl'[level3_text], "PnL Amount", [PnL Amount])
```

```text
Gross margin | Revenue | 3.854e+08
Gross margin | Service revenue | 1.943e+07
Gross margin | Cost of sales | -2.473e+08
Operating expenses | Personnel | -4.418e+07
Operating expenses | General and administration | -2.651e+07
Operating expenses | Selling and distribution | -1.767e+07
```

## Page: Orders ran 2% ahead of billing, mostly in the first and last months

### Order intake and billing by month (2% claim)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[month], "Ordered Net Target", [Ordered Net Target], "Billed Net Target", [Billed Net Target]) ORDER BY 'gold_sap_sales_revenue'[month]
```

```text
2024-12-01 | 8.483e+06 | 1.909e+06
2025-01-01 | 1.743e+07 | 1.579e+07
2025-02-01 | 1.608e+07 | 1.607e+07
... 25 rows, last: 2026-12-01 | 1.003e+07 | 9.021e+06
```

Over the whole history orders are 4.136e+08 and billing is 4.048e+08, a gap of 8.72e+06 (2.15% of billing). The first and last months hold 7.58e+06 of it (87%), because billing lags an order by up to 30 days. The 23 months between hold 1.14e+06.

### Order intake and billing by sales org

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sap_sales_revenue'[sales_org], "Ordered Net Target", [Ordered Net Target], "Billed Net Target", [Billed Net Target]) ORDER BY 'gold_sap_sales_revenue'[sales_org]
```

```text
1010 | 1.651e+08 | 1.621e+08
2010 | 1.254e+08 | 1.223e+08
3010 | 6.081e+07 | 5.985e+07
4010 | 6.217e+07 | 6.054e+07
```

## Hub question

"Which material group had the highest billed revenue in USD over the last 12 months, and what share of the total was it?"

```sql
WITH last12 AS (SELECT material_group, SUM(billed_net_target) AS billed_usd FROM gold_sap_sales_revenue WHERE month > DATEADD(month, -12, (SELECT MAX(month) FROM gold_sap_sales_revenue)) GROUP BY material_group)
SELECT TOP 1 material_group, billed_usd, billed_usd / (SELECT SUM(billed_usd) FROM last12) AS share_of_total FROM last12 ORDER BY billed_usd DESC
```

```text
ZPUMPS | 5.415e+07 | 0.2707
```

Runner-up ZVALVES is 3.482e+07 (17.4%). Whole-history share is 26.97%, so both windows say about 27%.

## Reconciliation (local run, notebook output)

- P&L at every hierarchy level equals the sign-flipped sum of the BSEG P&L lines per company code (maximum difference 0.00 at levels 1, 2 and 3).
- Every accounting document balances to zero (0 unbalanced of 125,034 lines), and every GL line has a hierarchy leaf.
- Billed revenue in document currency equals the silver billing total. Top material group share of billed revenue is 26.97% (limit 40%).
- Currency effect on billed revenue, target minus constant currency: -4,447,279.19 USD.

Slicers, tables and matrices carry no finding, so they have no query here.

## Live check (2026-12-18)

Deployed with `python -m scripts.demo_deploy deploy sap-sales-finance-migration` and checked with `validate`: pipeline Completed, 1,304 gold rows, model refresh Completed, DAX smoke 1 row, report and Data Agent present.

- Headline measures: billed 404,843,172.99, ordered 413,563,225.21, currency effect -4,447,279.19, quantity 1,636,442. ZPUMPS is 26.97% of billed revenue and sales org 1010 is 40.05%.
- Currency effect: JPY -4,421,509.57, EUR -198,724.40, GBP +172,954.78, USD 0. The lowest month is 2026-09 at -717,474.85.
- P&L: revenue 404,843,172.88, gross margin 157,588,554.30, operating profit 69,230,849.13, operating margin 17.10%. Gross margin by company code is 38.90%, 38.92%, 38.96% and 38.97%.
- Orders against billing: the gap is 8,720,052.22 (2.15% of billing), and the first and last months hold 7,580,791.63 of it (87%).
- Hub question on live gold: ZPUMPS 54,147,208.98, a 27.07% share of the last 12 months; runner-up ZVALVES 17.41%.
- AC6 spread on live gold: 4 company codes, 4 sales orgs, 4 document currencies, 25 months (2024-12 to 2026-12), 7 material groups, top material group 26.97%.
- AC7 on live tables: `gold_sap_gl_pnl` was compared with the sign-flipped `bronze_sap_bseg` lines (joined to `bronze_sap_bkpf` for the posting month and to `silver_sap_gl_hierarchy` for the levels) per company code and month. Level 1: 100 cells, level 2: 200, level 3: 600; no unmatched cell, and the largest difference is about 1e-8 (float rounding). The per-company totals in local currency match to the cent.

The Data Agent was asked three questions through its MCP endpoint, and every figure matches the queries above. Hub question: ZPUMPS, $54.15M of $199.99M, 27.07%. Currency effect by sales org: 1010 $0, 2010 -$198.7K, 3010 +$173.0K, 4010 -$4.42M. Best operating margin: company code 3000 at 17.56%, ahead of 1000 at 17.22%.

Report review (`report_export --apply`, four pages): no empty visual, no clipped slicer, and every title is true. The P&L matrix first opened collapsed to a single "Operating profit" row, with company columns running past the visual's edge. Its rows now start at level 2 with no columns (the company slicer filters it), so it opens on Gross margin 157,588,554, Operating expenses -88,357,705 and Total 69,230,849, and expands to level 3 and GL accounts. The report was redeployed with `--report-only` and the page re-exported.
