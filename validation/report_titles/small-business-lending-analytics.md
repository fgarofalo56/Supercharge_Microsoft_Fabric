# Report titles: Small Business Lending Analytics

Checked on 2026-12-16 against the deployed semantic model (`small-business-lending-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Small business lending by program, state and sector

### Headline measures

```dax
EVALUATE ROW("Total Loans", [Total Loans], "Total Loan Amount", [Total Loan Amount], "Jobs Retained", [Jobs Retained], "Default Rate", [Default Rate])
```

```text
4000 | 3.246e+09 | 157958 | 0.0635
```

### Loan amount by program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[program_type], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
7A | 1.463e+09
PPP | 1.212e+09
504 | 5.71e+08
```

### Loan amount by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
CA | 3.23e+08
TX | 2.414e+08
NY | 2.212e+08
FL | 1.854e+08
NJ | 1.332e+08
NC | 1.246e+08
OH | 1.185e+08
IL | 1.181e+08
GA | 1.15e+08
PA | 1.145e+08
WA | 8.398e+07
AZ | 8.389e+07
MI | 8.222e+07
VA | 8.003e+07
... 53 rows, last: WY | 8.452e+05
```

### Loan amount by NAICS sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
71 | 3.587e+08
54 | 3.453e+08
72 | 3.405e+08
81 | 3.211e+08
62 | 3.107e+08
23 | 2.968e+08
44 | 2.787e+08
56 | 1.905e+08
61 | 1.858e+08
33 | 1.601e+08
45 | 1.595e+08
52 | 1.577e+08
53 | 1.41e+08
```

### Loans originated by lender

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_name], "Loans Originated", [Loans Originated]) ORDER BY [Loans Originated] DESC
```

```text
Halvorne National Bank | 473
Brightmere Bank, National Association | 437
Castlewick Bank, National Association | 400
Pellbrook Bank, National Association | 329
Orrinvale National Bank | 264
Tarrowgate Bank | 245
Larkhollow Bank | 201
Wexmoor Bank, National Association | 184
Ardenholt National Bank | 174
Ashcombe Vale Bank, National Association | 174
Ferrowick National Bank | 155
Quillstone Bank, National Association | 146
Thornquay Savings Bank, FSB | 134
Fennimarsh Small Business Finance, LLC | 130
... 20 rows, last: Rivenmoor Lending, LLC | 41
```

## Page: What separates lower-risk from higher-risk lending

### What influences the risk tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_sba_loan_portfolio'[risk_tier]), "n", CALCULATE(COUNTROWS('gold_sba_loan_portfolio'))) ORDER BY [n] DESC
```

```text
LOW | 1083
CRITICAL | 120
HIGH | 72
MODERATE | 26
```

### Loan amount vs default rate by sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], "x", [Total Loan Amount], "y", [Default Rate]) ORDER BY [y] DESC
```

```text
53 | 1.41e+08 | 0.08134
52 | 1.577e+08 | 0.07979
71 | 3.587e+08 | 0.07617
62 | 3.107e+08 | 0.07268
45 | 1.595e+08 | 0.06977
56 | 1.905e+08 | 0.06849
23 | 2.968e+08 | 0.06596
81 | 3.211e+08 | 0.06332
54 | 3.453e+08 | 0.05701
33 | 1.601e+08 | 0.05699
61 | 1.858e+08 | 0.05508
44 | 2.787e+08 | 0.04645
72 | 3.405e+08 | 0.04627
```

### Default rates differ by loan program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], 'gold_sba_loan_portfolio'[program_type], "Default Rate", [Default Rate])
```

```text
23 | 7A | 0.09924
81 | 7A | 0.05036
72 | 7A | 0.02273
71 | 7A | 0.1233
62 | 7A | 0.08451
61 | 7A | 0.07143
56 | 7A | 0.08955
54 | 7A | 0.0604
53 | 7A | 0.06579
52 | 7A | 0.07246
45 | 7A | 0.07692
44 | 7A | 0.04615
33 | 7A | 0.05263
23 | 504 | 0.08333
... 39 rows, last: 33 | PPP | 0.0396
```

## Page: Lender portfolio quality

### Loans vs default rate by lender

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_name], "x", [Loans Originated], "y", [Lender Default Rate]) ORDER BY [y] DESC
```

```text
Osterlyn Bank | 62 | 0.129
Wexmoor Bank, National Association | 184 | 0.1141
Orrinvale National Bank | 264 | 0.09091
Larkhollow Bank | 201 | 0.0796
Merrowfield Bank | 102 | 0.07843
Kestrelmoor Small Business Finance, LLC | 114 | 0.07018
Castlewick Bank, National Association | 400 | 0.07
Brightmere Bank, National Association | 437 | 0.06178
Fennimarsh Small Business Finance, LLC | 130 | 0.06154
Pellbrook Bank, National Association | 329 | 0.06079
Ferrowick National Bank | 155 | 0.05806
Ashcombe Vale Bank, National Association | 174 | 0.05747
First National Bank of Varrowton | 122 | 0.05738
Halvorne National Bank | 473 | 0.05708
... 20 rows, last: Rivenmoor Lending, LLC | 41 | 0.02439
```

### Most lenders are STANDARD

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_tier], "Lenders", [Lenders]) ORDER BY [Lenders] DESC
```

```text
STANDARD | 14
PREFERRED | 4
WATCH | 2
```

### Loans by lender tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_tier], "Loans Originated", [Loans Originated]) ORDER BY [Loans Originated] DESC
```

```text
STANDARD | 3055
PREFERRED | 699
WATCH | 246
```

## Page: Lender review worklist
