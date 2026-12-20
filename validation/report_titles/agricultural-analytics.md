# Report titles: Agricultural Analytics

Checked on 2026-12-20 against the deployed semantic model (`agricultural-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Corn leads planted area; beef leads food recalls

### Headline measures

```dax
EVALUATE ROW("Production Value", [Production Value], "Area Planted", [Area Planted], "Total Recalls", [Total Recalls], "High Risk Recalls", [High Risk Recalls])
```

```text
4.507e+11 | 8.887e+08 | 438 | 233
```

### Production value by year

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[year], "Production Value", [Production Value]) ORDER BY 'gold_usda_state_agriculture'[year]
```

```text
2015 | 3.418e+10
2016 | 4.693e+10
2017 | 4.02e+10
2018 | 4.003e+10
2019 | 3.676e+10
2020 | 5.129e+10
2021 | 3.73e+10
2022 | 3.635e+10
2023 | 5.791e+10
2024 | 3.906e+10
2025 | 3.066e+10
```

### Production value by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[state_name], FILTER(VALUES('gold_usda_state_agriculture'[state_name]), 'gold_usda_state_agriculture'[state_name] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Production Value", [Production Value]) ORDER BY [Production Value] DESC
```

```text
IOWA | 7.578e+10
ILLINOIS | 5.717e+10
NEBRASKA | 5.358e+10
KANSAS | 3.944e+10
TEXAS | 3.942e+10
NORTH DAKOTA | 2.935e+10
INDIANA | 2.789e+10
SOUTH DAKOTA | 2.416e+10
MINNESOTA | 2.342e+10
MISSOURI | 1.915e+10
OHIO | 1.513e+10
WISCONSIN | 1.472e+10
ARKANSAS | 1.062e+10
OKLAHOMA | 8.633e+09
... 21 rows, last: TENNESSEE | 7.992e+08
```

### Corn has the most planted area

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_crop_summary'[commodity], "Area Planted", [Area Planted]) ORDER BY [Area Planted] DESC
```

```text
CORN | 3.732e+08
SOYBEANS | 2.54e+08
WHEAT | 1.532e+08
COTTON | 5.043e+07
HAY | 2.965e+07
RICE | 1.256e+07
SORGHUM | 8.428e+06
BARLEY | 4.239e+06
OATS | 2.494e+06
POTATOES | 3.798e+05
```

### Beef has the most recalls

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_food_safety_dashboard'[product_type], 'gold_usda_food_safety_dashboard'[recall_class], "Total Recalls", [Total Recalls]) ORDER BY [Total Recalls] DESC
```

```text
BEEF | Class I | 76
POULTRY | Class I | 48
BEEF | Class II | 41
PORK | Class I | 36
PORK | Class II | 35
PROCESSED | Class I | 32
POULTRY | Class II | 29
READY-TO-EAT | Class I | 20
READY-TO-EAT | Class II | 17
PROCESSED | Class II | 17
IMPORTED | Class II | 15
BEEF | Class III | 14
IMPORTED | Class I | 11
POULTRY | Class III | 10
... 21 rows, last: OTHER | Class III | 1
```

## Page: Corn, wheat and soybeans lead production value

### Corn leads production value

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[dominant_commodity], "Production Value", [Production Value]) ORDER BY [Production Value] DESC
```

```text
CORN | 2.667e+11
SOYBEANS | 9.534e+10
WHEAT | 4.007e+10
COTTON | 1.505e+10
RICE | 1.206e+10
SORGHUM | 1.18e+10
HAY | 7.905e+09
BARLEY | 1.283e+09
POTATOES | 3.009e+08
OATS | 1.19e+08
```

### Area planted by year and commodity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_crop_summary'[year], 'gold_usda_crop_summary'[commodity], "Area Planted", [Area Planted]) ORDER BY 'gold_usda_crop_summary'[year]
```

```text
2015 | SOYBEANS | 9.949e+06
2015 | CORN | 3.483e+07
2015 | HAY | 5.936e+06
2015 | BARLEY | 1.575e+06
2015 | OATS | 4.861e+05
2015 | WHEAT | 2.044e+06
2015 | COTTON | 6.313e+06
2015 | RICE | 1.359e+06
2016 | RICE | 4.711e+05
2016 | HAY | 8.197e+06
2016 | BARLEY | 7.907e+05
2016 | CORN | 3.878e+07
2016 | SOYBEANS | 4.26e+07
2016 | OATS | 2.644e+05
... 83 rows, last: 2025 | SORGHUM | 1.894e+06
```

### Production value by state and dominant commodity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_state_agriculture'[state_name], 'gold_usda_state_agriculture'[dominant_commodity], "Production Value", [Production Value])
```

```text
NORTH DAKOTA | HAY | 9.744e+08
KENTUCKY | HAY | 9.868e+08
WISCONSIN | HAY | 6.966e+08
PENNSYLVANIA | HAY | 4.542e+08
COLORADO | HAY | 5.499e+08
CALIFORNIA | HAY | 3.649e+08
OKLAHOMA | HAY | 2.806e+09
NORTH CAROLINA | HAY | 2.736e+08
TENNESSEE | HAY | 7.992e+08
NORTH DAKOTA | CORN | 8.248e+09
WISCONSIN | CORN | 1.372e+10
PENNSYLVANIA | CORN | 1.225e+09
IOWA | CORN | 4.449e+10
ILLINOIS | CORN | 3.552e+10
... 53 rows, last: SOUTH DAKOTA | OATS | 7.287e+07
```

## Page: Every high-risk recall is Class I

### Recalls by product type and recall class

```dax
EVALUATE SUMMARIZECOLUMNS('gold_usda_food_safety_dashboard'[product_type], 'gold_usda_food_safety_dashboard'[recall_class], "Total Recalls", [Total Recalls])
```

```text
BEEF | Class II | 41
BEEF | Class III | 14
BEEF | Class I | 76
OTHER | Class II | 5
OTHER | Class III | 1
OTHER | Class I | 10
READY-TO-EAT | Class II | 17
READY-TO-EAT | Class III | 3
READY-TO-EAT | Class I | 20
IMPORTED | Class II | 15
IMPORTED | Class III | 1
IMPORTED | Class I | 11
PORK | Class II | 35
PORK | Class III | 8
... 21 rows, last: POULTRY | Class I | 48
```

## Page: Recall worklist by class, product and reason
