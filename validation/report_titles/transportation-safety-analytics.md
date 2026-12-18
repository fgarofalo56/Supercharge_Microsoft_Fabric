# Report titles: Transportation Safety Analytics

Checked on 2026-12-17 against the deployed semantic model (`transportation-safety-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Flight operations and airport traffic at a glance

### Headline measures

```dax
EVALUATE ROW("Total Flights", [Total Flights], "On-Time Rate", [On-Time Rate], "Cancelled Flights", [Cancelled Flights], "Total Safety Incidents", [Total Safety Incidents])
```

```text
5000 | 0.7352 | 276 | 500
```

### Flights by month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[report_period], "Total Flights", [Total Flights]) ORDER BY 'gold_dot_carrier_performance'[report_period]
```

```text
2025-11 | 400
2025-12 | 394
2026-01 | 407
2026-02 | 363
2026-03 | 376
2026-04 | 396
2026-05 | 429
2026-06 | 337
2026-07 | 355
2026-08 | 418
2026-09 | 376
2026-10 | 369
2026-11 | 380
```

### On-time rate by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "On-Time Rate", [On-Time Rate]) ORDER BY [On-Time Rate] DESC
```

```text
Solvanta Airlines | 0.7946
Mesquora Airlines | 0.7935
Larkwing Air | 0.7862
Stratovale Airlines | 0.7778
Tallowick Airlines | 0.7609
Tidecrest Airlines | 0.7597
Cirravelle Airways | 0.757
Brightvane Airlines | 0.7473
Pinevault Airlines | 0.7393
Kestrelane Airways | 0.7365
Quillwing Airlines | 0.7347
Corvantis Airlines | 0.734
Borealind Airlines | 0.7331
Norvane Air Lines | 0.7324
... 20 rows, last: Zephyrine Airways | 0.6953
```

### Passengers by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[state_code], FILTER(VALUES('gold_dot_airport_metrics'[state_code]), 'gold_dot_airport_metrics'[state_code] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Airport Passengers", [Airport Passengers]) ORDER BY [Airport Passengers] DESC
```

```text
TX | 1955018
FL | 1828911
CA | 1442668
MT | 1245775
AL | 1136181
WA | 1032533
MN | 1012147
MO | 928665
TN | 921814
NV | 920416
GA | 902873
NY | 902520
MI | 871204
MD | 853439
... 25 rows, last: DC | 621818
```

### Passengers in territories

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[state_code], FILTER(VALUES('gold_dot_airport_metrics'[state_code]), NOT 'gold_dot_airport_metrics'[state_code] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Airport Passengers", [Airport Passengers]) ORDER BY [Airport Passengers] DESC
```

```text
GU | 929116
PR | 509523
```

## Page: What shapes carrier performance

### Flights by performance tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[performance_tier], "Total Flights", [Total Flights]) ORDER BY [Total Flights] DESC
```

```text
FAIR | 2003
GOOD | 1581
POOR | 827
EXCELLENT | 589
```

### Flights, cancellations and on-time rate by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "Total Flights", [Total Flights], "Cancelled Flights", [Cancelled Flights], "On-Time Rate", [On-Time Rate])
```

```text
Kestrelane Airways | 148 | 8 | 0.7365
Brightvane Airlines | 91 | 6 | 0.7473
Corvantis Airlines | 594 | 37 | 0.734
Borealind Airlines | 266 | 10 | 0.7331
Zephyrine Airways | 338 | 21 | 0.6953
Tallowick Airlines | 46 | 3 | 0.7609
Stratovale Airlines | 198 | 12 | 0.7778
Pinevault Airlines | 211 | 8 | 0.7393
Mesquora Airlines | 92 | 5 | 0.7935
Wrenfield Air | 161 | 7 | 0.7143
Halcyra Airlines | 644 | 32 | 0.7283
Dovermere Air | 134 | 3 | 0.709
Solvanta Airlines | 258 | 13 | 0.7946
Fernhollow Air | 93 | 4 | 0.7204
... 20 rows, last: Quillwing Airlines | 98 | 8 | 0.7347
```

## Page: Safety incidents by FAA region and airport size

### Headline measures

```dax
EVALUATE ROW("Total Safety Incidents", [Total Safety Incidents], "Critical Incidents", [Critical Incidents], "Serious Incidents", [Serious Incidents], "Bird Strikes", [Bird Strikes])
```

```text
500 | 27 | 61 | 147
```

### Safety incidents by FAA region

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[faa_region], "Airport Safety Incidents", [Airport Safety Incidents]) ORDER BY [Airport Safety Incidents] DESC
```

```text
ASO | 105
AEA | 102
AWP | 95
ANM | 66
ASW | 49
AGL | 45
ANE | 20
ACE | 18
```

### Incidents and bird strikes by size

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[airport_size_tier], "Airport Safety Incidents", [Airport Safety Incidents], "Airport Bird Strikes", [Airport Bird Strikes]) ORDER BY [Airport Safety Incidents] DESC
```

```text
LARGE_HUB | 341 | 105
MEDIUM_HUB | 159 | 42
```

### Safety incidents by FAA region and airport size

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[faa_region], 'gold_dot_airport_metrics'[airport_size_tier], "Airport Safety Incidents", [Airport Safety Incidents])
```

```text
AEA | MEDIUM_HUB | 34
ACE | MEDIUM_HUB | 18
ANM | MEDIUM_HUB | 37
AWP | MEDIUM_HUB | 24
ASW | MEDIUM_HUB | 16
ASO | MEDIUM_HUB | 30
AEA | LARGE_HUB | 68
AGL | LARGE_HUB | 45
ANM | LARGE_HUB | 29
ANE | LARGE_HUB | 20
AWP | LARGE_HUB | 71
ASW | LARGE_HUB | 33
ASO | LARGE_HUB | 75
```

## Page: Airport safety worklist
