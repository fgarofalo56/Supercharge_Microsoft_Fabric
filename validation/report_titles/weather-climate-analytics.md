# Report titles: Weather and Climate Analytics

Checked on 2026-12-15 against the deployed semantic model (`weather-climate-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Thunderstorm wind is most frequent; hail does the most damage

### Headline measures

```dax
EVALUATE ROW("Avg Temperature F", [Avg Temperature F], "Total Precipitation In", [Total Precipitation In], "Storm Events", [Storm Events], "Total Storm Damage", [Total Storm Damage])
```

```text
55.08 | 55.22 | 2000 | 4.889e+07
```

### Average temperature by date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_weather_summary'[date], "Avg Temperature F", [Avg Temperature F]) ORDER BY 'gold_noaa_weather_summary'[date]
```

```text
2026-11-01T00:00:00 | 61.72
2026-11-02T00:00:00 | 50.66
2026-11-03T00:00:00 | 56.87
2026-11-04T00:00:00 | 52.06
2026-11-05T00:00:00 | 54.82
2026-11-06T00:00:00 | 56.67
2026-11-07T00:00:00 | 53.71
2026-11-08T00:00:00 | 55.44
2026-11-09T00:00:00 | 61.59
2026-11-10T00:00:00 | 58.89
2026-11-11T00:00:00 | 53.44
2026-11-12T00:00:00 | 53.8
2026-11-13T00:00:00 | 51.81
2026-11-14T00:00:00 | 49.14
... 31 rows, last: 2026-12-01T00:00:00 | 56.86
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

## Page: Climate trends by station and state

### Average temperature by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Avg Annual Temperature F", [Avg Annual Temperature F]) ORDER BY [Avg Annual Temperature F] DESC
```

```text
MO | 58.76
WA | 58.76
GA | 58.19
PA | 57.4
UT | 55.89
NV | 55.84
MI | 55.75
AZ | 55.49
FL | 55.45
CA | 55.01
CO | 53.95
NY | 53.46
TX | 53.33
MA | 52.98
... 16 rows, last: MN | 50.68
```

### Degree days by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Heating Degree Days", [Heating Degree Days], "Cooling Degree Days", [Cooling Degree Days]) ORDER BY [Heating Degree Days] DESC
```

```text
TX | 817.7 | 93.9
FL | 702.5 | 122.1
MN | 455.8 | 40.6
IL | 433.9 | 24.8
CO | 409 | 77.4
MA | 390.5 | 30
NY | 367.5 | 9.7
AZ | 365.5 | 70.8
UT | 358 | 84.8
MI | 356.2 | 78.8
CA | 345.7 | 46
PA | 334 | 98.4
NV | 326.5 | 42.5
WA | 303.8 | 116.7
... 16 rows, last: GA | 270.2 | 59
```

### Hot days by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Hot Days", [Hot Days]) ORDER BY [Hot Days] DESC
```

```text
CO | 2
PA | 2
FL | 2
UT | 1
WA | 1
AZ | 1
MI | 1
CA | 0
NY | 0
MO | 0
MA | 0
TX | 0
IL | 0
GA | 0
... 16 rows, last: NV | 0
```

### Climate measures by station state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_climate_trends'[station_state], "Avg Annual Temperature F", [Avg Annual Temperature F], "Cooling Degree Days", [Cooling Degree Days], "Hot Days", [Hot Days])
```

```text
IL | 51.36 | 24.8 | 0
PA | 57.4 | 98.4 | 2
MA | 52.98 | 30 | 0
MI | 55.75 | 78.8 | 1
CO | 53.95 | 77.4 | 2
TX | 53.33 | 93.9 | 0
FL | 55.45 | 122.1 | 2
AZ | 55.49 | 70.8 | 1
MO | 58.76 | 106.8 | 0
UT | 55.89 | 84.8 | 1
WA | 58.76 | 116.7 | 1
GA | 58.19 | 59 | 0
MN | 50.68 | 40.6 | 0
NV | 55.84 | 42.5 | 0
... 16 rows, last: NY | 53.46 | 9.7 | 0
```

## Page: County worklist: severe weather risk

### Counties by state and risk tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_noaa_severe_weather_risk'[state], 'gold_noaa_severe_weather_risk'[risk_tier], "Counties", [Counties])
```

```text
OH | MINIMAL | 49
TN | MINIMAL | 50
SC | MINIMAL | 39
IA | MINIMAL | 50
NC | MINIMAL | 54
KS | MINIMAL | 98
OK | MINIMAL | 104
CO | MINIMAL | 38
MN | MINIMAL | 38
MO | MINIMAL | 60
AL | MINIMAL | 85
TX | MINIMAL | 109
IN | MINIMAL | 44
LA | MINIMAL | 72
... 33 rows, last: FL | LOW | 1
```
