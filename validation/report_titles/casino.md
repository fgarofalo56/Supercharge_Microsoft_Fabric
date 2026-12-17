# Report titles: Casino Floor Analytics

Checked on 2026-12-16 against the deployed semantic model (`casino_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: High Limit brings in the most slot win; baccarat loses money

### Headline measures

```dax
EVALUATE ROW("Total Coin In", [Total Coin In], "Net Win", [Net Win], "Hold %", [Hold %], "Jackpot Payouts", [Jackpot Payouts])
```

```text
1.003e+10 | 5.916e+08 | 0.05901 | 1.956e+08
```

### Net win by business date

```dax
EVALUATE SUMMARIZECOLUMNS('gold_slot_performance'[business_date], "Net Win", [Net Win]) ORDER BY 'gold_slot_performance'[business_date]
```

```text
2026-11-16T00:00:00 | 5.51e+06
2026-11-17T00:00:00 | 2.006e+07
2026-11-18T00:00:00 | 1.749e+07
2026-11-19T00:00:00 | 2.219e+07
2026-11-20T00:00:00 | 1.594e+07
2026-11-21T00:00:00 | 1.455e+07
2026-11-22T00:00:00 | 1.735e+07
2026-11-23T00:00:00 | 1.47e+07
2026-11-24T00:00:00 | 2.393e+07
2026-11-25T00:00:00 | 2.316e+07
2026-11-26T00:00:00 | 1.449e+07
2026-11-27T00:00:00 | 2.385e+07
2026-11-28T00:00:00 | 2.292e+07
2026-11-29T00:00:00 | 2.062e+07
... 31 rows, last: 2026-12-16T00:00:00 | 1.6e+07
```

### Hold by machine manufacturer

```dax
EVALUATE SUMMARIZECOLUMNS('gold_slot_performance'[manufacturer], "Hold %", [Hold %]) ORDER BY [Hold %] DESC
```

```text
Spindleworth Gaming | 0.06759
Redquill Gaming | 0.06301
Novareel Gaming | 0.06267
Tumblewick Games | 0.05521
Brassfern Gaming | 0.04573
```

### High Limit has the highest net win

```dax
EVALUATE SUMMARIZECOLUMNS('gold_slot_performance'[zone], "Net Win", [Net Win]) ORDER BY [Net Win] DESC
```

```text
High Limit | 1.075e+08
West | 9.797e+07
East | 9.399e+07
South | 9.244e+07
North | 7.16e+07
Vip | 7.128e+07
Penny | 5.68e+07
```

### Baccarat and craps lost money

```dax
EVALUATE SUMMARIZECOLUMNS('gold_table_analytics'[game_type], "Table Win", [Table Win]) ORDER BY [Table Win] DESC
```

```text
ROULETTE | 6.943e+06
POKER | 6.036e+06
BLACKJACK | 1.996e+06
PAI GOW | 1.033e+06
CRAPS | -4.326e+06
BACCARAT | -3.324e+07
```

## Page: Player value rises with loyalty tier

### Headline measures

```dax
EVALUATE ROW("Players", [Players], "High Value Players", [High Value Players], "Avg Player Value Score", [Avg Player Value Score])
```

```text
10000 | 327 | 53.23
```

### Players by loyalty tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], "Players", [Players]) ORDER BY [Players] DESC
```

```text
Bronze | 4056
Silver | 2963
Gold | 1797
Platinum | 887
Diamond | 297
```

### Diamond players score highest

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], "Avg Player Value Score", [Avg Player Value Score]) ORDER BY [Avg Player Value Score] DESC
```

```text
Diamond | 201.4
Platinum | 151.8
Gold | 101
Silver | 51.27
Bronze | 1.104
```

### Most common: minimal activity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[player_segment], "Players", [Players]) ORDER BY [Players] DESC
```

```text
Minimal Activity | 4024
Low Value | 2936
Medium Value | 2713
High Value | 327
```

### Loyalty tier by player segment

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], 'gold_player_360'[player_segment], "Players", [Players])
```

```text
Silver | High Value | 6
Platinum | High Value | 12
Gold | High Value | 12
Diamond | High Value | 297
Silver | Medium Value | 21
Platinum | Medium Value | 875
Gold | Medium Value | 1785
Bronze | Medium Value | 32
Silver | Low Value | 2936
Bronze | Minimal Activity | 4024
```

## Page: What drives slot results and player value

### What influences the player segment

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_player_360'[player_segment]), "n", CALCULATE(COUNTROWS('gold_player_360'))) ORDER BY [n] DESC
```

```text
Minimal Activity | 4024
Low Value | 2936
Medium Value | 2713
High Value | 327
```

### Hold by zone and machine type

```dax
EVALUATE SUMMARIZECOLUMNS('gold_slot_performance'[zone], 'gold_slot_performance'[machine_type], "Hold %", [Hold %])
```

```text
Vip | Mechanical Reels | 0.04935
High Limit | Mechanical Reels | 0.06538
South | Mechanical Reels | 0.02488
East | Mechanical Reels | 0.06656
Penny | Mechanical Reels | 0.04998
North | Mechanical Reels | 0.05967
West | Mechanical Reels | 0.06327
Vip | Progressive | 0.02707
High Limit | Progressive | 0.07005
South | Progressive | 0.07629
East | Progressive | 0.0611
Penny | Progressive | 0.03454
North | Progressive | 0.07614
West | Progressive | 0.07377
... 28 rows, last: West | Video Slots | 0.06915
```

## Page: Machine worklist and daily compliance filings
