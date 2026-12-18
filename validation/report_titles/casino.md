# Report titles: Casino Floor Analytics

Checked on 2026-12-18 against the deployed semantic model (`casino_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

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
2026-11-17T00:00:00 | 2.896e+06
2026-11-18T00:00:00 | 2.179e+07
2026-11-19T00:00:00 | 1.578e+07
2026-11-20T00:00:00 | 2.26e+07
2026-11-21T00:00:00 | 1.645e+07
2026-11-22T00:00:00 | 1.381e+07
2026-11-23T00:00:00 | 1.743e+07
2026-11-24T00:00:00 | 1.492e+07
2026-11-25T00:00:00 | 2.436e+07
2026-11-26T00:00:00 | 2.271e+07
2026-11-27T00:00:00 | 1.463e+07
2026-11-28T00:00:00 | 2.376e+07
2026-11-29T00:00:00 | 2.269e+07
2026-11-30T00:00:00 | 2.011e+07
... 31 rows, last: 2026-12-17T00:00:00 | 1.834e+07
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

### Table win by game type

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
10000 | 5255 | 212.6
```

### Players by loyalty tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], "Players", [Players]) ORDER BY [Players] DESC
```

```text
Bronze | 3939
Silver | 3010
Gold | 1803
Platinum | 926
Diamond | 322
```

### Diamond players score highest

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], "Avg Player Value Score", [Avg Player Value Score]) ORDER BY [Avg Player Value Score] DESC
```

```text
Diamond | 359.7
Platinum | 309
Gold | 258.9
Silver | 209.3
Bronze | 159.4
```

### Players by segment

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[player_segment], "Players", [Players]) ORDER BY [Players] DESC
```

```text
High Value | 5255
Medium Value | 4745
```

### Loyalty tier by player segment

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[loyalty_tier], 'gold_player_360'[player_segment], "Players", [Players])
```

```text
Silver | High Value | 2176
Platinum | High Value | 926
Gold | High Value | 1802
Bronze | High Value | 29
Diamond | High Value | 322
Silver | Medium Value | 834
Gold | Medium Value | 1
Bronze | Medium Value | 3910
```

## Page: Where players live

### Players by state

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[state], FILTER(VALUES('gold_player_360'[state]), 'gold_player_360'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Players", [Players]) ORDER BY [Players] DESC
```

```text
NH | 210
ME | 193
NC | 185
NJ | 185
KS | 184
FL | 180
NV | 178
MO | 178
WA | 177
UT | 176
RI | 176
MS | 175
OR | 174
IL | 174
... 51 rows, last: NY | 147
```

### Territories and other codes

```dax
EVALUATE SUMMARIZECOLUMNS('gold_player_360'[state], FILTER(VALUES('gold_player_360'[state]), NOT 'gold_player_360'[state] IN {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"}), "Players", [Players]) ORDER BY [Players] DESC
```

```text
FM | 197
AS | 188
PW | 186
PR | 181
MP | 172
GU | 165
VI | 165
MH | 157
```

## Page: What drives slot results and player value

### What influences the player segment

```dax
EVALUATE ADDCOLUMNS(VALUES('gold_player_360'[player_segment]), "n", CALCULATE(COUNTROWS('gold_player_360'))) ORDER BY [n] DESC
```

```text
High Value | 5255
Medium Value | 4745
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
