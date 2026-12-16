# Report titles: Insurance Claims Analytics

Checked on 2026-12-16 against the deployed semantic model (`insurance-claims-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Commercial lines carry the largest incurred losses

### Headline measures

```dax
EVALUATE ROW("Incurred Losses", [Incurred Losses], "Paid Losses", [Paid Losses], "Claim Count", [Claim Count], "Paid Ratio", [Paid Ratio])
```

```text
6.585e+08 | 2.974e+08 | 5000 | 0.4516
```

### Losses by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[line_of_business], "Incurred Losses", [Incurred Losses], "Paid Losses", [Paid Losses]) ORDER BY [Incurred Losses] DESC
```

```text
commercial | 2.947e+08 | 1.36e+08
home | 1.893e+08 | 8.347e+07
auto | 1.029e+08 | 4.567e+07
workers_comp | 7.169e+07 | 3.225e+07
```

### Incurred losses by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[state], "v", [Incurred Losses]) ORDER BY [v] DESC
```

```text
PA | 3.47e+07
GA | 3.433e+07
IN | 2.905e+07
NY | 2.823e+07
TX | 2.741e+07
AL | 2.549e+07
UT | 2.456e+07
MI | 2.418e+07
MD | 2.386e+07
SC | 2.366e+07
NJ | 2.32e+07
OH | 2.311e+07
VA | 2.277e+07
CA | 2.241e+07
... 30 rows, last: NC | 1.176e+07
```

### Paid ratio by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[line_of_business], "Paid Ratio", [Paid Ratio]) ORDER BY [Paid Ratio] DESC
```

```text
commercial | 0.4616
workers_comp | 0.4499
auto | 0.4439
home | 0.441
```

### Commercial has the highest severity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[line_of_business], "Avg Claim Severity", [Avg Claim Severity]) ORDER BY [Avg Claim Severity] DESC
```

```text
commercial | 3.318e+05
home | 1.615e+05
workers_comp | 8.414e+04
auto | 4.928e+04
```

## Page: Commercial claims carry the highest average fraud score

### What influences the fraud flag

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_insurance_fraud_scores'[fraud_flag]), "n", CALCULATE(COUNTROWS('gold_insurance_fraud_scores'))) ORDER BY [n] DESC
```

```text
False | 4896
True | 104
```

### Losses by state and line

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[state], 'gold_insurance_loss_ratios'[line_of_business], "Incurred Losses", [Incurred Losses])
```

```text
CT | auto | 3.445e+06
CT | home | 7.062e+06
CT | workers_comp | 3.212e+06
CT | commercial | 7.455e+06
CO | auto | 3.055e+06
CO | home | 5.491e+06
CO | workers_comp | 1.856e+06
CO | commercial | 2.986e+06
CA | auto | 3.477e+06
CA | home | 1.248e+07
CA | workers_comp | 2.846e+06
CA | commercial | 3.607e+06
AZ | auto | 3.106e+06
AZ | home | 3.99e+06
... 120 rows, last: SC | commercial | 1.164e+07
```

### Commercial has the top fraud score

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_fraud_scores'[line_of_business], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
commercial | 31.33
home | 28.6
workers_comp | 21.58
auto | 13.23
```

### Fraud score by loss type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_fraud_scores'[loss_type], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
business_interruption | 31.84
product_liability | 31.7
cyber | 31.23
general_liability | 31.13
professional_liability | 30.3
fire | 29.63
other_structural | 29.53
wind_hail | 29
water_damage | 28.17
theft | 27.91
liability | 27.25
fracture | 22.5
laceration | 22.45
repetitive_stress | 22.22
... 23 rows, last: comprehensive | 12.05
```

## Page: Closure rate and report lag are similar across lines of business

### Closure rate by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_kpis'[line_of_business], "Closure Rate", [Closure Rate]) ORDER BY [Closure Rate] DESC
```

```text
home | 0.4189
auto | 0.4133
workers_comp | 0.4038
commercial | 0.384
```

### Average report lag by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_kpis'[line_of_business], "Avg Report Lag Days", [Avg Report Lag Days]) ORDER BY [Avg Report Lag Days] DESC
```

```text
auto | 7.562
workers_comp | 7.491
home | 7.425
commercial | 7.193
```

### Closure rate and report lag by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_kpis'[line_of_business], "Closure Rate", [Closure Rate], "Avg Report Lag Days", [Avg Report Lag Days])
```

```text
auto | 0.4133 | 7.562
home | 0.4189 | 7.425
workers_comp | 0.4038 | 7.491
commercial | 0.384 | 7.193
```

## Page: Claim review worklist
