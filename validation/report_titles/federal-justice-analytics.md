# Report titles: Federal Justice Analytics

Checked on 2026-12-15 against the deployed semantic model (`federal-justice-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Property offenses account for the most reported incidents

### Headline measures

```dax
EVALUATE ROW("Total Incidents", [Total Incidents], "Total Arrests", [Total Arrests], "Clearance Rate", [Clearance Rate], "Arrest Rate", [Arrest Rate])
```

```text
2000 | 825 | 0.463 | 0.4125
```

### Incidents and arrests by offense category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[offense_category], "Total Incidents", [Total Incidents], "Total Arrests", [Total Arrests]) ORDER BY [Total Incidents] DESC
```

```text
Property | 1135 | 466
Persons | 537 | 224
Society | 328 | 135
```

### Incidents by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[state_code], "Total Incidents", [Total Incidents]) ORDER BY [Total Incidents] DESC
```

```text
CA | 234
TX | 164
NY | 135
FL | 121
OH | 76
NC | 68
IL | 68
GA | 65
PA | 64
MI | 62
NJ | 53
MA | 43
VA | 43
CO | 42
... 52 rows, last: WY | 2
```

### Clearance rate by offense category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[offense_category], "Clearance Rate", [Clearance Rate]) ORDER BY [Clearance Rate] DESC
```

```text
Society | 0.4848
Property | 0.467
Persons | 0.4413
```

## Page: Low-risk tier incidents are cleared most often

### What influences the risk tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_doj_crime_trends'[risk_tier]), "n", CALCULATE(COUNTROWS('gold_doj_crime_trends'))) ORDER BY [n] DESC
```

```text
LOW | 75
MODERATE | 50
HIGH | 24
```

### Clearance rate by offense category and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_crime_trends'[offense_category], 'gold_doj_crime_trends'[risk_tier], "Clearance Rate", [Clearance Rate])
```

```text
Persons | LOW | 0.6061
Property | LOW | 0.5417
Society | LOW | 0.6203
Persons | MODERATE | 0.4031
Property | MODERATE | 0.4211
Society | MODERATE | 0.4094
Persons | HIGH | 0.1538
Property | HIGH | 0.2143
Society | HIGH | 0.2093
```

## Page: Sentence length and drug seizures

### Sentence length by offense category

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_sentencing_analytics'[offense_category], "Avg Sentence Months", [Avg Sentence Months]) ORDER BY [Avg Sentence Months] DESC
```

```text
Sex Offenses | 96.95
Child Pornography | 79.88
Robbery | 76.06
Drug Trafficking | 73.76
Firearms | 70.96
Racketeering/Extortion | 70.51
Assault | 46.58
Money Laundering | 44.68
Fraud/Theft/Embezzlement | 41.92
Other | 38.57
Tax Offenses | 32.81
Antitrust | 30.42
Environmental/Wildlife | 22.38
Immigration | 21.96
```

### Average sentence length by district court

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_sentencing_analytics'[district_court], "Avg Sentence Months", [Avg Sentence Months]) ORDER BY [Avg Sentence Months] DESC
```

```text
NDIA | 75.24
MT | 74.74
WDWI | 69.5
MDAL | 69.25
EDNY | 68.56
EDSC | 68.06
OR | 67.47
DMD | 65.89
EDOK | 64.44
EDVA | 64.38
EDNY_MAG | 64.21
SDIN | 64.1
SC | 63.95
EDTX | 63.86
... 95 rows, last: EDIN | 40.35
```

### Street value seized by drug type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_drug_enforcement'[drug_type], "Drug Street Value", [Drug Street Value]) ORDER BY [Drug Street Value] DESC
```

```text
Cocaine | 2.538e+09
Methamphetamine | 8.181e+08
Fentanyl | 7.622e+08
Cannabis | 4.942e+08
Heroin | 3.467e+08
Other | 3.454e+07
MDMA | 1.366e+07
```

### Street value seized by DEA region

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_drug_enforcement'[dea_region], "Drug Street Value", [Drug Street Value]) ORDER BY [Drug Street Value] DESC
```

```text
New York | 5.542e+08
Dallas | 4.972e+08
Houston | 4.18e+08
Detroit | 3.595e+08
Miami | 2.88e+08
Caribbean | 2.686e+08
El Paso | 2.619e+08
New Orleans | 2.61e+08
San Francisco | 2.475e+08
San Diego | 2.276e+08
St. Louis | 2.245e+08
Chicago | 2.192e+08
Atlanta | 1.851e+08
Los Angeles | 1.834e+08
... 23 rows, last: Denver | 3.943e+07
```

## Page: State and offense worklist: clearance and arrest rates
