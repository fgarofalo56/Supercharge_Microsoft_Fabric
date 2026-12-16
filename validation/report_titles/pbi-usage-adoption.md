# Report titles: Power BI Usage & Adoption

Checked on 2026-12-15 against the deployed semantic model (`pbi-usage-adoption_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Daily and weekly active users rise through the period

### Headline measures

```dax
EVALUATE ROW("Report Views", [Report Views], "Peak Daily Active Users", [Peak Daily Active Users], "Avg Weekly Active Users", [Avg Weekly Active Users], "Total CU Seconds", [Total CU Seconds])
```

```text
10273 | 150 | 97 | 2.971e+06
```

### Daily users rise every day

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pbi_daily_active_users'[activity_date], "Peak Daily Active Users", [Peak Daily Active Users]) ORDER BY 'gold_pbi_daily_active_users'[activity_date]
```

```text
2026-11-01T00:00:00 | 30
2026-11-02T00:00:00 | 34
2026-11-03T00:00:00 | 38
2026-11-04T00:00:00 | 43
2026-11-05T00:00:00 | 47
2026-11-06T00:00:00 | 51
2026-11-07T00:00:00 | 55
2026-11-08T00:00:00 | 59
2026-11-09T00:00:00 | 62
2026-11-10T00:00:00 | 67
2026-11-11T00:00:00 | 70
2026-11-12T00:00:00 | 74
2026-11-13T00:00:00 | 78
2026-11-14T00:00:00 | 82
... 31 rows, last: 2026-12-01T00:00:00 | 150
```

### Weekly users rise

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pbi_weekly_adoption'[week_start], "Avg Weekly Active Users", [Avg Weekly Active Users]) ORDER BY 'gold_pbi_weekly_adoption'[week_start]
```

```text
2026-10-26T00:00:00 | 30
2026-11-02T00:00:00 | 59
2026-11-09T00:00:00 | 86
2026-11-16T00:00:00 | 114
2026-11-23T00:00:00 | 143
2026-11-30T00:00:00 | 150
```

### Report views by report

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pbi_report_views'[report_name], "Report Views", [Report Views]) ORDER BY [Report Views] DESC
```

```text
Executive Report 1 | 460
Customer Report 4 | 459
Operations Report 3 | 457
Customer Report 1 | 452
Executive Report 4 | 447
Customer Report 3 | 445
Finance Report 1 | 442
Finance Report 3 | 440
Operations Report 2 | 439
Data Report 4 | 436
Data Report 3 | 436
Customer Report 2 | 434
Data Report 2 | 432
Operations Report 1 | 430
... 24 rows, last: Sales Report 4 | 373
```

### Capacity use by workspace

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pbi_capacity_by_workspace'[workspace_name], "Total CU Seconds", [Total CU Seconds]) ORDER BY [Total CU Seconds] DESC
```

```text
Operations Hub | 5.424e+05
Data Science Lab | 5.151e+05
Executive Dashboards | 4.895e+05
Customer Insights | 4.827e+05
Sales Analytics | 4.732e+05
Finance Reporting | 4.685e+05
```

## Page: Operations Hub has the most throttling time of six workspaces

### Views vs capacity use by workspace

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pbi_capacity_by_workspace'[workspace_name], "x", [Report Views], "y", [Total CU Seconds]) ORDER BY [y] DESC
```

```text
Operations Hub | 1744 | 5.424e+05
Data Science Lab | 1693 | 5.151e+05
Executive Dashboards | 1751 | 4.895e+05
Customer Insights | 1790 | 4.827e+05
Sales Analytics | 1576 | 4.732e+05
Finance Reporting | 1719 | 4.685e+05
```

### Throttling time is highest in Operations Hub

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pbi_capacity_by_workspace'[workspace_name], "Report Views", [Report Views], "Total CU Seconds", [Total CU Seconds], "Throttling Seconds", [Throttling Seconds], "Capacity Operations", [Capacity Operations])
```

```text
Finance Reporting | 1719 | 4.685e+05 | 763.8 | 1658
Customer Insights | 1790 | 4.827e+05 | 1047 | 1733
Operations Hub | 1744 | 5.424e+05 | 1503 | 1659
Data Science Lab | 1693 | 5.151e+05 | 1058 | 1644
Sales Analytics | 1576 | 4.732e+05 | 953.2 | 1624
Executive Dashboards | 1751 | 4.895e+05 | 1118 | 1682
```

## Page: Report and workspace worklist
