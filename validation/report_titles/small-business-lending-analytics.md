# Report titles: Small Business Lending Analytics

Checked on 2026-12-17 against the deployed semantic model (`small-business-lending-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Small business lending by program, state and sector

### Headline measures

```dax
EVALUATE ROW("Total Loans", [Total Loans], "Total Loan Amount", [Total Loan Amount], "Jobs Retained", [Jobs Retained], "Default Rate", [Default Rate])
```

```text
10000 | 8.004e+09 | 395219 | 0.0659
```

### Loan amount by program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[program_type], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
7A | 3.37e+09
PPP | 3.082e+09
504 | 1.552e+09
```

### Loan amount by approval year (latest year to date)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[approval_year], "Total Loan Amount", [Total Loan Amount]) ORDER BY 'gold_sba_loan_portfolio'[approval_year]
```

```text
2023 | 2.075e+09
2024 | 2.019e+09
2025 | 2.043e+09
2026 | 1.866e+09
```

### Loan amount by NAICS sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
54 | 8.971e+08
62 | 8.535e+08
44 | 8.191e+08
81 | 8.021e+08
23 | 7.944e+08
72 | 7.712e+08
71 | 7.512e+08
52 | 4.577e+08
61 | 4.344e+08
56 | 4.047e+08
33 | 3.676e+08
45 | 3.427e+08
53 | 3.079e+08
```

### Loans originated by lender

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_name], "Loans Originated", [Loans Originated]) ORDER BY [Loans Originated] DESC
```

```text
Halvorne National Bank | 1155
Brightmere Bank, National Association | 1095
Castlewick Bank, National Association | 1061
Orrinvale National Bank | 698
Pellbrook Bank, National Association | 685
Tarrowgate Bank | 637
Wexmoor Bank, National Association | 523
Larkhollow Bank | 485
Ardenholt National Bank | 406
Ashcombe Vale Bank, National Association | 404
Quillstone Bank, National Association | 393
Ferrowick National Bank | 382
Thornquay Savings Bank, FSB | 318
Bramblegate Banking Company | 317
... 20 rows, last: Rivenmoor Lending, LLC | 92
```

## Page: Where the lending goes

### Loan amount by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], FILTER(VALUES('gold_sba_loan_portfolio'[state]), 'gold_sba_loan_portfolio'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
CA | 8.44e+08
TX | 5.63e+08
FL | 5.375e+08
NY | 5.135e+08
IL | 3.157e+08
PA | 2.969e+08
GA | 2.866e+08
NJ | 2.678e+08
OH | 2.444e+08
VA | 2.168e+08
NC | 2.134e+08
AZ | 2.009e+08
WA | 1.99e+08
MI | 1.911e+08
... 51 rows, last: SD | 1.643e+07
```

### Territories and other codes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], FILTER(VALUES('gold_sba_loan_portfolio'[state]), NOT 'gold_sba_loan_portfolio'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
PR | 6.338e+07
GU | 1.004e+07
```

### Top 10 states by loan amount

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[state], "Total Loan Amount", [Total Loan Amount]) ORDER BY [Total Loan Amount] DESC
```

```text
CA | 8.44e+08
TX | 5.63e+08
FL | 5.375e+08
NY | 5.135e+08
IL | 3.157e+08
PA | 2.969e+08
GA | 2.866e+08
NJ | 2.678e+08
OH | 2.444e+08
VA | 2.168e+08
NC | 2.134e+08
AZ | 2.009e+08
WA | 1.99e+08
MI | 1.911e+08
... 53 rows, last: GU | 1.004e+07
```

## Page: What separates lower-risk from higher-risk lending

### What influences the risk tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_sba_loan_portfolio'[risk_tier]), "n", CALCULATE(COUNTROWS('gold_sba_loan_portfolio'))) ORDER BY [n] DESC
```

```text
LOW | 3688
CRITICAL | 394
HIGH | 126
MODERATE | 67
```

### Loan amount vs default rate by sector

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], "x", [Total Loan Amount], "y", [Default Rate]) ORDER BY [y] DESC
```

```text
54 | 8.971e+08 | 0.07493
23 | 7.944e+08 | 0.07379
71 | 7.512e+08 | 0.07215
33 | 3.676e+08 | 0.07075
62 | 8.535e+08 | 0.06942
53 | 3.079e+08 | 0.06843
45 | 3.427e+08 | 0.06263
81 | 8.021e+08 | 0.0622
44 | 8.191e+08 | 0.06139
52 | 4.577e+08 | 0.06135
56 | 4.047e+08 | 0.05943
72 | 7.712e+08 | 0.05697
61 | 4.344e+08 | 0.05198
```

### Default rates differ by loan program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_loan_portfolio'[naics_sector], 'gold_sba_loan_portfolio'[program_type], "Default Rate", [Default Rate])
```

```text
23 | 7A | 0.09742
81 | 7A | 0.07714
72 | 7A | 0.06548
71 | 7A | 0.07524
62 | 7A | 0.0843
61 | 7A | 0.06704
56 | 7A | 0.04762
54 | 7A | 0.0989
53 | 7A | 0.08805
52 | 7A | 0.08
45 | 7A | 0.08718
44 | 7A | 0.06377
33 | 7A | 0.0625
23 | 504 | 0.125
... 39 rows, last: 33 | PPP | 0.07491
```

## Page: Lender portfolio quality

### Loans vs default rate by lender

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_name], "x", [Loans Originated], "y", [Lender Default Rate]) ORDER BY [y] DESC
```

```text
Fennimarsh Small Business Finance, LLC | 280 | 0.075
Kestrelmoor Small Business Finance, LLC | 294 | 0.07483
Halvorne National Bank | 1155 | 0.07273
Castlewick Bank, National Association | 1061 | 0.07257
Quillstone Bank, National Association | 393 | 0.07125
Orrinvale National Bank | 698 | 0.06877
Ferrowick National Bank | 382 | 0.06806
Larkhollow Bank | 485 | 0.06804
Wexmoor Bank, National Association | 523 | 0.06692
Ashcombe Vale Bank, National Association | 404 | 0.06683
Merrowfield Bank | 300 | 0.06667
Bramblegate Banking Company | 317 | 0.06625
Pellbrook Bank, National Association | 685 | 0.06423
Ardenholt National Bank | 406 | 0.06158
... 20 rows, last: Rivenmoor Lending, LLC | 92 | 0.04348
```

### Most lenders are STANDARD

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_tier], "Lenders", [Lenders]) ORDER BY [Lenders] DESC
```

```text
STANDARD | 20
```

### Loans by lender tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_sba_lender_scorecard'[lender_tier], "Loans Originated", [Loans Originated]) ORDER BY [Loans Originated] DESC
```

```text
STANDARD | 10000
```

## Page: Lender review worklist
