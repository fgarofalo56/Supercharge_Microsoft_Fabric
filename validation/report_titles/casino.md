# Report titles: Casino Floor Analytics

Checked on 2026-12-15 against the deployed semantic model (`casino_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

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
2026-11-01T00:00:00 | 1.025e+07
2026-11-02T00:00:00 | 2.004e+07
2026-11-03T00:00:00 | 1.778e+07
2026-11-04T00:00:00 | 2.032e+07
2026-11-05T00:00:00 | 1.651e+07
2026-11-06T00:00:00 | 9.925e+06
2026-11-07T00:00:00 | 2.113e+07
2026-11-08T00:00:00 | 1.737e+07
2026-11-09T00:00:00 | 2.283e+07
2026-11-10T00:00:00 | 2.216e+07
2026-11-11T00:00:00 | 1.61e+07
2026-11-12T00:00:00 | 2.416e+07
2026-11-13T00:00:00 | 1.925e+07
2026-11-14T00:00:00 | 2.343e+07
... 31 rows, last: 2026-12-01T00:00:00 | 1.271e+07
```

### Hold by machine manufacturer

```dax
EVALUATE SUMMARIZECOLUMNS('gold_slot_performance'[manufacturer], "Hold %", [Hold %]) ORDER BY [Hold %] DESC
```

```text
IGT | 0.06759
Scientific Games | 0.06301
Aristocrat | 0.06267
Konami | 0.05521
Everi | 0.04573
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
10000 | 324 | 53.24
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
Platinum | 151.9
Gold | 101
Silver | 51.27
Bronze | 1.101
```

### Most common: minimal activity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[player_segment], "Players", [Players]) ORDER BY [Players] DESC
```

```text
Minimal Activity | 4024
Low Value | 2936
Medium Value | 2716
High Value | 324
```

### Loyalty tier by player segment

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], 'gold_player_360'[player_segment], "Players", [Players])
```

```text
Silver | High Value | 3
Platinum | High Value | 12
Gold | High Value | 12
Diamond | High Value | 297
Silver | Medium Value | 24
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
Medium Value | 2716
High Value | 324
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
