# Report titles: Retail Demand Forecasting

Checked on 2026-12-15 against the deployed semantic model (`retail-demand-forecasting_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Electronics leads retail revenue; big-box stores sell the most units

### Headline measures

```dax
EVALUATE ROW("Total Revenue", [Total Revenue], "Units Sold", [Units Sold], "Avg Selling Price", [Avg Selling Price], "Avg Discount", [Avg Discount])
```

```text
5.551e+06 | 49548 | 112 | 0.05979
```

### Daily revenue

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_demand'[txn_date], "Total Revenue", [Total Revenue]) ORDER BY 'gold_retail_demand'[txn_date]
```

```text
2026-11-01T00:00:00 | 1.11e+05
2026-11-02T00:00:00 | 2.15e+05
2026-11-03T00:00:00 | 1.994e+05
2026-11-04T00:00:00 | 1.85e+05
2026-11-05T00:00:00 | 1.618e+05
2026-11-06T00:00:00 | 1.79e+05
2026-11-07T00:00:00 | 2.375e+05
2026-11-08T00:00:00 | 1.661e+05
2026-11-09T00:00:00 | 1.37e+05
2026-11-10T00:00:00 | 1.386e+05
2026-11-11T00:00:00 | 1.541e+05
2026-11-12T00:00:00 | 1.265e+05
2026-11-13T00:00:00 | 1.185e+05
2026-11-14T00:00:00 | 1.356e+05
... 31 rows, last: 2026-12-01T00:00:00 | 1.41e+05
```

### Electronics earns most

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_demand'[category], "Total Revenue", [Total Revenue]) ORDER BY [Total Revenue] DESC
```

```text
Electronics | 3.094e+06
Home & Garden | 1.043e+06
Apparel | 6.377e+05
Toys & Sports | 3.335e+05
Grocery | 2.243e+05
Health & Beauty | 2.18e+05
```

### Northeast leads revenue

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_demand'[region], "Total Revenue", [Total Revenue]) ORDER BY [Total Revenue] DESC
```

```text
Northeast | 1.088e+06
Southeast | 9.699e+05
Midwest | 8.824e+05
Pacific | 8.816e+05
Southwest | 8.778e+05
West | 8.512e+05
```

### Big-box sells the most units

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_demand'[store_format], "Units Sold", [Units Sold]) ORDER BY [Units Sold] DESC
```

```text
big-box | 23800
express | 19528
online | 6220
```

## Page: Electronics leads revenue in every store format; Computing leads subcategories

### Computing leads subcategory revenue

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_demand'[subcategory], "Total Revenue", [Total Revenue]) ORDER BY [Total Revenue] DESC
```

```text
Computing | 8.663e+05
Audio | 6.868e+05
Accessories | 6.625e+05
Phones | 5.714e+05
Gaming | 4.473e+05
Outdoor | 2.428e+05
Kitchen | 2.401e+05
Furniture | 2.016e+05
Decor | 1.956e+05
Bath | 1.625e+05
Men | 1.417e+05
Footwear | 1.23e+05
Women | 1.181e+05
Kids | 1.15e+05
... 28 rows, last: Dairy | 3.391e+04
```

### Electronics leads in every store format

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_demand'[category], 'gold_retail_demand'[store_format], "Total Revenue", [Total Revenue])
```

```text
Toys & Sports | express | 1.386e+05
Grocery | express | 8.82e+04
Home & Garden | express | 4.04e+05
Electronics | express | 1.228e+06
Apparel | express | 2.547e+05
Health & Beauty | express | 8.825e+04
Toys & Sports | big-box | 1.517e+05
Grocery | big-box | 1.086e+05
Home & Garden | big-box | 5.125e+05
Electronics | big-box | 1.484e+06
Apparel | big-box | 2.958e+05
Health & Beauty | big-box | 1.015e+05
Toys & Sports | online | 4.31e+04
Grocery | online | 2.754e+04
... 18 rows, last: Health & Beauty | online | 2.821e+04
```

## Page: Champions have the highest average 12-month value

### What influences the value tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_retail_customer_360'[clv_tier]), "n", CALCULATE(COUNTROWS('gold_retail_customer_360'))) ORDER BY [n] DESC
```

```text
Platinum | 3029
Gold | 476
Silver | 241
Bronze | 156
```

### Champions lead average value

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_customer_360'[rfm_segment], "Avg 12M CLV", [Avg 12M CLV]) ORDER BY [Avg 12M CLV] DESC
```

```text
Champions | 3.844e+04
At Risk | 3.041e+04
New Customers | 2.652e+04
Hibernating | 2.002e+04
Loyal | 1.945e+04
Potential Loyalists | 1.616e+04
```

### Customers by RFM segment and value tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_retail_customer_360'[rfm_segment], 'gold_retail_customer_360'[clv_tier], "Customers", [Customers])
```

```text
Loyal | Silver | 32
Hibernating | Silver | 123
New Customers | Silver | 41
Potential Loyalists | Silver | 41
At Risk | Silver | 4
Loyal | Platinum | 966
Hibernating | Platinum | 608
New Customers | Platinum | 148
Champions | Platinum | 633
Potential Loyalists | Platinum | 187
At Risk | Platinum | 487
Loyal | Gold | 170
Hibernating | Gold | 164
New Customers | Gold | 39
... 20 rows, last: Potential Loyalists | Bronze | 9
```

## Page: Customer outreach worklist
