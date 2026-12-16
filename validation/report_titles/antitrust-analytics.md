# Report titles: Antitrust Analytics

Checked on 2026-12-15 against the deployed semantic model (`antitrust-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Information/Media leads antitrust cases and penalties

### Headline measures

```dax
EVALUATE ROW("Total Antitrust Cases", [Total Antitrust Cases], "Merger Reviews", [Merger Reviews], "Challenged or Blocked Mergers", [Challenged or Blocked Mergers], "Total Penalties", [Total Penalties])
```

```text
400 | 212 | 144 | 2.519e+09
```

### Information/Media leads on cases

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Total Antitrust Cases", [Total Antitrust Cases]) ORDER BY [Total Antitrust Cases] DESC
```

```text
Information/Media/Telecommunications | 47
Health Care and Social Assistance | 35
Finance and Insurance | 34
Utilities | 33
Professional, Scientific, Technical Services | 30
Manufacturing - Metals/Machinery/Electronics | 26
Wholesale Trade | 26
Manufacturing - Food/Beverage/Textile | 25
Transportation and Warehousing | 25
Manufacturing - Wood/Paper/Chemical/Plastics | 24
Retail Trade - Motor Vehicle/Furniture/Electronics | 23
Mining, Quarrying, and Oil/Gas Extraction | 21
Accommodation and Food Services | 17
Retail Trade - Sporting/General/Misc | 14
... 16 rows, last: Real Estate | 8
```

### Information/Media leads on penalties

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Total Penalties", [Total Penalties]) ORDER BY [Total Penalties] DESC
```

```text
Information/Media/Telecommunications | 3.589e+08
Manufacturing - Wood/Paper/Chemical/Plastics | 3.221e+08
Transportation and Warehousing | 3.13e+08
Utilities | 2.714e+08
Finance and Insurance | 2.677e+08
Health Care and Social Assistance | 1.637e+08
Mining, Quarrying, and Oil/Gas Extraction | 1.35e+08
Manufacturing - Metals/Machinery/Electronics | 1.274e+08
Administrative and Support/Waste Management | 1.001e+08
Retail Trade - Sporting/General/Misc | 9.338e+07
Wholesale Trade | 7.768e+07
Professional, Scientific, Technical Services | 7.549e+07
Manufacturing - Food/Beverage/Textile | 6.984e+07
Retail Trade - Motor Vehicle/Furniture/Electronics | 6.572e+07
... 16 rows, last: Accommodation and Food Services | 2.78e+07
```

### Merger reviews by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Merger Reviews", [Merger Reviews]) ORDER BY [Merger Reviews] DESC
```

```text
Information/Media/Telecommunications | 23
Finance and Insurance | 18
Utilities | 17
Wholesale Trade | 17
Health Care and Social Assistance | 16
Manufacturing - Metals/Machinery/Electronics | 15
Manufacturing - Food/Beverage/Textile | 15
Manufacturing - Wood/Paper/Chemical/Plastics | 14
Professional, Scientific, Technical Services | 13
Accommodation and Food Services | 11
Mining, Quarrying, and Oil/Gas Extraction | 11
Retail Trade - Motor Vehicle/Furniture/Electronics | 11
Transportation and Warehousing | 10
Administrative and Support/Waste Management | 8
... 16 rows, last: Real Estate | 6
```

### Challenge rate by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Challenge Rate", [Challenge Rate]) ORDER BY [Challenge Rate] DESC
```

```text
Retail Trade - Motor Vehicle/Furniture/Electronics | 0.9091
Transportation and Warehousing | 0.9
Wholesale Trade | 0.8824
Manufacturing - Wood/Paper/Chemical/Plastics | 0.8571
Professional, Scientific, Technical Services | 0.7692
Mining, Quarrying, and Oil/Gas Extraction | 0.7273
Information/Media/Telecommunications | 0.6957
Health Care and Social Assistance | 0.6875
Manufacturing - Metals/Machinery/Electronics | 0.6667
Utilities | 0.6471
Administrative and Support/Waste Management | 0.625
Finance and Insurance | 0.6111
Accommodation and Food Services | 0.5455
Manufacturing - Food/Beverage/Textile | 0.5333
... 16 rows, last: Retail Trade - Sporting/General/Misc | 0.1429
```

## Page: Market concentration and merger scrutiny

### Post-merger HHI vs challenge rate by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "x", [Avg Post-Merger HHI], "y", [Challenge Rate]) ORDER BY [y] DESC
```

```text
Retail Trade - Motor Vehicle/Furniture/Electronics | 3234 | 0.9091
Transportation and Warehousing | 3082 | 0.9
Wholesale Trade | 3285 | 0.8824
Manufacturing - Wood/Paper/Chemical/Plastics | 3580 | 0.8571
Professional, Scientific, Technical Services | 3051 | 0.7692
Mining, Quarrying, and Oil/Gas Extraction | 3104 | 0.7273
Information/Media/Telecommunications | 3520 | 0.6957
Health Care and Social Assistance | 3333 | 0.6875
Manufacturing - Metals/Machinery/Electronics | 3401 | 0.6667
Utilities | 3445 | 0.6471
Administrative and Support/Waste Management | 3663 | 0.625
Finance and Insurance | 3234 | 0.6111
Accommodation and Food Services | 2912 | 0.5455
Manufacturing - Food/Beverage/Textile | 3412 | 0.5333
... 16 rows, last: Retail Trade - Sporting/General/Misc | 3639 | 0.1429
```

### Highly concentrated share

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Highly Concentrated Share", [Highly Concentrated Share]) ORDER BY [Highly Concentrated Share] DESC
```

```text
Real Estate | 1
Administrative and Support/Waste Management | 1
Retail Trade - Motor Vehicle/Furniture/Electronics | 0.9091
Utilities | 0.8824
Manufacturing - Wood/Paper/Chemical/Plastics | 0.8571
Retail Trade - Sporting/General/Misc | 0.8571
Information/Media/Telecommunications | 0.8261
Manufacturing - Food/Beverage/Textile | 0.8
Manufacturing - Metals/Machinery/Electronics | 0.8
Wholesale Trade | 0.7647
Accommodation and Food Services | 0.7273
Finance and Insurance | 0.6667
Mining, Quarrying, and Oil/Gas Extraction | 0.6364
Transportation and Warehousing | 0.6
... 16 rows, last: Professional, Scientific, Technical Services | 0.5385
```

### Challenged or blocked mergers by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Challenged or Blocked Mergers", [Challenged or Blocked Mergers]) ORDER BY [Challenged or Blocked Mergers] DESC
```

```text
Information/Media/Telecommunications | 16
Wholesale Trade | 15
Manufacturing - Wood/Paper/Chemical/Plastics | 12
Finance and Insurance | 11
Utilities | 11
Health Care and Social Assistance | 11
Retail Trade - Motor Vehicle/Furniture/Electronics | 10
Manufacturing - Metals/Machinery/Electronics | 10
Professional, Scientific, Technical Services | 10
Transportation and Warehousing | 9
Manufacturing - Food/Beverage/Textile | 8
Mining, Quarrying, and Oil/Gas Extraction | 8
Accommodation and Food Services | 6
Administrative and Support/Waste Management | 5
... 16 rows, last: Retail Trade - Sporting/General/Misc | 1
```

## Page: What sits behind penalties and merger scrutiny

### Reviews, challenge rate and penalties by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Merger Reviews", [Merger Reviews], "Challenge Rate", [Challenge Rate], "Total Penalties", [Total Penalties])
```

```text
Retail Trade - Motor Vehicle/Furniture/Electronics | 11 | 0.9091 | 6.572e+07
Transportation and Warehousing | 10 | 0.9 | 3.13e+08
Mining, Quarrying, and Oil/Gas Extraction | 11 | 0.7273 | 1.35e+08
Real Estate | 6 | 0.1667 | 4.966e+07
Information/Media/Telecommunications | 23 | 0.6957 | 3.589e+08
Accommodation and Food Services | 11 | 0.5455 | 2.78e+07
Finance and Insurance | 18 | 0.6111 | 2.677e+08
Administrative and Support/Waste Management | 8 | 0.625 | 1.001e+08
Health Care and Social Assistance | 16 | 0.6875 | 1.637e+08
Wholesale Trade | 17 | 0.8824 | 7.768e+07
Manufacturing - Food/Beverage/Textile | 15 | 0.5333 | 6.984e+07
Manufacturing - Wood/Paper/Chemical/Plastics | 14 | 0.8571 | 3.221e+08
Manufacturing - Metals/Machinery/Electronics | 15 | 0.6667 | 1.274e+08
Utilities | 17 | 0.6471 | 2.714e+08
... 16 rows, last: Professional, Scientific, Technical Services | 13 | 0.7692 | 7.549e+07
```

## Page: Industry worklist for merger review
