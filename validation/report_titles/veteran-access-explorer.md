# Report titles: Veteran Access Explorer

Checked on 2026-12-18 against the deployed semantic model (`veteran-access-explorer_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Clinics deliver most appointments (synthetic)

### Headline measures

```dax
EVALUATE ROW("Facilities", [Facilities], "Avg New-Patient Wait Days (Synthetic)", [Avg New-Patient Wait Days (Synthetic)], "Avg Access Score (Synthetic)", [Avg Access Score (Synthetic)], "Appointments (Synthetic)", [Appointments (Synthetic)])
```

```text
1247 | 28.72 | 48.86 | 48502088
```

### Average access score by month (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_access_monthly'[metric_month], "Avg Access Score (Synthetic)", [Avg Access Score (Synthetic)]) ORDER BY 'gold_va_access_monthly'[metric_month]
```

```text
2026-05-01T00:00:00 | 48.87
2026-06-01T00:00:00 | 48.75
2026-07-01T00:00:00 | 48.84
2026-08-01T00:00:00 | 48.79
2026-09-01T00:00:00 | 48.99
2026-10-01T00:00:00 | 48.89
2026-11-01T00:00:00 | 48.85
2026-12-01T00:00:00 | 48.91
```

### New-patient wait by type (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[facility_type], "Avg New-Patient Wait Days (Synthetic)", [Avg New-Patient Wait Days (Synthetic)]) ORDER BY [Avg New-Patient Wait Days (Synthetic)] DESC
```

```text
Medical Center | 29.49
Clinic | 28.58
```

### Clinics lead appointments (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[facility_type], "Appointments (Synthetic)", [Appointments (Synthetic)]) ORDER BY [Appointments (Synthetic)] DESC
```

```text
Clinic | 40813666
Medical Center | 7688422
```

### Facilities by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[state], FILTER(VALUES('gold_va_facility_dim'[state]), 'gold_va_facility_dim'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Facilities", [Facilities]) ORDER BY [Facilities] DESC
```

```text
FL | 80
NY | 75
TX | 73
CA | 73
OH | 56
PA | 48
MO | 36
IL | 35
MI | 35
AZ | 34
NC | 33
GA | 33
TN | 31
IN | 27
... 51 rows, last: DC | 3
```

### Territories and other codes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[state], FILTER(VALUES('gold_va_facility_dim'[state]), NOT 'gold_va_facility_dim'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Facilities", [Facilities]) ORDER BY [Facilities] DESC
```

```text
PR | 9
GU | 1
MP | 1
VI | 1
```

## Page: Longer waits go with lower access scores (synthetic)

### Longer waits, lower scores (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[facility_name], "x", [Avg New-Patient Wait Days (Synthetic)], "y", [Avg Access Score (Synthetic)]) ORDER BY [y] DESC
```

```text
Cleveland VA Clinic-Superior | 11.32 | 78.7
San Antonio-Pecan Valley VA Clinic | 13.25 | 77.88
Childress VA Clinic | 12.51 | 77.39
Trinka Davis Veterans Village | 13.95 | 77.15
Lake of the Ozarks VA Clinic | 13.21 | 77.1
Arecibo VA Clinic | 14.6 | 76.96
Washington Boulevard VA Clinic | 12.35 | 76.9
Tavares VA Clinic | 13.75 | 76.76
Oxnard VA Clinic | 11.24 | 76.18
Fort Snelling VA Clinic | 13.24 | 76.15
Norfolk VA Clinic | 11.96 | 76.14
Kayenta VA Clinic | 13.9 | 76.04
Cleveland VA Clinic | 11.49 | 75.95
Mexico VA Clinic | 12.31 | 75.85
... 1186 rows, last: Bowling Green VA Clinic | 47.58 | 13.85
```

### Access measures by state (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[state], "Avg New-Patient Wait Days (Synthetic)", [Avg New-Patient Wait Days (Synthetic)], "Avg Access Score (Synthetic)", [Avg Access Score (Synthetic)], "Appointments (Synthetic)", [Appointments (Synthetic)])
```

```text
DE | 31 | 49.85 | 119307
DC | 34.98 | 36.59 | 113431
CT | 29.64 | 48.08 | 373133
CO | 30.74 | 48.43 | 964613
CA | 29.22 | 48.89 | 2677777
AZ | 26.88 | 52.73 | 1311440
AR | 28.96 | 47.29 | 1102745
AL | 31.98 | 43 | 654941
AK | 23.09 | 57.12 | 222196
LA | 31.43 | 45.09 | 719671
KY | 27.63 | 47.67 | 844054
KS | 25.91 | 51.34 | 901529
IN | 28.67 | 50.74 | 1076253
IL | 29.18 | 48.54 | 1333886
... 55 rows, last: SC | 29.24 | 48.46 | 792665
```

## Page: Facility worklist: access by location
