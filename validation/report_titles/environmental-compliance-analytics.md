# Report titles: Environmental Compliance Analytics

Checked on 2026-12-18 against the deployed semantic model (`environmental-compliance-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Air quality, toxic releases and water violations overview

### Headline measures

```dax
EVALUATE ROW("Avg Daily AQI", [Avg Daily AQI], "AQI Exceedance Days", [AQI Exceedance Days], "Total Toxic Releases Lbs", [Total Toxic Releases Lbs], "Water Violations", [Water Violations])
```

```text
59.45 | 1481 | 1.249e+07 | 498
```

### Average daily AQI by date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_air_quality_index'[date], "Avg Daily AQI", [Avg Daily AQI]) ORDER BY 'gold_epa_air_quality_index'[date]
```

```text
2025-10-19T00:00:00 | 59.93
2025-10-20T00:00:00 | 51.13
2025-10-21T00:00:00 | 69.22
2025-10-22T00:00:00 | 41.78
2025-10-23T00:00:00 | 54.43
2025-10-24T00:00:00 | 78.62
2025-10-25T00:00:00 | 61.86
2025-10-26T00:00:00 | 84.14
2025-10-27T00:00:00 | 54.12
2025-10-28T00:00:00 | 88.61
2025-10-29T00:00:00 | 64.34
2025-10-30T00:00:00 | 55.58
2025-10-31T00:00:00 | 60.32
2025-11-01T00:00:00 | 50.7
... 426 rows, last: 2026-12-18T00:00:00 | 40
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
ND | 17
ME | 15
AR | 14
WY | 14
AK | 14
OR | 14
DE | 13
AL | 13
NM | 13
NV | 13
NH | 13
VA | 12
MN | 12
UT | 12
... 51 rows, last: WA | 2
```

## Page: Community water systems log the most violations

### AQI exceedance days by dominant pollutant

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_air_quality_index'[dominant_pollutant], "AQI Exceedance Days", [AQI Exceedance Days]) ORDER BY [AQI Exceedance Days] DESC
```

```text
SO2 | 244
O3 | 220
PM2.5 | 220
LEAD | 217
PM10 | 216
NO2 | 185
CO | 179
```

### Community systems lead violations

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_water_compliance'[pws_type], "Water Violations", [Water Violations]) ORDER BY [Water Violations] DESC
```

```text
CWS | 351
NTNCWS | 102
TNCWS | 45
```

### Average daily AQI by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_air_quality_index'[state], "Avg Daily AQI", [Avg Daily AQI]) ORDER BY [Avg Daily AQI] DESC
```

```text
WA | 66.26
WI | 65.14
IL | 64.52
TX | 64.22
MI | 64
AZ | 63.99
ME | 63.84
AK | 63.24
AR | 62.87
VA | 62.71
OR | 62.55
ID | 62.07
OH | 61.97
AL | 61.84
... 51 rows, last: FL | 52.64
```

### Water systems by source type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_water_compliance'[source_type], "Water Systems", [Water Systems]) ORDER BY [Water Systems] DESC
```

```text
GROUND_WATER | 5521
SURFACE_WATER | 3516
MIXED | 956
```

## Page: What sits behind toxic releases and water violations

### Environmental health index by state and tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_epa_environmental_scorecard'[state], 'gold_epa_environmental_scorecard'[health_tier], "Avg Environmental Health Index", [Avg Environmental Health Index])
```

```text
CA | GOOD | 73.79
LA | GOOD | 74.6
IL | GOOD | 74.04
GA | GOOD | 74.49
PA | GOOD | 74.86
OK | GOOD | 74.59
OH | GOOD | 74.06
NM | GOOD | 74.04
NC | GOOD | 74.4
TX | GOOD | 74.4
DE | EXCELLENT | 86.58
DC | EXCELLENT | 87.11
CT | EXCELLENT | 85.88
CO | EXCELLENT | 86.48
... 61 rows, last: SC | EXCELLENT | 86.59
```

## Page: Water system compliance worklist
