# Report titles: Manufacturing Predictive Maintenance

Checked on 2026-12-16 against the deployed semantic model (`manufacturing-predictive-maintenance_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: CNC logs the most anomaly minutes; only CNC and press need monitoring

### Headline measures

```dax
EVALUATE ROW("Average OEE", [Average OEE], "Average Availability", [Average Availability], "Anomaly Minutes", [Anomaly Minutes], "Machines To Monitor", [Machines To Monitor])
```

```text
0.9341 | 0.9964 | 76 | 49
```

### Average OEE by shift date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_manufacturing_oee'[shift_date], "Average OEE", [Average OEE]) ORDER BY 'gold_manufacturing_oee'[shift_date]
```

```text
2026-11-01T00:00:00 | 0.9417
2026-11-02T00:00:00 | 0.9385
2026-11-03T00:00:00 | 0.9391
2026-11-04T00:00:00 | 0.9387
2026-11-05T00:00:00 | 0.9394
2026-11-06T00:00:00 | 0.9339
2026-11-07T00:00:00 | 0.9375
2026-11-08T00:00:00 | 0.9364
2026-11-09T00:00:00 | 0.9311
2026-11-10T00:00:00 | 0.9336
2026-11-11T00:00:00 | 0.9379
2026-11-12T00:00:00 | 0.9325
2026-11-13T00:00:00 | 0.9242
2026-11-14T00:00:00 | 0.9367
... 31 rows, last: 2026-12-01T00:00:00 | 0.9344
```

### Anomaly minutes by shift

```dax
EVALUATE SUMMARIZECOLUMNS('gold_manufacturing_oee'[shift], "Anomaly Minutes", [Anomaly Minutes]) ORDER BY [Anomaly Minutes] DESC
```

```text
Night | 30
Day | 27
Swing | 19
```

### Only CNC and press need monitoring

```dax
EVALUATE SUMMARIZECOLUMNS('gold_maintenance_predictions'[machine_type], "Machines To Monitor", [Machines To Monitor]) ORDER BY [Machines To Monitor] DESC
```

```text
CNC | 28
press | 21
```

### CNC logs the most anomaly minutes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_manufacturing_oee'[machine_type], "Anomaly Minutes", [Anomaly Minutes]) ORDER BY [Anomaly Minutes] DESC
```

```text
CNC | 48
robot | 14
press | 7
conveyor | 7
```

## Page: Anomalies concentrate in CNC machines, maintenance risk in presses

### Anomaly minutes by machine type and shift

```dax
EVALUATE SUMMARIZECOLUMNS('gold_manufacturing_oee'[machine_type], 'gold_manufacturing_oee'[shift], "Anomaly Minutes", [Anomaly Minutes])
```

```text
CNC | Day | 18
robot | Day | 4
press | Day | 2
conveyor | Day | 3
CNC | Swing | 13
robot | Swing | 4
press | Swing | 1
conveyor | Swing | 1
CNC | Night | 17
robot | Night | 6
press | Night | 4
conveyor | Night | 3
```

### Risk score against days since maintenance

```dax
EVALUATE SUMMARIZECOLUMNS('gold_maintenance_predictions'[machine_id], "x", [Avg Days Since Maintenance], "y", [Avg Risk Score]) ORDER BY [y] DESC
```

```text
PRE-0022 | 8 | 54.8
PRE-0095 | 13 | 54.33
PRE-0194 | 30 | 52.61
PRE-0165 | 2 | 52.51
PRE-0115 | 18 | 52.51
PRE-0183 | 2 | 48.14
PRE-0044 | 18 | 48.12
CNC-0055 | 11 | 46.93
PRE-0007 | 7 | 46.77
PRE-0112 | 16 | 46.19
CNC-0078 | 9 | 46.05
PRE-0176 | 0 | 45.79
PRE-0028 | 5 | 45.7
CNC-0098 | 22 | 45.57
... 200 rows, last: CON-0149 | 2 | 17.72
```

## Page: Presses have the highest maintenance risk score

### Most machines need standard upkeep

```dax
EVALUATE SUMMARIZECOLUMNS('gold_maintenance_predictions'[recommended_action], "Machines Scored", [Machines Scored]) ORDER BY [Machines Scored] DESC
```

```text
NORMAL - Continue standard schedule | 151
MONITOR - Increase inspection frequency | 49
```

### Presses have the top risk score

```dax
EVALUATE SUMMARIZECOLUMNS('gold_maintenance_predictions'[machine_type], "Avg Risk Score", [Avg Risk Score]) ORDER BY [Avg Risk Score] DESC
```

```text
press | 44.13
CNC | 36.17
robot | 26.55
conveyor | 20.72
```

### Risk score against OEE by machine

```dax
EVALUATE SUMMARIZECOLUMNS('gold_maintenance_predictions'[machine_id], "x", [Avg Risk Score], "y", [Average OEE]) ORDER BY [y] DESC
```

```text
ROB-0027 | 30.41 | 0.9439
PRE-0106 | 39.42 | 0.9434
ROB-0059 | 22.84 | 0.9433
CON-0051 | 21.26 | 0.943
ROB-0186 | 28.67 | 0.9429
CON-0181 | 22.78 | 0.9428
CON-0147 | 18.1 | 0.9428
ROB-0011 | 24.38 | 0.9427
CON-0174 | 26.39 | 0.9427
CON-0012 | 20.7 | 0.9426
ROB-0153 | 25.14 | 0.9425
ROB-0053 | 23.32 | 0.9425
ROB-0199 | 28.15 | 0.9424
ROB-0023 | 26.75 | 0.9423
... 200 rows, last: ROB-0164 | 29.64 | 0.9025
```

## Page: Machine maintenance worklist
