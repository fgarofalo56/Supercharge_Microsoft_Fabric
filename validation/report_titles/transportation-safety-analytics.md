# Report titles: Transportation Safety Analytics

Checked on 2026-12-15 against the deployed semantic model (`transportation-safety-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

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
Breeze Airways | 0.7822
Spirit Airlines | 0.7774
SkyWest Airlines | 0.7723
Mesa Airlines | 0.7684
Delta Air Lines | 0.7434
Horizon Air | 0.7426
Southwest Airlines | 0.739
Sun Country Airlines | 0.7368
PSA Airlines | 0.7363
Alaska Airlines | 0.7352
American Airlines | 0.7309
Republic Airways | 0.7292
Frontier Airlines | 0.7291
United Airlines | 0.7239
... 20 rows, last: Endeavor Air | 0.7056
```

### Passengers by airport

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_airport_metrics'[airport_name], "Airport Passengers", [Airport Passengers]) ORDER BY [Airport Passengers] DESC
```

```text
SAN Airport | 1019185
AUS Airport | 991891
DEN Airport | 985123
BNA Airport | 937378
BOS Airport | 900387
PHX Airport | 895919
PDX Airport | 892249
STL Airport | 881096
ORD Airport | 871078
MIA Airport | 866834
LAS Airport | 865788
MSP Airport | 849061
PHL Airport | 839671
SLC Airport | 830121
... 30 rows, last: ATL Airport | 612596
```

### Cancelled flights by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "Cancelled Flights", [Cancelled Flights]) ORDER BY [Cancelled Flights] DESC
```

```text
Delta Air Lines | 45
Southwest Airlines | 38
United Airlines | 37
American Airlines | 29
JetBlue Airways | 20
SkyWest Airlines | 13
Spirit Airlines | 12
Endeavor Air | 10
Frontier Airlines | 9
Hawaiian Airlines | 9
Allegiant Air | 7
Alaska Airlines | 7
Mesa Airlines | 6
Republic Airways | 6
... 20 rows, last: Compass Airlines | 3
```

## Page: What shapes carrier performance

### What influences the carrier performance tier

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_dot_carrier_performance'[performance_tier]), "n", CALCULATE(COUNTROWS('gold_dot_carrier_performance'))) ORDER BY [n] DESC
```

```text
FAIR | 17
EXCELLENT | 9
GOOD | 8
POOR | 4
```

### Flights, cancellations and on-time rate by carrier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_dot_carrier_performance'[carrier_name_std], "Total Flights", [Total Flights], "Cancelled Flights", [Cancelled Flights], "On-Time Rate", [On-Time Rate])
```

```text
Allegiant Air | 133 | 7 | 0.7218
Compass Airlines | 49 | 3 | 0.7143
Delta Air Lines | 643 | 45 | 0.7434
Hawaiian Airlines | 157 | 9 | 0.7134
Spirit Airlines | 274 | 12 | 0.7774
JetBlue Airways | 330 | 20 | 0.7182
SkyWest Airlines | 202 | 13 | 0.7723
PSA Airlines | 91 | 5 | 0.7363
Southwest Airlines | 590 | 38 | 0.739
Alaska Airlines | 253 | 7 | 0.7352
Frontier Airlines | 203 | 9 | 0.7291
Endeavor Air | 180 | 10 | 0.7056
Breeze Airways | 101 | 3 | 0.7822
Horizon Air | 101 | 4 | 0.7426
... 20 rows, last: American Airlines | 654 | 29 | 0.7309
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
