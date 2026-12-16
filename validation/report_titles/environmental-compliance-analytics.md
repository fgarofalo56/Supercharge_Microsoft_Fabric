# Report titles: Environmental Compliance Analytics

Checked on 2026-12-15 against the deployed semantic model (`environmental-compliance-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Air quality, toxic releases and water violations overview

### Headline measures

```dax
EVALUATE ROW("Avg Daily AQI", [Avg Daily AQI], "AQI Exceedance Days", [AQI Exceedance Days], "Total Toxic Releases Lbs", [Total Toxic Releases Lbs], "Water Violations", [Water Violations])
```

```text
59.69 | 1505 | 1.249e+07 | 465
```

### Average daily AQI by date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_air_quality_index'[date], "Avg Daily AQI", [Avg Daily AQI]) ORDER BY 'gold_epa_air_quality_index'[date]
```

```text
2026-11-01T00:00:00 | 57.06
2026-11-02T00:00:00 | 62.89
2026-11-03T00:00:00 | 63.14
2026-11-04T00:00:00 | 60.74
2026-11-05T00:00:00 | 58.39
2026-11-06T00:00:00 | 61.88
2026-11-07T00:00:00 | 58.89
2026-11-08T00:00:00 | 62.61
2026-11-09T00:00:00 | 57.33
2026-11-10T00:00:00 | 59.31
2026-11-11T00:00:00 | 59.56
2026-11-12T00:00:00 | 55.74
2026-11-13T00:00:00 | 60.06
2026-11-14T00:00:00 | 55.14
... 31 rows, last: 2026-12-01T00:00:00 | 55.29
```

### Toxic releases by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_facility_risk'[state], "v", [Total Toxic Releases Lbs]) ORDER BY [v] DESC
```

```text
IL | 1.339e+06
TX | 1.3e+06
CA | 1.262e+06
PA | 1.258e+06
LA | 1.253e+06
GA | 1.253e+06
OK | 1.226e+06
NC | 1.209e+06
NM | 1.206e+06
OH | 1.186e+06
```

### Toxic releases by latest report year

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_facility_risk'[latest_report_year], "Total Toxic Releases Lbs", [Total Toxic Releases Lbs]) ORDER BY 'gold_epa_facility_risk'[latest_report_year]
```

```text
2018 | 1.817e+06
2019 | 1.87e+06
2020 | 1.898e+06
2021 | 1.753e+06
2022 | 1.78e+06
2023 | 1.624e+06
2024 | 1.75e+06
```

### Water violations by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_water_compliance'[state], "Water Violations", [Water Violations]) ORDER BY [Water Violations] DESC
```

```text
OH | 17
NC | 15
MI | 14
ME | 13
MD | 13
TX | 12
TN | 12
AZ | 12
AK | 12
MT | 12
VA | 12
AL | 12
DE | 11
FL | 10
... 51 rows, last: MO | 3
```

## Page: Community water systems log the most violations

### AQI exceedance days by dominant pollutant

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_air_quality_index'[dominant_pollutant], "AQI Exceedance Days", [AQI Exceedance Days]) ORDER BY [AQI Exceedance Days] DESC
```

```text
LEAD | 233
SO2 | 229
PM2.5 | 228
PM10 | 221
O3 | 211
NO2 | 198
CO | 185
```

### Community systems lead violations

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_water_compliance'[pws_type], "Water Violations", [Water Violations]) ORDER BY [Water Violations] DESC
```

```text
CWS | 311
NTNCWS | 118
TNCWS | 36
```

### Average daily AQI by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_air_quality_index'[state], "Avg Daily AQI", [Avg Daily AQI]) ORDER BY [Avg Daily AQI] DESC
```

```text
WA | 65.9
MS | 65.46
IA | 65.46
MA | 65.14
VA | 64.95
OH | 63.89
TX | 63.79
AK | 63.67
IN | 63.5
WI | 62.91
AZ | 62.45
AR | 62.19
PA | 62.13
MN | 62
... 51 rows, last: MO | 50.75
```

### Water systems by source type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_water_compliance'[source_type], "Water Systems", [Water Systems]) ORDER BY [Water Systems] DESC
```

```text
GROUND_WATER | 5550
SURFACE_WATER | 3423
MIXED | 1020
```

## Page: What sits behind toxic releases and water violations

### Environmental health index by state and tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_environmental_scorecard'[state], 'gold_epa_environmental_scorecard'[health_tier], "Avg Environmental Health Index", [Avg Environmental Health Index])
```

```text
CA | GOOD | 78.92
LA | GOOD | 78.96
IL | GOOD | 78.92
GA | GOOD | 78.95
PA | GOOD | 78.91
OK | GOOD | 78.94
OH | GOOD | 78.88
NM | GOOD | 78.93
NC | GOOD | 78.87
TX | GOOD | 78.95
CA | EXCELLENT | 91.17
LA | EXCELLENT | 91.21
IL | EXCELLENT | 91.17
GA | EXCELLENT | 91.2
... 61 rows, last: SC | EXCELLENT | 91.15
```

## Page: Water system compliance worklist
