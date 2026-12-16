# Report titles: Financial Fraud Detection

Checked on 2026-12-16 against the deployed semantic model (`financial-fraud-detection_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Card-not-present transactions have the highest average fraud score

### Headline measures

```dax
EVALUATE ROW("Transactions Scored", [Transactions Scored], "Total Volume", [Total Volume], "Confirmed Fraud Loss", [Confirmed Fraud Loss], "AML Alerts", [AML Alerts])
```

```text
20000 | 4.962e+07 | 7.372e+04 | 605
```

### Daily confirmed fraud loss

```dax
EVALUATE SUMMARIZECOLUMNS('gold_daily_fraud_summary'[txn_date], "Confirmed Fraud Loss", [Confirmed Fraud Loss]) ORDER BY 'gold_daily_fraud_summary'[txn_date]
```

```text
2026-11-01T00:00:00 | 2880
2026-11-02T00:00:00 | 1.265e+04
2026-11-03T00:00:00 | 0
2026-11-04T00:00:00 | 537
2026-11-05T00:00:00 | 9.09
2026-11-06T00:00:00 | 28.84
2026-11-07T00:00:00 | 0
2026-11-08T00:00:00 | 17.74
2026-11-09T00:00:00 | 1.695e+04
2026-11-10T00:00:00 | 7.33
2026-11-11T00:00:00 | 262.6
2026-11-12T00:00:00 | 1710
2026-11-13T00:00:00 | 9630
2026-11-14T00:00:00 | 0
... 31 rows, last: 2026-12-01T00:00:00 | 220.1
```

### Transactions by channel

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[channel], "Transactions Scored", [Transactions Scored]) ORDER BY [Transactions Scored] DESC
```

```text
card_present | 7942
card_not_present | 7064
ach | 4014
wire | 980
```

### Card-not-present scores highest

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[channel], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
card_not_present | 0.1482
wire | 0.1008
ach | 0.05881
card_present | 0.04893
```

### Fraud score by merchant category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[merchant_mcc], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
7995 | 0.2318
6011 | 0.2311
7273 | 0.2292
6010 | 0.2286
6051 | 0.2261
5933 | 0.2258
5960 | 0.2245
5968 | 0.08637
5422 | 0.08524
7832 | 0.08516
4722 | 0.08309
5311 | 0.0825
7011 | 0.08191
5541 | 0.0819
... 49 rows, last: 4511 | 0.06973
```

## Page: Card-not-present and wire carry the highest fraud scores

### Fraud score by channel and currency

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[channel], 'gold_fraud_scores'[currency], "Avg Fraud Score", [Avg Fraud Score])
```

```text
ach | CAD | 0.05795
card_present | CAD | 0.04835
wire | CAD | 0.09934
card_not_present | CAD | 0.1494
ach | EUR | 0.05907
card_present | EUR | 0.04945
wire | EUR | 0.111
card_not_present | EUR | 0.1481
ach | GBP | 0.05861
card_present | GBP | 0.05084
wire | GBP | 0.09623
card_not_present | GBP | 0.147
ach | USD | 0.059
card_present | USD | 0.04849
... 16 rows, last: card_not_present | USD | 0.1481
```

### Daily fraud rate

```dax
EVALUATE SUMMARIZECOLUMNS('gold_daily_fraud_summary'[txn_date], "Fraud Rate", [Fraud Rate]) ORDER BY 'gold_daily_fraud_summary'[txn_date]
```

```text
2026-11-01T00:00:00 | 0.005435
2026-11-02T00:00:00 | 0.004458
2026-11-03T00:00:00 | 0
2026-11-04T00:00:00 | 0.004464
2026-11-05T00:00:00 | 0.001495
2026-11-06T00:00:00 | 0.001477
2026-11-07T00:00:00 | 0
2026-11-08T00:00:00 | 0.001484
2026-11-09T00:00:00 | 0.004367
2026-11-10T00:00:00 | 0.001531
2026-11-11T00:00:00 | 0.002797
2026-11-12T00:00:00 | 0.001462
2026-11-13T00:00:00 | 0.00303
2026-11-14T00:00:00 | 0
... 31 rows, last: 2026-12-01T00:00:00 | 0.009836
```

## Page: Wire transfers carry most currency transaction reports

### Alerts by channel

```dax
EVALUATE SUMMARIZECOLUMNS('gold_aml_alerts'[channel], "AML Alerts", [AML Alerts]) ORDER BY [AML Alerts] DESC
```

```text
wire | 566
ach | 39
```

### Alerts by currency

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[currency], "AML Alerts", [AML Alerts]) ORDER BY [AML Alerts] DESC
```

```text
USD | 337
CAD | 94
EUR | 89
GBP | 85
```

### Alerts by merchant category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_fraud_scores'[merchant_mcc], "AML Alerts", [AML Alerts]) ORDER BY [AML Alerts] DESC
```

```text
5813 | 32
5541 | 29
5814 | 26
5462 | 26
5812 | 26
5542 | 25
5399 | 24
5411 | 22
5968 | 21
5966 | 20
5651 | 20
5422 | 20
5699 | 18
5451 | 17
... 49 rows, last: 5933 | 3
```

## Page: Transaction review worklist
