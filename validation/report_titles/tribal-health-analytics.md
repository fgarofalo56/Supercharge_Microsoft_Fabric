# Report titles: Tribal Health Analytics

Checked on 2026-12-16 against the deployed semantic model (`tribal-health-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Most patients fall in the routine care complexity tier

### Headline measures

```dax
EVALUATE ROW("Total Patients", [Total Patients], "Total Encounters", [Total Encounters], "Diabetes Prevalence Pct", [Diabetes Prevalence Pct], "Telehealth Rate Pct", [Telehealth Rate Pct])
```

```text
5000 | 5000 | 16.96 | 7.3
```

### Patients by date of last encounter

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_patient_360'[last_encounter_date], "Patients", [Patients]) ORDER BY 'gold_tribal_patient_360'[last_encounter_date]
```

```text
2026-11-16T00:00:00 | 30
2026-11-17T00:00:00 | 175
2026-11-18T00:00:00 | 167
2026-11-19T00:00:00 | 180
2026-11-20T00:00:00 | 180
2026-11-21T00:00:00 | 178
2026-11-22T00:00:00 | 162
2026-11-23T00:00:00 | 160
2026-11-24T00:00:00 | 172
2026-11-25T00:00:00 | 181
2026-11-26T00:00:00 | 168
2026-11-27T00:00:00 | 176
2026-11-28T00:00:00 | 165
2026-11-29T00:00:00 | 171
... 31 rows, last: 2026-12-16T00:00:00 | 148
```

### Encounters by area office

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_community_kpis'[area_office_std], "Total Encounters", [Total Encounters]) ORDER BY [Total Encounters] DESC
```

```text
Alder Basin | 1247
Copper Mesa | 790
Central Prairie | 729
Northern Prairie | 531
High Desert | 485
Eastern Valleys | 256
Summit Range | 254
Southern Flats | 244
Inland Lakes | 234
Coastal Range | 230
```

### Diabetes prevalence by area office

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_community_kpis'[area_office_std], "Diabetes Prevalence Pct", [Diabetes Prevalence Pct]) ORDER BY [Diabetes Prevalence Pct] DESC
```

```text
Eastern Valleys | 19.53
Coastal Range | 18.26
Central Prairie | 17.83
Copper Mesa | 17.09
Alder Basin | 17.08
Northern Prairie | 16.38
High Desert | 16.29
Inland Lakes | 15.81
Summit Range | 15.75
Southern Flats | 14.34
```

### Most patients are routine complexity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_patient_360'[care_complexity], "Patients", [Patients]) ORDER BY [Patients] DESC
```

```text
Routine | 3580
Low | 1180
Medium | 240
```

## Page: Coverage, telehealth use and care complexity

### Patients by insurance type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_patient_360'[current_insurance_type], "Patients", [Patients]) ORDER BY [Patients] DESC
```

```text
MEDICAID | 1651
IHS_CONTRACT | 1205
MEDICARE | 1055
UNINSURED | 456
PRIVATE | 421
VA | 212
```

### Patients by area office and care complexity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_patient_360'[primary_area_office], 'gold_tribal_patient_360'[care_complexity], "Patients", [Patients])
```

```text
High Desert | Low | 104
Inland Lakes | Low | 52
Summit Range | Low | 59
Central Prairie | Low | 185
Coastal Range | Low | 55
Northern Prairie | Low | 120
Eastern Valleys | Low | 66
Southern Flats | Low | 47
Alder Basin | Low | 303
Copper Mesa | Low | 189
High Desert | Routine | 356
Inland Lakes | Routine | 173
Summit Range | Routine | 182
Central Prairie | Routine | 514
... 30 rows, last: Copper Mesa | Medium | 52
```

## Page: Service unit worklist: access and utilization
