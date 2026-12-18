# Report titles: Small Business Lending Analytics

Checked on 2026-12-18 against the deployed semantic model (`small-business-lending-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Small business lending by program, state and sector

### Headline measures

```dax
EVALUATE ROW("Total Loans", [Total Loans], "Total Loan Amount", [Total Loan Amount], "Jobs Retained", [Jobs Retained], "Default Rate", [Default Rate])
```

```text
10000 | 7.879e+09 | 389192 | 0.0615
```

### Loan amount by program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[program_type], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
7A | 3.427e+09
PPP | 2.991e+09
504 | 1.461e+09
```

### Loan amount by approval year (latest year to date)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[approval_year], "Total Loan Amount", [Total Loan Amount]) ORDER BY 'gold_sba_loan_portfolio'[approval_year]
```

```text
2023 | 1.939e+09
2024 | 2.039e+09
2025 | 2.013e+09
2026 | 1.887e+09
```

### Loan amount by NAICS sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
54 | 9.06e+08
72 | 8.502e+08
81 | 8.249e+08
62 | 7.986e+08
44 | 7.148e+08
23 | 7.131e+08
71 | 7.119e+08
61 | 4.273e+08
56 | 4.135e+08
33 | 4.133e+08
52 | 3.904e+08
45 | 3.636e+08
53 | 3.508e+08
```

### Loans originated by lender

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_name], "Loans Originated", [Loans Originated]) ORDER BY [Loans Originated] DESC
```

```text
Halvorne National Bank | 1186
Brightmere Bank, National Association | 1118
Castlewick Bank, National Association | 965
Pellbrook Bank, National Association | 716
Orrinvale National Bank | 691
Tarrowgate Bank | 598
Wexmoor Bank, National Association | 533
Larkhollow Bank | 496
Quillstone Bank, National Association | 398
Ardenholt National Bank | 385
Ferrowick National Bank | 383
Ashcombe Vale Bank, National Association | 365
Fennimarsh Small Business Finance, LLC | 331
First National Bank of Varrowton | 321
... 20 rows, last: Rivenmoor Lending, LLC | 102
```

## Page: Where the lending goes

### Loan amount by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], FILTER(VALUES('gold_sba_loan_portfolio'[state]), 'gold_sba_loan_portfolio'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
CA | 8.996e+08
NY | 4.896e+08
TX | 4.518e+08
FL | 4.281e+08
PA | 3.204e+08
GA | 3.192e+08
IL | 3.125e+08
NJ | 2.468e+08
NC | 2.442e+08
VA | 2.415e+08
OH | 2.265e+08
MI | 2.208e+08
MD | 1.952e+08
WA | 1.9e+08
... 51 rows, last: WY | 9.348e+06
```

### Territories and other codes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], FILTER(VALUES('gold_sba_loan_portfolio'[state]), NOT 'gold_sba_loan_portfolio'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
PR | 4.263e+07
GU | 5.722e+06
```

### Top 10 states by loan amount

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
CA | 8.996e+08
NY | 4.896e+08
TX | 4.518e+08
FL | 4.281e+08
PA | 3.204e+08
GA | 3.192e+08
IL | 3.125e+08
NJ | 2.468e+08
NC | 2.442e+08
VA | 2.415e+08
OH | 2.265e+08
MI | 2.208e+08
MD | 1.952e+08
WA | 1.9e+08
... 53 rows, last: GU | 5.722e+06
```

## Page: What separates lower-risk from higher-risk lending

### What influences the risk tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_sba_loan_portfolio'[risk_tier]), "n", CALCULATE(COUNTROWS('gold_sba_loan_portfolio'))) ORDER BY [n] DESC
```

```text
LOW | 3731
CRITICAL | 373
HIGH | 127
MODERATE | 56
```

### Loan amount vs default rate by sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], "x", [Total Loan Amount], "y", [Default Rate]) ORDER BY [y] DESC
```

```text
71 | 7.119e+08 | 0.06816
53 | 3.508e+08 | 0.06667
61 | 4.273e+08 | 0.06653
56 | 4.135e+08 | 0.06606
44 | 7.148e+08 | 0.06439
33 | 4.133e+08 | 0.06403
54 | 9.06e+08 | 0.06322
23 | 7.131e+08 | 0.06257
62 | 7.986e+08 | 0.0625
45 | 3.636e+08 | 0.06092
81 | 8.249e+08 | 0.06089
72 | 8.502e+08 | 0.05019
52 | 3.904e+08 | 0.04234
```

### Default rates differ by loan program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], 'gold_sba_loan_portfolio'[program_type], "Default Rate", [Default Rate])
```

```text
23 | 7A | 0.08084
81 | 7A | 0.06918
72 | 7A | 0.07388
71 | 7A | 0.07975
62 | 7A | 0.08815
61 | 7A | 0.08025
56 | 7A | 0.07143
54 | 7A | 0.08078
53 | 7A | 0.09195
52 | 7A | 0.05556
45 | 7A | 0.07831
44 | 7A | 0.08033
33 | 7A | 0.06218
23 | 504 | 0.07792
... 39 rows, last: 33 | PPP | 0.04981
```

## Page: Lender portfolio quality

### Loans vs default rate by lender

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_name], "x", [Loans Originated], "y", [Lender Default Rate]) ORDER BY [y] DESC
```

```text
Kestrelmoor Small Business Finance, LLC | 280 | 0.1321
Larkhollow Bank | 496 | 0.131
Rivenmoor Lending, LLC | 102 | 0.1176
Brightmere Bank, National Association | 1118 | 0.07961
Pellbrook Bank, National Association | 716 | 0.07682
Osterlyn Bank | 212 | 0.07547
Quillstone Bank, National Association | 398 | 0.06533
Halvorne National Bank | 1186 | 0.06408
Bramblegate Banking Company | 299 | 0.06355
Thornquay Savings Bank, FSB | 319 | 0.05956
Fennimarsh Small Business Finance, LLC | 331 | 0.0574
Orrinvale National Bank | 691 | 0.05499
Ashcombe Vale Bank, National Association | 365 | 0.05205
Ardenholt National Bank | 385 | 0.04935
... 20 rows, last: Tarrowgate Bank | 598 | 0.02007
```

### Half the lenders are STANDARD

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_tier], "Lenders", [Lenders]) ORDER BY [Lenders] DESC
```

```text
STANDARD | 10
PREFERRED | 7
WATCH | 3
```

### Loans by lender tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_tier], "Loans Originated", [Loans Originated]) ORDER BY [Loans Originated] DESC
```

```text
STANDARD | 5635
PREFERRED | 3487
WATCH | 878
```

## Page: Lender review worklist
