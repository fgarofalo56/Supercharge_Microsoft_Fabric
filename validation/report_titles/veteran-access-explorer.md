# Report titles: Veteran Access Explorer

Checked on 2026-12-15 against the deployed semantic model (`veteran-access-explorer_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Clinics deliver most appointments (synthetic)

### Headline measures

```dax
EVALUATE ROW("Facilities", [Facilities], "Avg New-Patient Wait Days (Synthetic)", [Avg New-Patient Wait Days (Synthetic)], "Avg Access Score (Synthetic)", [Avg Access Score (Synthetic)], "Appointments (Synthetic)", [Appointments (Synthetic)])
```

```text
1247 | 28.94 | 49.13 | 12419626
```

### New-patient wait by type (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[facility_type], "Avg New-Patient Wait Days (Synthetic)", [Avg New-Patient Wait Days (Synthetic)]) ORDER BY [Avg New-Patient Wait Days (Synthetic)] DESC
```

```text
Medical Center | 29.55
Clinic | 28.83
```

### Clinics lead appointments (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[facility_type], "Appointments (Synthetic)", [Appointments (Synthetic)]) ORDER BY [Appointments (Synthetic)] DESC
```

```text
Clinic | 10492828
Medical Center | 1926798
```

### Facilities by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[state], "Facilities", [Facilities]) ORDER BY [Facilities] DESC
```

```text
FL | 80
NY | 75
CA | 73
TX | 73
OH | 56
PA | 48
MO | 36
MI | 35
IL | 35
AZ | 34
GA | 33
NC | 33
TN | 31
IN | 27
... 55 rows, last: VI | 1
```

## Page: Longer waits go with lower access scores (synthetic)

### Longer waits, lower scores (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[facility_name], "x", [Avg New-Patient Wait Days (Synthetic)], "y", [Avg Access Score (Synthetic)]) ORDER BY [y] DESC
```

```text
Armstrong County VA Clinic | 12.15 | 80.1
Coudersport VA Clinic | 11.4 | 79.85
Fort Worth VA Clinic | 10.6 | 79.25
Lackawanna VA Clinic | 11.8 | 79
Green Valley VA Clinic | 13.8 | 78.95
Mission VA Clinic | 10.75 | 78.5
West Plains VA Clinic | 12.1 | 78.1
Bath VA Mobile Clinic | 12.85 | 77.6
Montevideo VA Clinic | 15.3 | 77.25
Carbondale VA Clinic | 13.85 | 76.45
Washington County VA Clinic | 12.3 | 76.45
Bowling Green VA Clinic | 11.6 | 76.3
Johnson County VA Clinic | 16 | 76.3
Oxford VA Clinic | 13 | 76.15
... 1186 rows, last: Palestine VA Clinic | 45 | 17.35
```

### Access measures by state (synthetic)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_va_facility_dim'[state], "Avg New-Patient Wait Days (Synthetic)", [Avg New-Patient Wait Days (Synthetic)], "Avg Access Score (Synthetic)", [Avg Access Score (Synthetic)], "Appointments (Synthetic)", [Appointments (Synthetic)])
```

```text
DE | 29.14 | 48.86 | 44062
DC | 25.95 | 53 | 27239
CT | 29.51 | 45.96 | 85696
CO | 27.78 | 51.04 | 240732
CA | 29.61 | 47.55 | 723794
AZ | 27.43 | 49.64 | 295538
AR | 30.1 | 46.09 | 282776
AL | 26.57 | 52.18 | 242913
AK | 28.81 | 50.65 | 66997
LA | 30.18 | 46.8 | 222018
KY | 31.44 | 47.83 | 196836
KS | 27.48 | 51.64 | 149569
IN | 29.44 | 48.44 | 230981
IL | 31.04 | 49.64 | 363206
... 55 rows, last: SC | 26.97 | 50.27 | 151231
```

## Page: Facility worklist: access by location
