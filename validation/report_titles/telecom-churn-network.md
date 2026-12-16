# Report titles: Telecom Churn and Network

Checked on 2026-12-16 against the deployed semantic model (`telecom-churn-network_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Nearly all subscribers sit in the low churn risk tier

### Headline measures

```dax
EVALUATE ROW("Subscribers", [Subscribers], "Avg Churn Propensity", [Avg Churn Propensity], "High Risk Share", [High Risk Share], "Dropped Call Rate", [Dropped Call Rate])
```

```text
2000 | 0.05002 | 0.0095 | 0.04984
```

### Dropped call rate by hour of day

```dax
EVALUATE SUMMARIZECOLUMNS('gold_network_kpis'[event_hour], "Dropped Call Rate", [Dropped Call Rate]) ORDER BY 'gold_network_kpis'[event_hour]
```

```text
0 | 0.04819
1 | 0.06398
2 | 0.0493
3 | 0.03553
4 | 0.02532
5 | 0.04567
6 | 0.07335
7 | 0.05569
8 | 0.04011
9 | 0.04388
10 | 0.05469
11 | 0.02353
12 | 0.07075
13 | 0.07654
... 24 rows, last: 23 | 0.03571
```

### High-risk share by plan type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_telecom_churn'[plan_type], "High Risk Share", [High Risk Share]) ORDER BY [High Risk Share] DESC
```

```text
prepaid | 0.01012
postpaid | 0.009804
mvno | 0.007092
```

### Dropped call rate by technology

```dax
EVALUATE SUMMARIZECOLUMNS('gold_network_kpis'[technology], "Dropped Call Rate", [Dropped Call Rate]) ORDER BY [Dropped Call Rate] DESC
```

```text
LTE | 0.05133
NR | 0.04911
LTE-A | 0.04488
```

### Postpaid is the largest plan

```dax
EVALUATE SUMMARIZECOLUMNS('gold_telecom_churn'[plan_type], "Subscribers", [Subscribers]) ORDER BY [Subscribers] DESC
```

```text
postpaid | 1224
prepaid | 494
mvno | 282
```

## Page: What relates to subscriber churn risk

### Average churn propensity by plan type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_telecom_churn'[plan_type], "Avg Churn Propensity", [Avg Churn Propensity]) ORDER BY [Avg Churn Propensity] DESC
```

```text
postpaid | 0.05045
mvno | 0.05015
prepaid | 0.04891
```

### Subscribers by plan type and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_telecom_churn'[plan_type], 'gold_telecom_churn'[risk_tier], "Subscribers", [Subscribers])
```

```text
postpaid | low | 1205
prepaid | low | 489
mvno | low | 279
postpaid | medium | 7
mvno | medium | 1
postpaid | high | 12
prepaid | high | 5
mvno | high | 2
```

## Page: Data volume peaks in the evening hours

### Traffic vs dropped call rate by cell

```dax
EVALUATE SUMMARIZECOLUMNS('gold_network_kpis'[cell_id], "x", [Network Events], "y", [Dropped Call Rate]) ORDER BY [y] DESC
```

```text
CELL-00359 | 106 | 0.1818
CELL-00074 | 88 | 0.1739
CELL-00325 | 91 | 0.1739
CELL-00305 | 99 | 0.16
CELL-00397 | 96 | 0.1538
CELL-00320 | 88 | 0.1538
CELL-00346 | 93 | 0.15
CELL-00118 | 107 | 0.15
CELL-00217 | 85 | 0.1481
CELL-00066 | 101 | 0.1481
CELL-00374 | 100 | 0.1429
CELL-00223 | 96 | 0.1364
CELL-00030 | 94 | 0.1364
CELL-00134 | 87 | 0.1364
... 400 rows, last: CELL-00128 | 114 | 0
```

### Data volume peaks 18:00 to 23:00

```dax
EVALUATE SUMMARIZECOLUMNS('gold_network_kpis'[event_hour], "Data Volume GB", [Data Volume GB]) ORDER BY [Data Volume GB] DESC
```

```text
22 | 131.8
20 | 124.1
21 | 123.4
23 | 121.7
19 | 119.5
18 | 116.7
4 | 38.28
2 | 35.03
12 | 34.96
8 | 34.64
0 | 34
15 | 33.93
14 | 33.5
1 | 33.36
... 24 rows, last: 17 | 28.23
```

### Dropped call rate by technology and sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_network_kpis'[technology], 'gold_network_kpis'[sector], "Dropped Call Rate", [Dropped Call Rate])
```

```text
NR | C | 0.04424
NR | B | 0.04762
NR | A | 0.05507
LTE | C | 0.05547
LTE | B | 0.04797
LTE | A | 0.05048
LTE-A | C | 0.04296
LTE-A | B | 0.03678
LTE-A | A | 0.05529
```

### LTE-A has the highest throughput

```dax
EVALUATE SUMMARIZECOLUMNS('gold_network_kpis'[technology], "Avg Throughput Mbps", [Avg Throughput Mbps]) ORDER BY [Avg Throughput Mbps] DESC
```

```text
LTE-A | 5.378
LTE | 4.67
NR | 4.451
```

## Page: Subscriber retention worklist
