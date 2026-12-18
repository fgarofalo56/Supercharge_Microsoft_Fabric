# Report titles: Federal Justice Analytics

Checked on 2026-12-17 against the deployed semantic model (`federal-justice-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Property offenses account for the most reported incidents

### Headline measures

```dax
EVALUATE ROW("Total Incidents", [Total Incidents], "Total Arrests", [Total Arrests], "Clearance Rate", [Clearance Rate], "Arrest Rate", [Arrest Rate])
```

```text
5000 | 2079 | 0.4782 | 0.4158
```

### Incidents and arrests by offense category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[offense_category], "Total Incidents", [Total Incidents], "Total Arrests", [Total Arrests]) ORDER BY [Total Incidents] DESC
```

```text
Property | 2895 | 1210
Persons | 1306 | 547
Society | 799 | 322
```

### Incidents by year (latest year to date)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[reporting_year], "Total Incidents", [Total Incidents]) ORDER BY 'gold_doj_crime_trends'[reporting_year]
```

```text
2023 | 1248
2024 | 1248
2025 | 1278
2026 | 1226
```

### Clearance rate by offense category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[offense_category], "Clearance Rate", [Clearance Rate]) ORDER BY [Clearance Rate] DESC
```

```text
Property | 0.4836
Society | 0.4718
Persons | 0.4701
```

## Page: Where incidents are reported

### Incidents by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[state_code], FILTER(VALUES('gold_doj_crime_trends'[state_code]), 'gold_doj_crime_trends'[state_code] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Total Incidents", [Total Incidents]) ORDER BY [Total Incidents] DESC
```

```text
CA | 590
TX | 412
NY | 317
FL | 293
IL | 187
OH | 180
NC | 178
PA | 174
GA | 155
MI | 148
NJ | 141
VA | 139
TN | 116
MA | 108
... 51 rows, last: WY | 6
```

### Territories and other codes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[state_code], FILTER(VALUES('gold_doj_crime_trends'[state_code]), NOT 'gold_doj_crime_trends'[state_code] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Total Incidents", [Total Incidents]) ORDER BY [Total Incidents] DESC
```

```text
PR | 18
```

### Top 10 states by incidents

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[state_code], "Total Incidents", [Total Incidents]) ORDER BY [Total Incidents] DESC
```

```text
CA | 590
TX | 412
NY | 317
FL | 293
IL | 187
OH | 180
NC | 178
PA | 174
GA | 155
MI | 148
NJ | 141
VA | 139
TN | 116
MA | 108
... 52 rows, last: WY | 6
```

## Page: Low-risk tier incidents are cleared most often

### Incidents by risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[risk_tier], "Total Incidents", [Total Incidents]) ORDER BY [Total Incidents] DESC
```

```text
LOW | 2299
MODERATE | 2193
HIGH | 470
CRITICAL | 38
```

### Clearance rate by offense category and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[offense_category], 'gold_doj_crime_trends'[risk_tier], "Clearance Rate", [Clearance Rate])
```

```text
Persons | LOW | 0.6296
Property | LOW | 0.5739
Society | LOW | 0.6619
Persons | CRITICAL | 0.1071
Property | CRITICAL | 0
Society | CRITICAL | 0
Persons | MODERATE | 0.412
Property | MODERATE | 0.4286
Society | MODERATE | 0.396
Persons | HIGH | 0.1688
Property | HIGH | 0.1939
Society | HIGH | 0.1793
```

## Page: Sentence length and drug seizures

### Sentence length by offense category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_sentencing_analytics'[offense_category], "Avg Sentence Months", [Avg Sentence Months]) ORDER BY [Avg Sentence Months] DESC
```

```text
Sex Offenses | 95.26
Child Pornography | 77.73
Racketeering/Extortion | 75.27
Drug Trafficking | 74.47
Robbery | 70.92
Firearms | 69.78
Assault | 42.69
Money Laundering | 42.21
Fraud/Theft/Embezzlement | 41.65
Other | 39.78
Antitrust | 33.19
Tax Offenses | 30.33
Immigration | 23.94
Environmental/Wildlife | 22.8
```

### Average sentence length by district court

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_sentencing_analytics'[district_court], "Avg Sentence Months", [Avg Sentence Months]) ORDER BY [Avg Sentence Months] DESC
```

```text
NDMS | 68.47
NDIL_MAG | 65.61
DC | 65.2
NJ | 64.5
MDNC | 64
OR | 63.64
NH | 62.89
AK | 62.42
WY | 62.36
WDWI | 61.96
MDTN | 61.58
EDNY | 61.35
MN | 61.31
EDOK | 61.1
... 95 rows, last: MA | 45.79
```

### Street value seized by drug type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_drug_enforcement'[drug_type], "Drug Street Value", [Drug Street Value]) ORDER BY [Drug Street Value] DESC
```

```text
Cocaine | 5.453e+09
Fentanyl | 1.95e+09
Methamphetamine | 1.877e+09
Cannabis | 1.479e+09
Heroin | 6.945e+08
Other | 1.096e+08
MDMA | 6.673e+07
```

### Street value seized by DEA region

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_drug_enforcement'[dea_region], "Drug Street Value", [Drug Street Value]) ORDER BY [Drug Street Value] DESC
```

```text
El Paso | 1.012e+09
San Diego | 9.067e+08
Dallas | 8.404e+08
Atlanta | 7.825e+08
Los Angeles | 7.335e+08
New York | 7.154e+08
Chicago | 6.053e+08
Miami | 5.87e+08
San Francisco | 5.376e+08
Louisville | 5.219e+08
Houston | 4.987e+08
New Orleans | 4.606e+08
Caribbean | 4.029e+08
Detroit | 4.009e+08
... 23 rows, last: Seattle | 1.52e+08
```

## Page: State and offense worklist: clearance and arrest rates
