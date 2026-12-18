# Report titles: Insurance Claims Analytics

Checked on 2026-12-18 against the deployed semantic model (`insurance-claims-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Commercial lines carry the largest incurred losses

### Headline measures

```dax
EVALUATE ROW("Incurred Losses", [Incurred Losses], "Paid Losses", [Paid Losses], "Claim Count", [Claim Count], "Paid Ratio", [Paid Ratio])
```

```text
7.009e+08 | 3.118e+08 | 5000 | 0.4448
```

### Average claim severity by accident quarter

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[accident_quarter_start], "Avg Claim Severity", [Avg Claim Severity]) ORDER BY 'gold_insurance_loss_ratios'[accident_quarter_start]
```

```text
2024-07-01T00:00:00 | 1.416e+05
2024-10-01T00:00:00 | 1.531e+05
2025-01-01T00:00:00 | 1.498e+05
2025-04-01T00:00:00 | 1.285e+05
2025-07-01T00:00:00 | 1.339e+05
2025-10-01T00:00:00 | 1.23e+05
2026-01-01T00:00:00 | 1.548e+05
2026-04-01T00:00:00 | 1.32e+05
2026-07-01T00:00:00 | 1.414e+05
2026-10-01T00:00:00 | 1.442e+05
```

### Losses by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[line_of_business], "Incurred Losses", [Incurred Losses], "Paid Losses", [Paid Losses]) ORDER BY [Incurred Losses] DESC
```

```text
commercial | 3.423e+08 | 1.522e+08
home | 2.009e+08 | 8.975e+07
auto | 9.593e+07 | 4.224e+07
workers_comp | 6.175e+07 | 2.761e+07
```

### Incurred losses by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[state], "v", [Incurred Losses]) ORDER BY [v] DESC
```

```text
PA | 3.881e+07
TX | 3.611e+07
NJ | 3.473e+07
MN | 3.023e+07
MI | 2.845e+07
CT | 2.786e+07
WA | 2.77e+07
OH | 2.737e+07
NY | 2.707e+07
LA | 2.55e+07
MO | 2.495e+07
UT | 2.479e+07
SC | 2.401e+07
IN | 2.321e+07
... 30 rows, last: WI | 1.363e+07
```

### Paid ratio by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[line_of_business], "Paid Ratio", [Paid Ratio]) ORDER BY [Paid Ratio] DESC
```

```text
workers_comp | 0.4471
home | 0.4468
commercial | 0.4445
auto | 0.4403
```

### Commercial has the highest severity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[line_of_business], "Avg Claim Severity", [Avg Claim Severity]) ORDER BY [Avg Claim Severity] DESC
```

```text
commercial | 3.199e+05
home | 1.637e+05
workers_comp | 8.041e+04
auto | 4.958e+04
```

## Page: Commercial claims carry the highest average fraud score

### Losses by state and line

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_loss_ratios'[state], 'gold_insurance_loss_ratios'[line_of_business], "Incurred Losses", [Incurred Losses])
```

```text
CT | auto | 4.368e+06
CT | home | 3.887e+06
CT | workers_comp | 1.655e+06
CT | commercial | 1.795e+07
CO | auto | 3.829e+06
CO | home | 4.288e+06
CO | workers_comp | 1.672e+06
CO | commercial | 7.949e+06
CA | auto | 2.662e+06
CA | home | 5.48e+06
CA | workers_comp | 1.422e+06
CA | commercial | 6.516e+06
AZ | auto | 5.01e+06
AZ | home | 4.909e+06
... 120 rows, last: SC | commercial | 1.381e+07
```

### Commercial has the top fraud score

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_fraud_scores'[line_of_business], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
commercial | 31.5
home | 28.48
workers_comp | 20.13
auto | 13.52
```

### Fraud score by loss type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_fraud_scores'[loss_type], "Avg Fraud Score", [Avg Fraud Score]) ORDER BY [Avg Fraud Score] DESC
```

```text
cyber | 32.27
business_interruption | 31.96
professional_liability | 31.44
general_liability | 31.16
product_liability | 30.75
fire | 29.07
theft | 28.67
liability | 28.61
other_structural | 28.25
wind_hail | 28.24
water_damage | 28.02
slip_fall | 21.75
fracture | 21.38
strain_sprain | 20.45
... 23 rows, last: collision | 12.67
```

## Page: Closure rate and report lag are similar across lines of business

### Closure rate by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_kpis'[line_of_business], "Closure Rate", [Closure Rate]) ORDER BY [Closure Rate] DESC
```

```text
workers_comp | 0.4167
home | 0.4042
auto | 0.3959
commercial | 0.3832
```

### Average report lag by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_kpis'[line_of_business], "Avg Report Lag Days", [Avg Report Lag Days]) ORDER BY [Avg Report Lag Days] DESC
```

```text
workers_comp | 7.891
commercial | 7.575
home | 7.38
auto | 7.35
```

### Closure rate and report lag by line of business

```dax
EVALUATE SUMMARIZECOLUMNS('gold_insurance_kpis'[line_of_business], "Closure Rate", [Closure Rate], "Avg Report Lag Days", [Avg Report Lag Days])
```

```text
auto | 0.3959 | 7.35
home | 0.4042 | 7.38
workers_comp | 0.4167 | 7.891
commercial | 0.3832 | 7.575
```

## Page: Claim review worklist
