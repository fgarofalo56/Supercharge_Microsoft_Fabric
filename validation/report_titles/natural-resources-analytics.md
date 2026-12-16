# Report titles: Natural Resources Analytics

Checked on 2026-12-15 against the deployed semantic model (`natural-resources-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Seismic activity, streamflow and park visitation

### Headline measures

```dax
EVALUATE ROW("Earthquakes", [Earthquakes], "Significant Earthquakes", [Significant Earthquakes], "Avg Streamflow Cfs", [Avg Streamflow Cfs], "Park Visitors", [Park Visitors])
```

```text
5000 | 1067 | 338.5 | 263592729
```

### International leads earthquake counts

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_seismic_risk'[region], "Earthquakes", [Earthquakes], "Significant Earthquakes", [Significant Earthquakes]) ORDER BY [Earthquakes] DESC
```

```text
INTERNATIONAL | 2094 | 448
WEST_COAST | 1369 | 289
ALASKA | 1100 | 243
CENTRAL_US | 250 | 47
HAWAII | 187 | 40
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
Olympic | 34826273
Acadia | 34772053
Arches | 33199178
Zion | 33142324
Yellowstone | 33022304
Glacier | 32508166
Grand Canyon | 31270706
Everglades | 30851725
```

### Average streamflow by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doi_water_resources'[site_state], "Avg Streamflow Cfs", [Avg Streamflow Cfs]) ORDER BY [Avg Streamflow Cfs] DESC
```

```text
UT | 376.5
WA | 375.6
NV | 354.8
OR | 348.3
CO | 341.2
MT | 339.6
CA | 334.7
AZ | 322.5
ID | 311.6
NM | 280.2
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
HAWAII | 187 | 40
ALASKA | 1100 | 243
INTERNATIONAL | 2094 | 448
WEST_COAST | 1369 | 289
CENTRAL_US | 250 | 47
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
Everglades | 2023 | 3029947
Arches | 2023 | 4424312
Yellowstone | 2023 | 3891283
Acadia | 2023 | 3941172
Olympic | 2023 | 6720948
Glacier | 2023 | 3846770
Grand Canyon | 2023 | 2979381
Zion | 2023 | 3484981
Everglades | 2018 | 2124406
Arches | 2018 | 4547892
Yellowstone | 2018 | 3557946
Acadia | 2018 | 3909333
Olympic | 2018 | 3127184
Glacier | 2018 | 5262718
... 64 rows, last: Zion | 2020 | 2469954
```

## Page: Park visitation worklist
