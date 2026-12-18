# Report titles: Antitrust Analytics

Checked on 2026-12-17 against the deployed semantic model (`antitrust-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Information/Media leads antitrust cases and penalties

### Headline measures

```dax
EVALUATE ROW("Total Antitrust Cases", [Total Antitrust Cases], "Merger Reviews", [Merger Reviews], "Challenged or Blocked Mergers", [Challenged or Blocked Mergers], "Total Penalties", [Total Penalties])
```

```text
1000 | 551 | 294 | 5.498e+09
```

### Information/Media leads on cases

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Total Antitrust Cases", [Total Antitrust Cases]) ORDER BY [Total Antitrust Cases] DESC
```

```text
Information/Media/Telecommunications | 127
Manufacturing - Metals/Machinery/Electronics | 80
Manufacturing - Wood/Paper/Chemical/Plastics | 78
Finance and Insurance | 77
Manufacturing - Food/Beverage/Textile | 77
Health Care and Social Assistance | 67
Retail Trade - Motor Vehicle/Furniture/Electronics | 65
Professional, Scientific, Technical Services | 64
Wholesale Trade | 61
Utilities | 58
Accommodation and Food Services | 52
Mining, Quarrying, and Oil/Gas Extraction | 47
Transportation and Warehousing | 40
Retail Trade - Sporting/General/Misc | 40
... 16 rows, last: Real Estate | 33
```

### Information/Media leads on penalties

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Total Penalties", [Total Penalties]) ORDER BY [Total Penalties] DESC
```

```text
Information/Media/Telecommunications | 8.655e+08
Manufacturing - Wood/Paper/Chemical/Plastics | 5.386e+08
Finance and Insurance | 5.234e+08
Manufacturing - Metals/Machinery/Electronics | 4.475e+08
Manufacturing - Food/Beverage/Textile | 4.01e+08
Retail Trade - Sporting/General/Misc | 3.34e+08
Wholesale Trade | 3.182e+08
Utilities | 3.023e+08
Health Care and Social Assistance | 2.734e+08
Accommodation and Food Services | 2.554e+08
Real Estate | 2.441e+08
Mining, Quarrying, and Oil/Gas Extraction | 2.289e+08
Administrative and Support/Waste Management | 2.197e+08
Transportation and Warehousing | 1.904e+08
... 16 rows, last: Retail Trade - Motor Vehicle/Furniture/Electronics | 1.667e+08
```

### Merger reviews by fiscal year (latest year to date)

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[fiscal_year], "Merger Reviews", [Merger Reviews]) ORDER BY 'gold_doj_antitrust_metrics'[fiscal_year]
```

```text
2023 | 132
2024 | 137
2025 | 146
2026 | 136
```

### Challenge rate by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Challenge Rate", [Challenge Rate]) ORDER BY [Challenge Rate] DESC
```

```text
Administrative and Support/Waste Management | 0.6875
Retail Trade - Sporting/General/Misc | 0.6842
Health Care and Social Assistance | 0.6667
Transportation and Warehousing | 0.6667
Manufacturing - Food/Beverage/Textile | 0.6136
Real Estate | 0.6087
Utilities | 0.6053
Mining, Quarrying, and Oil/Gas Extraction | 0.5909
Manufacturing - Metals/Machinery/Electronics | 0.5227
Manufacturing - Wood/Paper/Chemical/Plastics | 0.5227
Information/Media/Telecommunications | 0.5
Wholesale Trade | 0.48
Professional, Scientific, Technical Services | 0.4595
Accommodation and Food Services | 0.4545
... 16 rows, last: Finance and Insurance | 0.3488
```

## Page: Market concentration and merger scrutiny

### Post-merger HHI vs challenge rate by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "x", [Avg Post-Merger HHI], "y", [Challenge Rate]) ORDER BY [y] DESC
```

```text
Administrative and Support/Waste Management | 3074 | 0.6875
Retail Trade - Sporting/General/Misc | 2918 | 0.6842
Health Care and Social Assistance | 3186 | 0.6667
Transportation and Warehousing | 3495 | 0.6667
Manufacturing - Food/Beverage/Textile | 3081 | 0.6136
Real Estate | 3100 | 0.6087
Utilities | 2689 | 0.6053
Mining, Quarrying, and Oil/Gas Extraction | 3144 | 0.5909
Manufacturing - Metals/Machinery/Electronics | 3176 | 0.5227
Manufacturing - Wood/Paper/Chemical/Plastics | 3064 | 0.5227
Information/Media/Telecommunications | 3088 | 0.5
Wholesale Trade | 3107 | 0.48
Professional, Scientific, Technical Services | 3347 | 0.4595
Accommodation and Food Services | 3211 | 0.4545
... 16 rows, last: Finance and Insurance | 3132 | 0.3488
```

### Highly concentrated share

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Highly Concentrated Share", [Highly Concentrated Share]) ORDER BY [Highly Concentrated Share] DESC
```

```text
Accommodation and Food Services | 0.8485
Transportation and Warehousing | 0.8333
Professional, Scientific, Technical Services | 0.7838
Wholesale Trade | 0.76
Manufacturing - Food/Beverage/Textile | 0.75
Health Care and Social Assistance | 0.7436
Real Estate | 0.7391
Manufacturing - Wood/Paper/Chemical/Plastics | 0.7273
Manufacturing - Metals/Machinery/Electronics | 0.7045
Administrative and Support/Waste Management | 0.6875
Retail Trade - Motor Vehicle/Furniture/Electronics | 0.6842
Finance and Insurance | 0.6512
Retail Trade - Sporting/General/Misc | 0.6316
Information/Media/Telecommunications | 0.6029
... 16 rows, last: Utilities | 0.5789
```

### Challenged or blocked mergers by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Challenged or Blocked Mergers", [Challenged or Blocked Mergers]) ORDER BY [Challenged or Blocked Mergers] DESC
```

```text
Information/Media/Telecommunications | 34
Manufacturing - Food/Beverage/Textile | 27
Health Care and Social Assistance | 26
Utilities | 23
Manufacturing - Metals/Machinery/Electronics | 23
Manufacturing - Wood/Paper/Chemical/Plastics | 23
Professional, Scientific, Technical Services | 17
Retail Trade - Motor Vehicle/Furniture/Electronics | 16
Accommodation and Food Services | 15
Finance and Insurance | 15
Real Estate | 14
Mining, Quarrying, and Oil/Gas Extraction | 13
Retail Trade - Sporting/General/Misc | 13
Transportation and Warehousing | 12
... 16 rows, last: Administrative and Support/Waste Management | 11
```

## Page: What sits behind penalties and merger scrutiny

### Reviews, challenge rate and penalties by industry

```dax
EVALUATE SUMMARIZECOLUMNS('gold_doj_antitrust_metrics'[industry_name], "Merger Reviews", [Merger Reviews], "Challenge Rate", [Challenge Rate], "Total Penalties", [Total Penalties])
```

```text
Retail Trade - Motor Vehicle/Furniture/Electronics | 38 | 0.4211 | 1.667e+08
Transportation and Warehousing | 18 | 0.6667 | 1.904e+08
Mining, Quarrying, and Oil/Gas Extraction | 22 | 0.5909 | 2.289e+08
Real Estate | 23 | 0.6087 | 2.441e+08
Information/Media/Telecommunications | 68 | 0.5 | 8.655e+08
Accommodation and Food Services | 33 | 0.4545 | 2.554e+08
Finance and Insurance | 43 | 0.3488 | 5.234e+08
Administrative and Support/Waste Management | 16 | 0.6875 | 2.197e+08
Health Care and Social Assistance | 39 | 0.6667 | 2.734e+08
Wholesale Trade | 25 | 0.48 | 3.182e+08
Manufacturing - Food/Beverage/Textile | 44 | 0.6136 | 4.01e+08
Manufacturing - Wood/Paper/Chemical/Plastics | 44 | 0.5227 | 5.386e+08
Manufacturing - Metals/Machinery/Electronics | 44 | 0.5227 | 4.475e+08
Utilities | 38 | 0.6053 | 3.023e+08
... 16 rows, last: Professional, Scientific, Technical Services | 37 | 0.4595 | 1.887e+08
```

## Page: Industry worklist for merger review
