# Report titles: Transportation Safety Analytics

Checked on 2026-12-16 against the deployed semantic model (`transportation-safety-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Flight operations and airport traffic at a glance

### Headline measures

```dax
EVALUATE ROW("Total Flights", [Total Flights], "On-Time Rate", [On-Time Rate], "Cancelled Flights", [Cancelled Flights], "Total Safety Incidents", [Total Safety Incidents])
```

```text
5000 | 0.7362 | 271 | 500
```

### Passengers by FAA region

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[faa_region], "Airport Passengers", [Airport Passengers]) ORDER BY [Airport Passengers] DESC
```

```text
ASO | 5432251
AEA | 4699542
AWP | 4389535
ANM | 3462109
AGL | 2504554
ASW | 2419818
ANE | 900387
ACE | 881096
```

### On-time rate by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "On-Time Rate", [On-Time Rate]) ORDER BY [On-Time Rate] DESC
```

```text
Cirravelle Airways | 0.7822
Solvanta Airlines | 0.7774
Stratovale Airlines | 0.7723
Mesquora Airlines | 0.7684
Norvane Air Lines | 0.7434
Fernhollow Air | 0.7426
Altamere Airlines | 0.739
Brightvane Airlines | 0.7368
Quillwing Airlines | 0.7363
Borealind Airlines | 0.7352
Halcyra Airlines | 0.7309
Kestrelane Airways | 0.7292
Pinevault Airlines | 0.7291
Corvantis Airlines | 0.7239
... 20 rows, last: Wrenfield Air | 0.7056
```

### Passengers by airport

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[airport_name], "Airport Passengers", [Airport Passengers]) ORDER BY [Airport Passengers] DESC
```

```text
Yarrowgate Intl | 1019185
Kestrel Bay Intl | 991891
Dunmarrow Intl | 985123
Wexcombe Intl | 937378
Ravensmoor Intl | 900387
Lundfallow Intl | 895919
Oxenvale Intl | 892249
Juniper Reach Intl | 881096
Brackfenby Intl | 871078
Jorvale Intl | 866834
Kelsington Intl | 865788
Pellinore Intl | 849061
Selwick Intl | 839671
Quillhaven Intl | 830121
... 30 rows, last: Alderwyck Intl | 612596
```

### Cancelled flights by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "Cancelled Flights", [Cancelled Flights]) ORDER BY [Cancelled Flights] DESC
```

```text
Norvane Air Lines | 45
Altamere Airlines | 38
Corvantis Airlines | 37
Halcyra Airlines | 29
Zephyrine Airways | 20
Stratovale Airlines | 13
Solvanta Airlines | 12
Wrenfield Air | 10
Pinevault Airlines | 9
Tidecrest Airlines | 9
Borealind Airlines | 7
Larkwing Air | 7
Kestrelane Airways | 6
Mesquora Airlines | 6
... 20 rows, last: Cirravelle Airways | 3
```

## Page: What shapes carrier performance

### What influences the carrier performance tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_dot_carrier_performance'[performance_tier]), "n", CALCULATE(COUNTROWS('gold_dot_carrier_performance'))) ORDER BY [n] DESC
```

```text
FAIR | 20
GOOD | 18
POOR | 2
```

### Flights, cancellations and on-time rate by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "Total Flights", [Total Flights], "Cancelled Flights", [Cancelled Flights], "On-Time Rate", [On-Time Rate])
```

```text
Kestrelane Airways | 144 | 6 | 0.7292
Brightvane Airlines | 95 | 4 | 0.7368
Corvantis Airlines | 594 | 37 | 0.7239
Borealind Airlines | 253 | 7 | 0.7352
Zephyrine Airways | 330 | 20 | 0.7182
Tallowick Airlines | 49 | 3 | 0.7143
Stratovale Airlines | 202 | 13 | 0.7723
Pinevault Airlines | 203 | 9 | 0.7291
Mesquora Airlines | 95 | 6 | 0.7684
Wrenfield Air | 180 | 10 | 0.7056
Halcyra Airlines | 654 | 29 | 0.7309
Dovermere Air | 111 | 4 | 0.7207
Solvanta Airlines | 274 | 12 | 0.7774
Fernhollow Air | 101 | 4 | 0.7426
... 20 rows, last: Quillwing Airlines | 91 | 5 | 0.7363
```

## Page: Safety incidents by FAA region and airport size

### Headline measures

```dax
EVALUATE ROW("Total Safety Incidents", [Total Safety Incidents], "Critical Incidents", [Critical Incidents], "Serious Incidents", [Serious Incidents], "Bird Strikes", [Bird Strikes])
```

```text
500 | 27 | 60 | 151
```

### Safety incidents by FAA region

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[faa_region], "Airport Safety Incidents", [Airport Safety Incidents]) ORDER BY [Airport Safety Incidents] DESC
```

```text
ASO | 112
AEA | 103
AWP | 88
ANM | 63
ASW | 47
AGL | 43
ACE | 22
ANE | 22
```

### Incidents and bird strikes by size

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[airport_size_tier], "Airport Safety Incidents", [Airport Safety Incidents], "Airport Bird Strikes", [Airport Bird Strikes]) ORDER BY [Airport Safety Incidents] DESC
```

```text
LARGE_HUB | 347 | 110
MEDIUM_HUB | 153 | 41
```

### Safety incidents by FAA region and airport size

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[faa_region], 'gold_dot_airport_metrics'[airport_size_tier], "Airport Safety Incidents", [Airport Safety Incidents])
```

```text
AEA | MEDIUM_HUB | 37
ACE | MEDIUM_HUB | 22
ANM | MEDIUM_HUB | 33
AWP | MEDIUM_HUB | 19
ASW | MEDIUM_HUB | 12
ASO | MEDIUM_HUB | 30
AEA | LARGE_HUB | 66
AGL | LARGE_HUB | 43
ANM | LARGE_HUB | 30
ANE | LARGE_HUB | 22
AWP | LARGE_HUB | 69
ASW | LARGE_HUB | 35
ASO | LARGE_HUB | 82
```

## Page: Airport safety worklist
