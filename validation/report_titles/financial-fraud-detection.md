# Report titles: Financial Fraud Detection

Checked on 2026-12-17 against the deployed semantic model (`financial-fraud-detection_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Card-not-present transactions have the highest average fraud score

### Headline measures

```dax
EVALUATE ROW("Transactions Scored", [Transactions Scored], "Total Volume", [Total Volume], "Confirmed Fraud Loss", [Confirmed Fraud Loss], "AML Alerts", [AML Alerts])
```

```text
20000 | 4.003e+07 | 5.703e+04 | 523
```

### Daily confirmed fraud loss

```dax
EVALUATE SUMMARIZECOLUMNS('gold_daily_fraud_summary'[txn_date], "Confirmed Fraud Loss", [Confirmed Fraud Loss]) ORDER BY 'gold_daily_fraud_summary'[txn_date]
```

```text
2026-11-17T00:00:00 | 0
2026-11-18T00:00:00 | 285.6
2026-11-19T00:00:00 | 0
2026-11-20T00:00:00 | 405
2026-11-21T00:00:00 | 16.1
2026-11-22T00:00:00 | 3088
2026-11-23T00:00:00 | 0
2026-11-24T00:00:00 | 17.74
2026-11-25T00:00:00 | 9516
2026-11-26T00:00:00 | 9823
2026-11-27T00:00:00 | 32.95
2026-11-28T00:00:00 | 0
2026-11-29T00:00:00 | 0
2026-11-30T00:00:00 | 0
... 31 rows, last: 2026-12-17T00:00:00 | 9215
```

### Transactions by channel

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[channel], "Transactions Scored", [Transactions Scored]) ORDER BY [Transactions Scored] DESC
```

```text
card_not_present | 9653
card_present | 6310
ach | 3200
wire | 837
```

### Card-not-present scores highest

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[channel], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
card_not_present | 0.2459
wire | 0.09934
ach | 0.06333
card_present | 0.0487
```

### Fraud score by merchant category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[merchant_mcc], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
5960 | 0.3997
5933 | 0.3943
7273 | 0.3921
7995 | 0.3825
6011 | 0.3581
6010 | 0.3523
6051 | 0.3446
6012 | 0.2058
4722 | 0.1861
3001 | 0.1843
4511 | 0.1793
7011 | 0.179
7012 | 0.1773
3000 | 0.1744
... 49 rows, last: 8042 | 0.07129
```

## Page: Card-not-present and wire carry the highest fraud scores

### Fraud score by channel and currency

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[channel], 'gold_fraud_scores'[currency], "Avg Fraud Score", [Avg Fraud Score])
```

```text
ach | CAD | 0.05992
card_present | CAD | 0.04829
wire | CAD | 0.09535
card_not_present | CAD | 0.1485
ach | EUR | 0.06173
card_present | EUR | 0.0448
wire | EUR | 0.1008
card_not_present | EUR | 0.153
ach | GBP | 0.06188
card_present | GBP | 0.05093
wire | GBP | 0.09706
card_not_present | GBP | 0.1496
ach | USD | 0.06509
card_present | USD | 0.04928
... 16 rows, last: card_not_present | USD | 0.2783
```

### Daily fraud rate

```dax
EVALUATE SUMMARIZECOLUMNS('gold_daily_fraud_summary'[txn_date], "Fraud Rate", [Fraud Rate]) ORDER BY 'gold_daily_fraud_summary'[txn_date]
```

```text
2026-11-17T00:00:00 | 0
2026-11-18T00:00:00 | 0.002878
2026-11-19T00:00:00 | 0
2026-11-20T00:00:00 | 0.001495
2026-11-21T00:00:00 | 0.001499
2026-11-22T00:00:00 | 0.00316
2026-11-23T00:00:00 | 0
2026-11-24T00:00:00 | 0.001412
2026-11-25T00:00:00 | 0.001515
2026-11-26T00:00:00 | 0.001359
2026-11-27T00:00:00 | 0.00311
2026-11-28T00:00:00 | 0
2026-11-29T00:00:00 | 0
2026-11-30T00:00:00 | 0
... 31 rows, last: 2026-12-17T00:00:00 | 0.005254
```

## Page: Wire transfers carry most currency transaction reports

### Alerts by channel

```dax
EVALUATE SUMMARIZECOLUMNS('gold_aml_alerts'[channel], "AML Alerts", [AML Alerts]) ORDER BY [AML Alerts] DESC
```

```text
wire | 484
ach | 39
```

### Alerts by currency

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[currency], "AML Alerts", [AML Alerts]) ORDER BY [AML Alerts] DESC
```

```text
USD | 293
CAD | 82
EUR | 76
GBP | 72
```

### Alerts by merchant category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[merchant_mcc], "AML Alerts", [AML Alerts]) ORDER BY [AML Alerts] DESC
```

```text
5462 | 27
5541 | 25
5422 | 23
5814 | 21
5542 | 20
5813 | 20
5812 | 19
5411 | 19
5651 | 18
5699 | 17
4814 | 16
5451 | 16
5399 | 15
5441 | 15
... 49 rows, last: 7995 | 1
```

## Page: Transaction review worklist
