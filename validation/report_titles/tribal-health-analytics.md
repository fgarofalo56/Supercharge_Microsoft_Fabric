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
2026-11-01T00:00:00 | 49
2026-11-02T00:00:00 | 173
2026-11-03T00:00:00 | 169
2026-11-04T00:00:00 | 180
2026-11-05T00:00:00 | 179
2026-11-06T00:00:00 | 181
2026-11-07T00:00:00 | 158
2026-11-08T00:00:00 | 168
2026-11-09T00:00:00 | 169
2026-11-10T00:00:00 | 175
2026-11-11T00:00:00 | 177
2026-11-12T00:00:00 | 173
2026-11-13T00:00:00 | 166
2026-11-14T00:00:00 | 159
... 31 rows, last: 2026-12-01T00:00:00 | 130
```

### Encounters by area office

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_community_kpis'[area_office_std], "Total Encounters", [Total Encounters]) ORDER BY [Total Encounters] DESC
```

```text
Navajo | 1247
Phoenix | 790
Oklahoma City | 729
Great Plains | 531
Albuquerque | 485
Nashville | 256
Billings | 254
Tucson | 244
Bemidji | 234
Portland | 230
```

### Diabetes prevalence by area office

```dax
EVALUATE SUMMARIZECOLUMNS('gold_tribal_community_kpis'[area_office_std], "Diabetes Prevalence Pct", [Diabetes Prevalence Pct]) ORDER BY [Diabetes Prevalence Pct] DESC
```

```text
Nashville | 19.53
Portland | 18.26
Oklahoma City | 17.83
Phoenix | 17.09
Navajo | 17.08
Great Plains | 16.38
Albuquerque | 16.29
Bemidji | 15.81
Billings | 15.75
Tucson | 14.34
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
Oklahoma City | Low | 185
Navajo | Low | 303
Nashville | Low | 66
Bemidji | Low | 52
Billings | Low | 59
Tucson | Low | 47
Albuquerque | Low | 104
Great Plains | Low | 120
Portland | Low | 55
Phoenix | Low | 189
Oklahoma City | Routine | 514
Navajo | Routine | 880
Nashville | Routine | 178
Bemidji | Routine | 173
... 30 rows, last: Phoenix | Medium | 52
```

## Page: Service unit worklist: access and utilization
