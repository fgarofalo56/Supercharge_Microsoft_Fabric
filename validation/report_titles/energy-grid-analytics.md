# Report titles: Energy Grid Analytics

Checked on 2026-12-17 against the deployed semantic model (`energy-grid-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: East delivers the most energy; South has the most outages

### Headline measures

```dax
EVALUATE ROW("Total kWh", [Total kWh], "Peak Demand MW", [Peak Demand MW], "Flagged Meter Days", [Flagged Meter Days], "Estimated Revenue Loss", [Estimated Revenue Loss])
```

```text
3.721e+04 | 0.52 | 594 | 1.981e+04
```

### Energy delivered by forecast date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_energy_forecasts'[forecast_date], "Total kWh", [Total kWh]) ORDER BY 'gold_energy_forecasts'[forecast_date]
```

```text
2026-11-17T00:00:00 | 174.3
2026-11-18T00:00:00 | 1032
2026-11-19T00:00:00 | 1226
2026-11-20T00:00:00 | 1547
2026-11-21T00:00:00 | 1014
2026-11-22T00:00:00 | 1086
2026-11-23T00:00:00 | 1079
2026-11-24T00:00:00 | 1245
2026-11-25T00:00:00 | 1469
2026-11-26T00:00:00 | 936.1
2026-11-27T00:00:00 | 1206
2026-11-28T00:00:00 | 1117
2026-11-29T00:00:00 | 984.9
2026-11-30T00:00:00 | 1148
... 31 rows, last: 2026-12-17T00:00:00 | 756.1
```

### East delivers the most energy

```dax
EVALUATE SUMMARIZECOLUMNS('gold_energy_forecasts'[district], "Total kWh", [Total kWh]) ORDER BY [Total kWh] DESC
```

```text
EAST | 1.081e+04
WEST | 7422
SOUTH | 7030
NORTH | 6784
CENTRAL | 5166
```

### South has the most outages

```dax
EVALUATE SUMMARIZECOLUMNS('gold_grid_reliability'[district], "District Outages", [District Outages]) ORDER BY [District Outages] DESC
```

```text
SOUTH | 32
EAST | 28
NORTH | 28
CENTRAL | 19
WEST | 18
```

### Flagged meter-days by district

```dax
EVALUATE SUMMARIZECOLUMNS('gold_revenue_protection'[district], "Flagged Meter Days", [Flagged Meter Days]) ORDER BY [Flagged Meter Days] DESC
```

```text
EAST | 141
SOUTH | 122
NORTH | 116
CENTRAL | 108
WEST | 107
```

## Page: South leads SAIDI and customer minutes interrupted

### Average daily SAIDI by period start

```dax
EVALUATE SUMMARIZECOLUMNS('gold_grid_reliability'[period_start], "Avg Daily SAIDI", [Avg Daily SAIDI]) ORDER BY 'gold_grid_reliability'[period_start]
```

```text
2026-11-18T00:00:00 | 2.143
2026-11-19T00:00:00 | 2.785
2026-11-20T00:00:00 | 1.447
2026-11-21T00:00:00 | 1.382
2026-11-22T00:00:00 | 0.2854
2026-11-23T00:00:00 | 1.215
2026-11-24T00:00:00 | 0.0511
2026-11-25T00:00:00 | 3.264
2026-11-26T00:00:00 | 1.172
2026-11-27T00:00:00 | 0.6727
2026-11-28T00:00:00 | 1.988
2026-11-29T00:00:00 | 0.7904
2026-11-30T00:00:00 | 2.793
2026-12-01T00:00:00 | 0.5404
... 30 rows, last: 2026-12-17T00:00:00 | 3.184
```

### South has the highest SAIDI

```dax
EVALUATE SUMMARIZECOLUMNS('gold_grid_reliability'[district], "Avg Daily SAIDI", [Avg Daily SAIDI]) ORDER BY [Avg Daily SAIDI] DESC
```

```text
SOUTH | 2.101
NORTH | 1.288
EAST | 1.265
WEST | 1.233
CENTRAL | 1.142
```

### South leads minutes interrupted

```dax
EVALUATE SUMMARIZECOLUMNS('gold_grid_reliability'[district], "Customer Minutes Interrupted", [Customer Minutes Interrupted]) ORDER BY [Customer Minutes Interrupted] DESC
```

```text
SOUTH | 9.582e+06
NORTH | 5.566e+06
EAST | 5.159e+06
WEST | 4.142e+06
CENTRAL | 4.111e+06
```

## Page: Most flagged meter-days are residential

### Residential meters are flagged most often

```dax
EVALUATE SUMMARIZECOLUMNS('gold_revenue_protection'[rate_class], "Flagged Meter Days", [Flagged Meter Days]) ORDER BY [Flagged Meter Days] DESC
```

```text
RESIDENTIAL | 544
SMALL_COMMERCIAL | 37
LARGE_COMMERCIAL | 8
INDUSTRIAL | 5
```

### Flagged meter-days by district and rate class

```dax
EVALUATE SUMMARIZECOLUMNS('gold_revenue_protection'[district], 'gold_revenue_protection'[rate_class], "Flagged Meter Days", [Flagged Meter Days])
```

```text
SOUTH | INDUSTRIAL | 1
EAST | INDUSTRIAL | 2
NORTH | INDUSTRIAL | 1
WEST | INDUSTRIAL | 1
SOUTH | LARGE_COMMERCIAL | 1
EAST | LARGE_COMMERCIAL | 3
CENTRAL | LARGE_COMMERCIAL | 2
NORTH | LARGE_COMMERCIAL | 2
SOUTH | SMALL_COMMERCIAL | 3
EAST | SMALL_COMMERCIAL | 11
CENTRAL | SMALL_COMMERCIAL | 11
NORTH | SMALL_COMMERCIAL | 6
WEST | SMALL_COMMERCIAL | 6
SOUTH | RESIDENTIAL | 117
... 18 rows, last: WEST | RESIDENTIAL | 100
```

## Page: Revenue protection investigation worklist
