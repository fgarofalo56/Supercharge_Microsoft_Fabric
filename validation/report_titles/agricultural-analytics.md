# Report titles: Agricultural Analytics

Checked on 2026-12-17 against the deployed semantic model (`agricultural-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Corn leads planted area; beef leads food recalls

### Headline measures

```dax
EVALUATE ROW("Production Value", [Production Value], "Area Planted", [Area Planted], "Total Recalls", [Total Recalls], "High Risk Recalls", [High Risk Recalls])
```

```text
5.314e+11 | 1.426e+09 | 442 | 239
```

### Production value by year

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[year], "Production Value", [Production Value]) ORDER BY 'gold_usda_state_agriculture'[year]
```

```text
2015 | 4.05e+10
2016 | 6.523e+10
2017 | 1.203e+10
2018 | 6.022e+08
2019 | 5.003e+10
2020 | 1.029e+11
2021 | 6.015e+10
2022 | 2.364e+10
2023 | 4.635e+10
2024 | 5.612e+10
2025 | 7.38e+10
```

### Production value by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[state_name], FILTER(VALUES('gold_usda_state_agriculture'[state_name]), 'gold_usda_state_agriculture'[state_name] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Production Value", [Production Value]) ORDER BY [Production Value] DESC
```

```text
MISSISSIPPI | 5.857e+10
OKLAHOMA | 5.328e+10
IOWA | 4.533e+10
ILLINOIS | 4.262e+10
MINNESOTA | 4.013e+10
TENNESSEE | 3.968e+10
SOUTH DAKOTA | 3.907e+10
NORTH DAKOTA | 2.4e+10
NEBRASKA | 2.37e+10
KENTUCKY | 2.221e+10
OHIO | 2.209e+10
MISSOURI | 2.084e+10
ARKANSAS | 1.961e+10
COLORADO | 1.902e+10
... 25 rows, last: INDIANA | 0
```

### Corn has the most planted area

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_crop_summary'[commodity], "Area Planted", [Area Planted]) ORDER BY [Area Planted] DESC
```

```text
CORN | 4.336e+08
SOYBEANS | 3.112e+08
WHEAT | 2.443e+08
COTTON | 1.285e+08
BARLEY | 8.698e+07
RICE | 6.82e+07
OATS | 4.511e+07
POTATOES | 4.367e+07
SORGHUM | 4.268e+07
HAY | 2.214e+07
```

### Beef has the most recalls

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_food_safety_dashboard'[product_type], 'gold_usda_food_safety_dashboard'[recall_class], "Total Recalls", [Total Recalls]) ORDER BY [Total Recalls] DESC
```

```text
BEEF | Class I | 73
PORK | Class I | 49
POULTRY | Class I | 48
BEEF | Class II | 47
POULTRY | Class II | 33
PORK | Class II | 33
PROCESSED | Class I | 29
PROCESSED | Class II | 22
READY-TO-EAT | Class I | 18
READY-TO-EAT | Class II | 14
IMPORTED | Class II | 11
IMPORTED | Class I | 11
OTHER | Class I | 11
BEEF | Class III | 10
... 20 rows, last: IMPORTED | Class III | 2
```

## Page: Corn, wheat and soybeans lead production value

### Corn leads production value

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[dominant_commodity], "Production Value", [Production Value]) ORDER BY [Production Value] DESC
```

```text
CORN | 1.769e+11
WHEAT | 1.25e+11
SOYBEANS | 1.104e+11
RICE | 4.405e+10
SORGHUM | 2.812e+10
OATS | 2.721e+10
BARLEY | 1.76e+10
COTTON | 1.673e+09
HAY | 3.747e+08
POTATOES | 0
```

### Area planted by year and commodity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_crop_summary'[year], 'gold_usda_crop_summary'[commodity], "Area Planted", [Area Planted]) ORDER BY 'gold_usda_crop_summary'[year]
```

```text
2015 | OATS | 2.576e+06
2015 | BARLEY | 4.046e+06
2015 | WHEAT | 1.293e+07
2015 | COTTON | 2.385e+06
2015 | CORN | 2.899e+07
2015 | SOYBEANS | 2.361e+07
2016 | HAY | 4.092e+05
2016 | SORGHUM | 7.799e+05
2016 | COTTON | 2.44e+07
2016 | WHEAT | 1.597e+07
2016 | OATS | 6.439e+06
2016 | SOYBEANS | 2.791e+07
2016 | CORN | 3.606e+07
2016 | BARLEY | 4.714e+06
... 73 rows, last: 2025 | HAY | 1.833e+06
```

### Production value by state and dominant commodity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[state_name], 'gold_usda_state_agriculture'[dominant_commodity], "Production Value", [Production Value])
```

```text
TEXAS | HAY | 0
SOUTH CAROLINA | HAY | 0
WISCONSIN | HAY | 0
PENNSYLVANIA | HAY | 0
COLORADO | HAY | 3.747e+08
MINNESOTA | HAY | 0
SOUTH DAKOTA | CORN | 6.894e+08
MISSISSIPPI | CORN | 1.252e+10
NORTH CAROLINA | CORN | 0
NORTH DAKOTA | CORN | 0
ARIZONA | CORN | 1.18e+10
SOUTH CAROLINA | CORN | 0
WISCONSIN | CORN | 0
MISSOURI | CORN | 0
... 120 rows, last: MINNESOTA | OATS | 0
```

## Page: Every high-risk recall is Class I

### Recalls by product type and recall class

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_food_safety_dashboard'[product_type], 'gold_usda_food_safety_dashboard'[recall_class], "Total Recalls", [Total Recalls])
```

```text
BEEF | Class II | 47
BEEF | Class III | 10
BEEF | Class I | 73
OTHER | Class II | 4
OTHER | Class I | 11
READY-TO-EAT | Class II | 14
READY-TO-EAT | Class III | 4
READY-TO-EAT | Class I | 18
IMPORTED | Class II | 11
IMPORTED | Class III | 2
IMPORTED | Class I | 11
PORK | Class II | 33
PORK | Class III | 9
PORK | Class I | 49
... 20 rows, last: POULTRY | Class I | 48
```

## Page: Recall worklist by class, product and reason
