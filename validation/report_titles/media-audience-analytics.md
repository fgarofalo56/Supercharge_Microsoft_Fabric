# Report titles: Media Audience Analytics

Checked on 2026-12-16 against the deployed semantic model (`media-audience-analytics_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Most viewers have a content diversity of two to four

### Headline measures

```dax
EVALUATE ROW("Total Watch Hours", [Total Watch Hours], "Active Users", [Active Users], "Avg Completion", [Avg Completion], "Avg Churn Probability", [Avg Churn Probability])
```

```text
8337 | 4229 | 0.5456 | 0.4477
```

### CTN-01091 has the most watch hours

```dax
EVALUATE SUMMARIZECOLUMNS('gold_content_performance'[content_id], "Total Watch Hours", [Total Watch Hours]) ORDER BY [Total Watch Hours] DESC
```

```text
CTN-01091 | 32.77
CTN-00123 | 27.47
CTN-00460 | 27.18
CTN-01692 | 25.52
CTN-00060 | 24.51
CTN-00208 | 23.9
CTN-00121 | 23.54
CTN-02000 | 22.78
CTN-00285 | 22.19
CTN-00011 | 21.98
CTN-00262 | 21.74
CTN-00423 | 21.63
CTN-00832 | 21.37
CTN-00231 | 21.13
... 1998 rows, last: CTN-01577 | 0.01972
```

### Viewers by content diversity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], "Active Users", [Active Users]) ORDER BY [Active Users] DESC
```

```text
3 | 1031
2 | 933
4 | 752
5 | 523
1 | 503
6 | 290
7 | 125
8 | 45
9 | 17
10 | 9
11 | 1
```

### Watch hours against completion by content

```dax
EVALUATE SUMMARIZECOLUMNS('gold_content_performance'[content_id], "x", [Total Watch Hours], "y", [Avg Completion]) ORDER BY [y] DESC
```

```text
CTN-01857 | 6.296 | 1
CTN-00061 | 7.919 | 1
CTN-00827 | 10.17 | 1
CTN-00669 | 6.927 | 1
CTN-00037 | 8.316 | 1
CTN-01537 | 6.914 | 1
CTN-00253 | 6.245 | 1
CTN-00756 | 6.357 | 1
CTN-01334 | 4.436 | 1
CTN-01730 | 6.437 | 1
CTN-00127 | 6.631 | 1
CTN-01113 | 4.003 | 1
CTN-01798 | 10.46 | 1
CTN-01414 | 7.788 | 1
... 1998 rows, last: CTN-01577 | 0.01972 | 0.0263
```

### CTN-01692 has the top trending score

```dax
EVALUATE SUMMARIZECOLUMNS('gold_content_performance'[content_id], "Avg Trending Score", [Avg Trending Score]) ORDER BY [Avg Trending Score] DESC
```

```text
CTN-01692 | 64.91
CTN-00208 | 55.59
CTN-00011 | 55.03
CTN-01707 | 54.97
CTN-00782 | 53.4
CTN-00060 | 52.6
CTN-00285 | 52.26
CTN-00658 | 51.91
CTN-01721 | 51.16
CTN-00231 | 50.84
CTN-00143 | 50.58
CTN-01455 | 50.57
CTN-00468 | 50.14
CTN-00057 | 49.86
... 1998 rows, last: CTN-01577 | 0.0263
```

## Page: Viewers with higher content diversity watch more hours

### Watch hours by diversity and plan tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], 'gold_user_segments'[plan_tier], "Avg Watch Hours 30d", [Avg Watch Hours 30d])
```

```text
4 | basic | 2.039
8 | basic | 4.754
1 | basic | 0.4963
5 | basic | 2.521
9 | basic | 4.361
2 | basic | 0.9938
6 | basic | 3.061
10 | basic | 4.52
3 | basic | 1.534
7 | basic | 3.755
4 | premium | 1.99
8 | premium | 3.665
1 | premium | 0.4977
5 | premium | 2.625
... 31 rows, last: 11 | free | 5.539
```

### Watch hours by content diversity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], "Avg Watch Hours 30d", [Avg Watch Hours 30d]) ORDER BY [Avg Watch Hours 30d] DESC
```

```text
11 | 5.539
10 | 5.074
9 | 4.242
8 | 4.164
7 | 3.686
6 | 2.966
5 | 2.573
4 | 2.029
3 | 1.496
2 | 0.9759
1 | 0.4947
```

### Churn by content diversity

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], "Avg Churn Probability", [Avg Churn Probability]) ORDER BY [Avg Churn Probability] DESC
```

```text
1 | 0.4595
4 | 0.45
2 | 0.45
3 | 0.4497
5 | 0.4477
6 | 0.4407
7 | 0.4116
8 | 0.3833
9 | 0.3794
10 | 0.35
11 | 0.15
```

## Page: CTN-01891 has the highest average affinity score

### CTN-01891 has the top affinity score

```dax
EVALUATE SUMMARIZECOLUMNS('gold_content_performance'[content_id], "Avg Affinity Score", [Avg Affinity Score]) ORDER BY [Avg Affinity Score] DESC
```

```text
CTN-01891 | 2822
CTN-00121 | 2616
CTN-01730 | 2357
CTN-00061 | 2321
CTN-00253 | 2288
CTN-00799 | 2194
CTN-00336 | 2193
CTN-01674 | 2171
CTN-01738 | 2165
CTN-01766 | 2164
CTN-00827 | 2131
CTN-00479 | 2108
CTN-00232 | 2093
CTN-00008 | 2077
... 1998 rows, last: CTN-01577 | 29.45
```

### Viewer-content pairs by plan tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[plan_tier], "Affinity Pairs", [Affinity Pairs]) ORDER BY [Affinity Pairs] DESC
```

```text
basic | 6106
premium | 4531
free | 3677
```

### Affinity score by diversity and plan tier

```dax
EVALUATE SUMMARIZECOLUMNS('gold_user_segments'[content_diversity], 'gold_user_segments'[plan_tier], "Avg Affinity Score", [Avg Affinity Score])
```

```text
4 | basic | 755.9
8 | basic | 880.8
1 | basic | 736.4
5 | basic | 747.9
9 | basic | 720.2
2 | basic | 737.5
6 | basic | 757
10 | basic | 670.8
3 | basic | 757.8
7 | basic | 795.4
4 | premium | 737.8
8 | premium | 681.1
1 | premium | 737.9
5 | premium | 779
... 31 rows, last: 11 | free | 751.5
```

## Page: Viewer retention worklist
