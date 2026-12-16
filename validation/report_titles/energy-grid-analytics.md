# Report titles: Energy Grid Analytics

Checked on 2026-12-15 against the deployed semantic model (`energy-grid-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: East delivers the most energy; South has the most outages

### Headline measures

```dax
EVALUATE ROW("Total kWh", [Total kWh], "Peak Demand MW", [Peak Demand MW], "District Outages", [District Outages], "Flagged Meter Days", [Flagged Meter Days])
```

```text
3.537e+04 | 0.48 | 125 | 14672
```

### Energy delivered by forecast date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_energy_forecasts'[forecast_date], "Total kWh", [Total kWh]) ORDER BY 'gold_energy_forecasts'[forecast_date]
```

```text
2026-11-01T00:00:00 | 462.9
2026-11-02T00:00:00 | 1042
2026-11-03T00:00:00 | 1437
2026-11-04T00:00:00 | 985
2026-11-05T00:00:00 | 1225
2026-11-06T00:00:00 | 1187
2026-11-07T00:00:00 | 1725
2026-11-08T00:00:00 | 1129
2026-11-09T00:00:00 | 921.6
2026-11-10T00:00:00 | 1126
2026-11-11T00:00:00 | 1156
2026-11-12T00:00:00 | 1164
2026-11-13T00:00:00 | 1075
2026-11-14T00:00:00 | 1120
... 31 rows, last: 2026-12-01T00:00:00 | 514
```

### East delivers the most energy

```dax
EVALUATE SUMMARIZECOLUMNS('gold_energy_forecasts'[district], "Total kWh", [Total kWh]) ORDER BY [Total kWh] DESC
```

```text
EAST | 9919
WEST | 7941
NORTH | 6571
SOUTH | 6439
CENTRAL | 4504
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
WEST | 3260
EAST | 3147
NORTH | 2927
SOUTH | 2744
CENTRAL | 2594
```

## Page: South leads SAIDI and customer minutes interrupted

### Average daily SAIDI by period start

```dax
EVALUATE SUMMARIZECOLUMNS('gold_grid_reliability'[period_start], "Avg Daily SAIDI", [Avg Daily SAIDI]) ORDER BY 'gold_grid_reliability'[period_start]
```

```text
2026-11-01T00:00:00 | 1.268
2026-11-02T00:00:00 | 1.802
2026-11-03T00:00:00 | 2.52
2026-11-04T00:00:00 | 2.424
2026-11-05T00:00:00 | 0.746
2026-11-06T00:00:00 | 0.2854
2026-11-07T00:00:00 | 1.219
2026-11-08T00:00:00 | 2.012
2026-11-09T00:00:00 | 2.051
2026-11-10T00:00:00 | 1.073
2026-11-11T00:00:00 | 1.437
2026-11-12T00:00:00 | 1.213
2026-11-13T00:00:00 | 0.6912
2026-11-14T00:00:00 | 3.022
... 31 rows, last: 2026-12-01T00:00:00 | 1.992
```

### South has the highest SAIDI

```dax
EVALUATE SUMMARIZECOLUMNS('gold_grid_reliability'[district], "Avg Daily SAIDI", [Avg Daily SAIDI]) ORDER BY [Avg Daily SAIDI] DESC
```

```text
SOUTH | 1.901
NORTH | 1.364
WEST | 1.233
EAST | 1.131
CENTRAL | 1.071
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
RESIDENTIAL | 10651
SMALL_COMMERCIAL | 2385
LARGE_COMMERCIAL | 1059
INDUSTRIAL | 577
```

### Flagged meter-days by district and rate class

```dax
EVALUATE SUMMARIZECOLUMNS('gold_revenue_protection'[district], 'gold_revenue_protection'[rate_class], "Flagged Meter Days", [Flagged Meter Days])
```

```text
SOUTH | INDUSTRIAL | 128
EAST | INDUSTRIAL | 172
CENTRAL | INDUSTRIAL | 54
NORTH | INDUSTRIAL | 96
WEST | INDUSTRIAL | 127
SOUTH | LARGE_COMMERCIAL | 204
EAST | LARGE_COMMERCIAL | 219
CENTRAL | LARGE_COMMERCIAL | 202
NORTH | LARGE_COMMERCIAL | 228
WEST | LARGE_COMMERCIAL | 206
SOUTH | SMALL_COMMERCIAL | 413
EAST | SMALL_COMMERCIAL | 495
CENTRAL | SMALL_COMMERCIAL | 464
NORTH | SMALL_COMMERCIAL | 484
... 20 rows, last: WEST | RESIDENTIAL | 2398
```

## Page: Revenue protection investigation worklist
