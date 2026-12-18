# Report titles: Commercial Healthcare Operations

Checked on 2026-12-17 against the deployed semantic model (`commercial-healthcare-operations_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Encounters, readmissions and length of stay overview

### Headline measures

```dax
EVALUATE ROW("Total Encounters", [Total Encounters], "Avg Length of Stay", [Avg Length of Stay], "Readmission Rate", [Readmission Rate], "High Risk Encounters", [High Risk Encounters])
```

```text
5000 | 4.997 | 0.1502 | 247
```

### Readmission rate by admission month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[admit_month], "Readmission Rate", [Readmission Rate]) ORDER BY 'gold_healthcare_readmission_risk'[admit_month]
```

```text
2026-05-01T00:00:00 | 0.1366
2026-06-01T00:00:00 | 0.1671
2026-07-01T00:00:00 | 0.1456
2026-08-01T00:00:00 | 0.1568
2026-09-01T00:00:00 | 0.1642
2026-10-01T00:00:00 | 0.1483
2026-11-01T00:00:00 | 0.1263
2026-12-01T00:00:00 | 0.1442
```

### Readmission rate by payer

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[payer], "Readmission Rate", [Readmission Rate]) ORDER BY [Readmission Rate] DESC
```

```text
TRICARE | 0.1839
COMMERCIAL | 0.1559
MEDICAID | 0.1506
MEDICARE | 0.1488
SELF-PAY | 0.1225
```

### Encounters by DRG

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_kpis'[drg_code], "Total Encounters", [Total Encounters]) ORDER BY [Total Encounters] DESC
```

```text
194 | 228
641 | 220
190 | 216
872 | 214
312 | 211
689 | 209
871 | 206
189 | 205
065 | 205
690 | 203
682 | 203
603 | 202
378 | 201
948 | 199
... 25 rows, last: 683 | 175
```

### Average length of stay by DRG

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_kpis'[drg_code], "Avg Length of Stay", [Avg Length of Stay]) ORDER BY [Avg Length of Stay] DESC
```

```text
190 | 5.9
291 | 5.36
194 | 5.33
312 | 5.23
872 | 5.2
948 | 5.18
292 | 5.16
603 | 5.15
189 | 5.12
690 | 5.11
689 | 5.07
191 | 4.96
287 | 4.95
470 | 4.95
... 25 rows, last: 683 | 4.56
```

## Page: Home discharges have the most readmissions

### Length of stay vs readmission rate by DRG

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_kpis'[drg_code], "x", [Avg Length of Stay], "y", [Readmission Rate]) ORDER BY [y] DESC
```

```text
690 | 5.11 | 0.2118
871 | 4.67 | 0.199
603 | 5.15 | 0.1832
392 | 4.82 | 0.1735
193 | 4.84 | 0.172
378 | 4.91 | 0.1692
194 | 5.33 | 0.1667
069 | 4.71 | 0.1641
470 | 4.95 | 0.1629
689 | 5.07 | 0.1627
683 | 4.56 | 0.16
287 | 4.95 | 0.159
682 | 4.7 | 0.1576
641 | 4.73 | 0.1545
... 25 rows, last: 312 | 5.23 | 0.09479
```

### ED to admit minutes by disposition

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[disposition], "Avg ED to Admit Minutes", [Avg ED to Admit Minutes]) ORDER BY [Avg ED to Admit Minutes] DESC
```

```text
AMA | 192
Expired | 189.1
Home | 185.8
SNF | 185.8
Home Health | 185.5
LTAC | 181.8
Rehab | 181.3
Transfer | 177.5
```

### Average length of stay by disposition

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[disposition], "Avg Encounter LOS", [Avg Encounter LOS]) ORDER BY [Avg Encounter LOS] DESC
```

```text
SNF | 5.167
Transfer | 5.146
Expired | 5.117
Rehab | 5.054
LTAC | 5.02
Home | 5.019
Home Health | 4.761
AMA | 4.58
```

### Home has the most readmissions

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[disposition], "Readmission Count", [Readmission Count]) ORDER BY [Readmission Count] DESC
```

```text
Home | 336
Home Health | 111
SNF | 96
Rehab | 76
Expired | 51
LTAC | 37
Transfer | 26
AMA | 18
```

## Page: Rehab, SNF and LTAC discharges carry the highest high-risk share

### What influences the risk tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_healthcare_readmission_risk'[risk_tier]), "n", CALCULATE(COUNTROWS('gold_healthcare_readmission_risk'))) ORDER BY [n] DESC
```

```text
LOW | 3075
MEDIUM | 1678
HIGH | 247
```

### Encounters by payer and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[payer], 'gold_healthcare_readmission_risk'[risk_tier], "Encounters Scored", [Encounters Scored])
```

```text
TRICARE | LOW | 125
COMMERCIAL | LOW | 941
MEDICAID | LOW | 573
MEDICARE | LOW | 1102
SELF-PAY | LOW | 334
TRICARE | MEDIUM | 86
COMMERCIAL | MEDIUM | 500
MEDICAID | MEDIUM | 316
MEDICARE | MEDIUM | 619
SELF-PAY | MEDIUM | 157
TRICARE | HIGH | 12
COMMERCIAL | HIGH | 79
MEDICAID | HIGH | 54
MEDICARE | HIGH | 87
... 15 rows, last: SELF-PAY | HIGH | 15
```

## Page: Encounter worklist for care management
