# Report titles: Weather and Climate Analytics

Checked on 2026-12-17 against the deployed semantic model (`weather-climate-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Thunderstorm wind is most frequent; hail does the most damage

### Headline measures

```dax
EVALUATE ROW("Avg Temperature F", [Avg Temperature F], "Total Precipitation In", [Total Precipitation In], "Storm Events", [Storm Events], "Total Storm Damage", [Total Storm Damage])
```

```text
54.72 | 54.57 | 2000 | 4.889e+07
```

### Average temperature by date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_weather_summary'[date], "Avg Temperature F", [Avg Temperature F]) ORDER BY 'gold_noaa_weather_summary'[date]
```

```text
2026-11-17T00:00:00 | 67.82
2026-11-18T00:00:00 | 50.16
2026-11-19T00:00:00 | 53.01
2026-11-20T00:00:00 | 55.38
2026-11-21T00:00:00 | 50.73
2026-11-22T00:00:00 | 53.69
2026-11-23T00:00:00 | 55.68
2026-11-24T00:00:00 | 55.85
2026-11-25T00:00:00 | 56.13
2026-11-26T00:00:00 | 60.45
2026-11-27T00:00:00 | 54.28
2026-11-28T00:00:00 | 52.29
2026-11-29T00:00:00 | 56.66
2026-11-30T00:00:00 | 49.8
... 31 rows, last: 2026-12-17T00:00:00 | 56.39
```

### Storm damage by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_storm_impact'[state], "v", [Total Storm Damage]) ORDER BY [v] DESC
```

```text
MO | 7.117e+06
TX | 6.918e+06
AL | 4.442e+06
KS | 4.212e+06
FL | 3.886e+06
OK | 3.188e+06
MS | 2.867e+06
OH | 2.517e+06
LA | 2.194e+06
GA | 1.902e+06
NE | 1.294e+06
SC | 1.141e+06
CO | 1.137e+06
NC | 1.132e+06
... 20 rows, last: IN | 5.819e+05
```

### Thunderstorm wind is the most frequent

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_storm_impact'[event_type], "Storm Events", [Storm Events]) ORDER BY [Storm Events] DESC
```

```text
THUNDERSTORM_WIND | 625
HAIL | 487
FLASH_FLOOD | 297
TORNADO | 181
FLOOD | 84
BLIZZARD | 51
WINTER_STORM | 46
ICE_STORM | 45
EXTREME_COLD | 42
DROUGHT | 38
WILDFIRE | 34
EXTREME_HEAT | 27
HURRICANE | 22
TROPICAL_STORM | 21
```

### Hail causes the most damage

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_storm_impact'[event_type], "Total Storm Damage", [Total Storm Damage]) ORDER BY [Total Storm Damage] DESC
```

```text
HAIL | 1.755e+07
THUNDERSTORM_WIND | 1.441e+07
FLASH_FLOOD | 6.022e+06
TORNADO | 3.194e+06
BLIZZARD | 2.095e+06
FLOOD | 1.862e+06
WINTER_STORM | 1.658e+06
EXTREME_COLD | 6.89e+05
ICE_STORM | 4.909e+05
WILDFIRE | 2.868e+05
DROUGHT | 2.418e+05
EXTREME_HEAT | 2.122e+05
HURRICANE | 9.119e+04
TROPICAL_STORM | 8.147e+04
```

## Page: Hail leads storm damage; county risk rises with hazard types

### Storm events, damage and casualties by type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_storm_impact'[event_type], "Storm Events", [Storm Events], "Total Storm Damage", [Total Storm Damage], "Storm Casualties", [Storm Casualties])
```

```text
ICE_STORM | 45 | 4.909e+05 | 18
HURRICANE | 22 | 9.119e+04 | 0
WINTER_STORM | 46 | 1.658e+06 | 5
FLOOD | 84 | 1.862e+06 | 11
EXTREME_COLD | 42 | 6.89e+05 | 19
BLIZZARD | 51 | 2.095e+06 | 6
EXTREME_HEAT | 27 | 2.122e+05 | 4
HAIL | 487 | 1.755e+07 | 87
FLASH_FLOOD | 297 | 6.022e+06 | 42
DROUGHT | 38 | 2.418e+05 | 2
TROPICAL_STORM | 21 | 8.147e+04 | 0
WILDFIRE | 34 | 2.868e+05 | 5
THUNDERSTORM_WIND | 625 | 1.441e+07 | 129
TORNADO | 181 | 3.194e+06 | 34
```

## Page: Climate measures by station state

### Average temperature by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Avg Annual Temperature F", [Avg Annual Temperature F]) ORDER BY [Avg Annual Temperature F] DESC
```

```text
GA | 59.32
WA | 57.92
MO | 56.92
FL | 56.44
CA | 56.09
NV | 56.06
PA | 55.85
MI | 55
AZ | 54.86
UT | 54.06
CO | 53.95
NY | 53.37
MA | 53.07
TX | 52.45
... 16 rows, last: MN | 50.03
```

### Degree days by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Heating Degree Days", [Heating Degree Days], "Cooling Degree Days", [Cooling Degree Days]) ORDER BY [Heating Degree Days] DESC
```

```text
TX | 810.8 | 46.8
FL | 600.9 | 104.4
IL | 479.2 | 28.3
MN | 478.9 | 44.7
MI | 422.2 | 112.2
CO | 409.9 | 67.3
MA | 396.8 | 38.8
NY | 361.9 | 13.1
PA | 361.1 | 86.7
NV | 348.7 | 80.5
UT | 347.6 | 30.2
MO | 345.9 | 111.5
AZ | 343.8 | 39.6
CA | 337.9 | 61.8
... 16 rows, last: GA | 254.4 | 78.4
```

### Hot days by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Hot Days", [Hot Days]) ORDER BY [Hot Days] DESC
```

```text
MI | 2
MO | 1
CO | 1
WA | 1
GA | 1
PA | 1
NV | 1
FL | 1
IL | 0
MA | 0
TX | 0
AZ | 0
UT | 0
MN | 0
... 16 rows, last: NY | 0
```

### Climate measures by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Avg Annual Temperature F", [Avg Annual Temperature F], "Cooling Degree Days", [Cooling Degree Days], "Hot Days", [Hot Days])
```

```text
IL | 50.46 | 28.3 | 0
PA | 55.85 | 86.7 | 1
MA | 53.07 | 38.8 | 0
MI | 55 | 112.2 | 2
CO | 53.95 | 67.3 | 1
TX | 52.45 | 46.8 | 0
FL | 56.44 | 104.4 | 1
AZ | 54.86 | 39.6 | 0
MO | 56.92 | 111.5 | 1
UT | 54.06 | 30.2 | 0
WA | 57.92 | 103.4 | 1
GA | 59.32 | 78.4 | 1
MN | 50.03 | 44.7 | 0
NV | 56.06 | 80.5 | 1
... 16 rows, last: NY | 53.37 | 13.1 | 0
```

## Page: County worklist: severe weather risk

### Counties by state and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_severe_weather_risk'[state], 'gold_noaa_severe_weather_risk'[risk_tier], "Counties", [Counties])
```

```text
OH | LOW | 1
SC | LOW | 1
KS | LOW | 1
OK | LOW | 2
MO | LOW | 2
AL | LOW | 1
TX | LOW | 4
LA | LOW | 1
GA | LOW | 1
NE | LOW | 1
MS | LOW | 1
IL | LOW | 1
FL | LOW | 1
OH | MINIMAL | 49
... 33 rows, last: FL | MINIMAL | 89
```
