# Report titles: Natural Resources Analytics

Checked on 2026-12-17 against the deployed semantic model (`natural-resources-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Seismic activity, streamflow and park visitation

### Headline measures

```dax
EVALUATE ROW("Earthquakes", [Earthquakes], "Significant Earthquakes", [Significant Earthquakes], "Avg Streamflow Cfs", [Avg Streamflow Cfs], "Park Visitors", [Park Visitors])
```

```text
5000 | 1068 | 348.8 | 263592729
```

### Earthquakes by month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_seismic_monthly'[event_month], "Monthly Earthquakes", [Monthly Earthquakes]) ORDER BY 'gold_doi_seismic_monthly'[event_month]
```

```text
2025-11 | 355
2025-12 | 364
2026-01 | 394
2026-02 | 363
2026-03 | 402
2026-04 | 385
2026-05 | 375
2026-06 | 390
2026-07 | 405
2026-08 | 413
2026-09 | 396
2026-10 | 396
2026-11 | 362
```

### Park visitors by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_park_performance'[state], "v", [Park Visitors]) ORDER BY [v] DESC
```

```text
UT | 66341502
WA | 34826273
ME | 34772053
WY | 33022304
MT | 32508166
AZ | 31270706
FL | 30851725
```

### Park visitors by park

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_park_performance'[park_name], "Park Visitors", [Park Visitors]) ORDER BY [Park Visitors] DESC
```

```text
Mistwood Peaks | 34826273
Gullhaven | 34772053
Stonebow | 33199178
Redmantle | 33142324
Emberfall | 33022304
Frostmere | 32508166
Ochre Gorge | 31270706
Heronmarsh | 30851725
```

### Average streamflow by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_water_resources'[site_state], "Avg Streamflow Cfs", [Avg Streamflow Cfs]) ORDER BY [Avg Streamflow Cfs] DESC
```

```text
WA | 398.8
MT | 384
CA | 375.9
UT | 374.7
ID | 358.3
OR | 348.7
CO | 338.7
AZ | 320.7
NV | 311.2
NM | 277.1
```

## Page: Park visitors, growth drivers and earthquakes by region

### What influences growth category

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_doi_park_performance'[growth_category]), "n", CALCULATE(COUNTROWS('gold_doi_park_performance'))) ORDER BY [n] DESC
```

```text
SURGING | 16
SHARP_DECLINE | 13
GROWING | 11
DECLINING | 10
BASELINE | 8
STABLE | 6
```

### International logs the most earthquakes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_seismic_risk'[region], "Earthquakes", [Earthquakes], "Significant Earthquakes", [Significant Earthquakes])
```

```text
HAWAII | 190 | 42
ALASKA | 1108 | 247
INTERNATIONAL | 2066 | 443
WEST_COAST | 1390 | 291
CENTRAL_US | 246 | 45
```

## Page: Park visitors by year, 2018 to 2025

### Park visitors by year

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_park_performance'[visit_year], "Park Visitors", [Park Visitors]) ORDER BY 'gold_doi_park_performance'[visit_year]
```

```text
2018 | 29351379
2019 | 30760168
2020 | 37151559
2021 | 31337797
2022 | 36916794
2023 | 32318794
2024 | 31530265
2025 | 34225973
```

### Park visitors by park and year

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_park_performance'[park_name], 'gold_doi_park_performance'[visit_year], "Park Visitors", [Park Visitors])
```

```text
Gullhaven | 2023 | 3941172
Heronmarsh | 2023 | 3029947
Stonebow | 2023 | 4424312
Emberfall | 2023 | 3891283
Mistwood Peaks | 2023 | 6720948
Redmantle | 2023 | 3484981
Ochre Gorge | 2023 | 2979381
Frostmere | 2023 | 3846770
Gullhaven | 2018 | 3909333
Heronmarsh | 2018 | 2124406
Stonebow | 2018 | 4547892
Emberfall | 2018 | 3557946
Mistwood Peaks | 2018 | 3127184
Redmantle | 2018 | 3584150
... 64 rows, last: Frostmere | 2020 | 4517890
```

## Page: Park visitation worklist
