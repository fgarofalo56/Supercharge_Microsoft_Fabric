# Report titles: Media Audience Analytics

Checked on 2026-12-17 against the deployed semantic model (`media-audience-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Viewing by month, segment and content diversity

### Headline measures

```dax
EVALUATE ROW("Total Watch Hours", [Total Watch Hours], "Total Sessions", [Total Sessions], "Active Users", [Active Users], "Avg Completion", [Avg Completion])
```

```text
8589 | 17032 | 3185 | 0.5448
```

### Sessions per day by month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_viewing_monthly'[session_month], "Sessions per Day", [Sessions per Day]) ORDER BY 'gold_viewing_monthly'[session_month]
```

```text
2026-05-01T00:00:00 | 74.82
2026-06-01T00:00:00 | 79.9
2026-07-01T00:00:00 | 79.84
2026-08-01T00:00:00 | 79.81
2026-09-01T00:00:00 | 82.53
2026-10-01T00:00:00 | 81.65
2026-11-01T00:00:00 | 83.4
2026-12-01T00:00:00 | 79.65
```

### Top 10 content by watch hours

```dax
EVALUATE SUMMARIZECOLUMNS('gold_content_performance'[content_id], "Total Watch Hours", [Total Watch Hours]) ORDER BY [Total Watch Hours] DESC
```

```text
CTN-00468 | 24.9
CTN-00262 | 24.59
CTN-01338 | 24.47
CTN-00231 | 24.4
CTN-00398 | 23.89
CTN-00060 | 23.71
CTN-00727 | 22.45
CTN-00843 | 21.67
CTN-01886 | 21.36
CTN-00615 | 21.35
CTN-00437 | 21.25
CTN-01455 | 21.17
CTN-00874 | 20.79
CTN-01202 | 20.4
... 1999 rows, last: CTN-00523 | 0.1514
```

### Viewers by content diversity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], "Active Users", [Active Users]) ORDER BY [Active Users] DESC
```

```text
1 | 931
2 | 611
3 | 425
4 | 270
5 | 181
6 | 144
8 | 100
7 | 97
9 | 67
10 | 51
12 | 44
11 | 36
15 | 26
13 | 24
... 49 rows, last: 41 | 1
```

### Viewers by segment

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[segment], "Active Users", [Active Users]) ORDER BY [Active Users] DESC
```

```text
dormant | 1953
at_risk | 873
casual | 246
power | 113
```

## Page: Viewers with higher content diversity watch more hours

### Watch hours by diversity and plan tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], 'gold_user_segments'[plan_tier], "Avg Watch Hours 30d", [Avg Watch Hours 30d])
```

```text
26 | basic | 1.449
15 | basic | 1.074
4 | basic | 0.2814
30 | basic | 1.991
19 | basic | 1.373
8 | basic | 0.558
34 | basic | 2.865
23 | basic | 1.454
12 | basic | 0.8309
1 | basic | 0.07507
38 | basic | 2.799
16 | basic | 1.181
5 | basic | 0.3552
64 | basic | 4.232
... 109 rows, last: 11 | free | 0.7462
```

### Watch hours by content diversity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], "Avg Watch Hours 30d", [Avg Watch Hours 30d]) ORDER BY [Avg Watch Hours 30d] DESC
```

```text
92 | 7.455
73 | 5.46
66 | 4.881
59 | 4.452
64 | 4.232
51 | 3.888
47 | 3.727
39 | 3.669
43 | 3.638
46 | 3.61
41 | 3.124
38 | 2.799
40 | 2.671
34 | 2.588
... 49 rows, last: 1 | 0.07167
```

### Churn by content diversity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], "Avg Churn Probability", [Avg Churn Probability]) ORDER BY [Avg Churn Probability] DESC
```

```text
1 | 0.795
2 | 0.7453
3 | 0.7154
4 | 0.6856
5 | 0.6312
6 | 0.6007
7 | 0.482
9 | 0.459
8 | 0.407
11 | 0.3944
10 | 0.3794
14 | 0.369
15 | 0.3538
12 | 0.3409
... 49 rows, last: 21 | 0.05
```

## Page: Content affinity by plan tier and content diversity

### Top 10 content by affinity score

```dax
EVALUATE SUMMARIZECOLUMNS('gold_content_performance'[content_id], "Avg Affinity Score", [Avg Affinity Score]) ORDER BY [Avg Affinity Score] DESC
```

```text
CTN-01217 | 2883
CTN-01006 | 2793
CTN-01455 | 2722
CTN-01238 | 2332
CTN-00168 | 2218
CTN-01710 | 2188
CTN-00011 | 2181
CTN-01614 | 2168
CTN-01949 | 2139
CTN-01449 | 2124
CTN-01619 | 2119
CTN-01680 | 2079
CTN-00099 | 2075
CTN-01377 | 2074
... 1999 rows, last: CTN-01788 | 95.61
```

### Viewer-content pairs by plan tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[plan_tier], "Affinity Pairs", [Affinity Pairs]) ORDER BY [Affinity Pairs] DESC
```

```text
basic | 6187
premium | 4659
free | 3891
```

### Affinity score by diversity and plan tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], 'gold_user_segments'[plan_tier], "Avg Affinity Score", [Avg Affinity Score])
```

```text
26 | basic | 579.8
15 | basic | 743.4
4 | basic | 731
30 | basic | 689.1
19 | basic | 750.4
8 | basic | 724.4
34 | basic | 873.1
23 | basic | 658.4
12 | basic | 720
1 | basic | 779
38 | basic | 765.2
16 | basic | 765.4
5 | basic | 738.2
64 | basic | 687.1
... 109 rows, last: 11 | free | 705.4
```

## Page: Viewer retention worklist
