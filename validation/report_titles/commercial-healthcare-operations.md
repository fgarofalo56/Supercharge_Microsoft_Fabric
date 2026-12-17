# Report titles: Commercial Healthcare Operations

Checked on 2026-12-15 against the deployed semantic model (`commercial-healthcare-operations_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Encounters, readmissions and length of stay overview

### Headline measures

```dax
EVALUATE ROW("Total Encounters", [Total Encounters], "Avg Length of Stay", [Avg Length of Stay], "Readmission Rate", [Readmission Rate], "High Risk Encounters", [High Risk Encounters])
```

```text
5000 | 4.963 | 0.1494 | 244
```

### Encounters by payer

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[payer], "Encounters Scored", [Encounters Scored]) ORDER BY [Encounters Scored] DESC
```

```text
MEDICARE | 1785
COMMERCIAL | 1533
MEDICAID | 964
SELF-PAY | 502
TRICARE | 216
```

### Readmission rate by payer

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[payer], "Readmission Rate", [Readmission Rate]) ORDER BY [Readmission Rate] DESC
```

```text
TRICARE | 0.1852
COMMERCIAL | 0.1579
MEDICARE | 0.1468
MEDICAID | 0.1432
SELF-PAY | 0.1295
```

### Encounters by DRG

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_kpis'[drg_code], "Total Encounters", [Total Encounters]) ORDER BY [Total Encounters] DESC
```

```text
194 | 233
641 | 226
190 | 217
689 | 215
312 | 212
682 | 211
690 | 210
065 | 207
872 | 206
603 | 204
378 | 204
189 | 201
871 | 201
287 | 200
... 25 rows, last: 470 | 175
```

### Average length of stay by DRG

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_kpis'[drg_code], "Avg Length of Stay", [Avg Length of Stay]) ORDER BY [Avg Length of Stay] DESC
```

```text
291 | 5.53
194 | 5.52
190 | 5.47
312 | 5.19
872 | 5.13
603 | 5.13
948 | 5.08
690 | 5.03
292 | 5.01
189 | 4.99
287 | 4.97
470 | 4.97
191 | 4.96
689 | 4.93
... 25 rows, last: 683 | 4.53
```

## Page: Home discharges have the most readmissions

### Length of stay vs readmission rate by DRG

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_kpis'[drg_code], "x", [Avg Length of Stay], "y", [Readmission Rate]) ORDER BY [y] DESC
```

```text
871 | 4.67 | 0.2189
690 | 5.03 | 0.1857
603 | 5.13 | 0.1765
069 | 4.68 | 0.1719
470 | 4.97 | 0.1714
287 | 4.97 | 0.17
392 | 4.54 | 0.1694
682 | 4.92 | 0.1659
689 | 4.93 | 0.1628
378 | 4.87 | 0.1618
194 | 5.52 | 0.1588
193 | 4.89 | 0.1551
641 | 4.53 | 0.1549
191 | 4.96 | 0.1429
... 25 rows, last: 312 | 5.19 | 0.08491
```

### ED to admit minutes by disposition

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[disposition], "Avg ED to Admit Minutes", [Avg ED to Admit Minutes]) ORDER BY [Avg ED to Admit Minutes] DESC
```

```text
Expired | 191.7
AMA | 188.7
Home Health | 186.6
LTAC | 186
Home | 184.9
SNF | 184.1
Rehab | 182.7
Transfer | 175.4
```

### Transfers have the longest stay

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[disposition], "Avg Encounter LOS", [Avg Encounter LOS]) ORDER BY [Avg Encounter LOS] DESC
```

```text
Transfer | 5.468
SNF | 5.147
Rehab | 5.029
Expired | 5.008
Home | 4.972
LTAC | 4.848
Home Health | 4.729
AMA | 4.497
```

### Home has the most readmissions

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[disposition], "Readmission Count", [Readmission Count]) ORDER BY [Readmission Count] DESC
```

```text
Home | 335
Home Health | 112
SNF | 94
Rehab | 73
Expired | 50
LTAC | 35
Transfer | 27
AMA | 21
```

## Page: Rehab, SNF and LTAC discharges carry the highest high-risk share

### What influences the risk tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_healthcare_readmission_risk'[risk_tier]), "n", CALCULATE(COUNTROWS('gold_healthcare_readmission_risk'))) ORDER BY [n] DESC
```

```text
LOW | 3070
MEDIUM | 1686
HIGH | 244
```

### Encounters by payer and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_healthcare_readmission_risk'[payer], 'gold_healthcare_readmission_risk'[risk_tier], "Encounters Scored", [Encounters Scored])
```

```text
TRICARE | LOW | 122
COMMERCIAL | LOW | 939
MEDICAID | LOW | 587
MEDICARE | LOW | 1094
SELF-PAY | LOW | 328
TRICARE | MEDIUM | 83
COMMERCIAL | MEDIUM | 511
MEDICAID | MEDIUM | 329
MEDICARE | MEDIUM | 605
SELF-PAY | MEDIUM | 158
TRICARE | HIGH | 11
COMMERCIAL | HIGH | 83
MEDICAID | HIGH | 48
MEDICARE | HIGH | 86
... 15 rows, last: SELF-PAY | HIGH | 16
```

## Page: Encounter worklist for care management
