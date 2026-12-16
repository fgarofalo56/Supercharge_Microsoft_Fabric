# Report titles: Program Command Center

Checked on 2026-12-15 against the deployed semantic model (`program-command-center_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Project Meadow has the largest spend; three of 12 programs are over budget

### Headline measures

```dax
EVALUATE ROW("Total Spend", [Total Spend], "Total Budget", [Total Budget], "Budget Used %", [Budget Used %], "Programs Over Budget", [Programs Over Budget])
```

```text
5.995e+05 | 7.7e+05 | 0.7786 | 3
```

### Daily cloud spend by provider

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_daily_spend'[usage_date], 'gold_program_daily_spend'[provider], "Cloud Spend", [Cloud Spend]) ORDER BY 'gold_program_daily_spend'[usage_date]
```

```text
2026-11-01T00:00:00 | GCP | 7245
2026-11-01T00:00:00 | AZURE | 3917
2026-11-01T00:00:00 | AWS | 8091
2026-11-02T00:00:00 | GCP | 7198
2026-11-02T00:00:00 | AZURE | 3962
2026-11-02T00:00:00 | AWS | 8324
2026-11-03T00:00:00 | AZURE | 4082
2026-11-03T00:00:00 | GCP | 7156
2026-11-03T00:00:00 | AWS | 8119
2026-11-04T00:00:00 | AWS | 8148
2026-11-04T00:00:00 | GCP | 7176
2026-11-04T00:00:00 | AZURE | 4068
2026-11-05T00:00:00 | GCP | 7455
2026-11-05T00:00:00 | AWS | 7922
... 93 rows, last: 2026-12-01T00:00:00 | AZURE | 4074
```

### Meadow has the top spend and budget

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_spend_vs_budget'[program_name], "Total Spend", [Total Spend], "Total Budget", [Total Budget]) ORDER BY [Total Spend] DESC
```

```text
Project Meadow | 8.458e+04 | 1.157e+05
Project Kestrel | 7.122e+04 | 9.875e+04
Project Cedar | 7.118e+04 | 9.978e+04
Project Prism | 6.132e+04 | 7.949e+04
Project Lantern | 5.733e+04 | 8.538e+04
Project Ember | 5.076e+04 | 7.071e+04
Project Juniper | 5.063e+04 | 6.497e+04
Project Harbor | 4.551e+04 | 6.374e+04
Project Granite | 4.307e+04 | 3.118e+04
Project Fjord | 2.749e+04 | 2.289e+04
Project Dune | 2.256e+04 | 1.732e+04
Project Alder | 1.385e+04 | 2.009e+04
```

### Spend by cloud provider

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_daily_spend'[provider], "Cloud Spend", [Cloud Spend]) ORDER BY [Cloud Spend] DESC
```

```text
AWS | 2.483e+05
GCP | 2.266e+05
AZURE | 1.246e+05
```

### ws_meadow leads CU hours

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_fabric_cu'[workspace_name], "Fabric CU Hours", [Fabric CU Hours]) ORDER BY [Fabric CU Hours] DESC
```

```text
ws_meadow | 3615
ws_fjord | 3308
ws_alder | 3158
ws_granite | 2760
ws_dune | 2756
ws_cedar | 2318
ws_harbor | 2237
ws_kestrel | 2129
ws_lantern | 2090
ws_prism | 2066
ws_ember | 1793
ws_juniper | 1257
```

### Scale has most programs

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_summary'[stage], "Programs", [Programs]) ORDER BY [Programs] DESC
```

```text
Scale | 4
Pilot | 3
Discovery | 2
Sustain | 2
Intake | 1
```

## Page: Over-budget programs sit in the Intake, Discovery and Scale stages

### Budget vs spend by program

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_summary'[program_name], "x", [Total Budget], "y", [Total Spend]) ORDER BY [y] DESC
```

```text
Project Meadow | 1.157e+05 | 8.458e+04
Project Kestrel | 9.875e+04 | 7.122e+04
Project Cedar | 9.978e+04 | 7.118e+04
Project Prism | 7.949e+04 | 6.132e+04
Project Lantern | 8.538e+04 | 5.733e+04
Project Ember | 7.071e+04 | 5.076e+04
Project Juniper | 6.497e+04 | 5.063e+04
Project Harbor | 6.374e+04 | 4.551e+04
Project Granite | 3.118e+04 | 4.307e+04
Project Fjord | 2.289e+04 | 2.749e+04
Project Dune | 1.732e+04 | 2.256e+04
Project Alder | 2.009e+04 | 1.385e+04
```

### Budget used by stage and primary cloud

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_summary'[stage], 'gold_program_summary'[primary_cloud], "Budget Used %", [Budget Used %])
```

```text
Pilot | AWS | 0.7108
Scale | AWS | 0.714
Intake | GCP | 1.201
Discovery | GCP | 1.381
Scale | GCP | 0.7392
Sustain | GCP | 0.6893
Discovery | AZURE | 0.718
Scale | AZURE | 1.303
Sustain | AZURE | 0.7793
```

## Page: Three programs are over budget: Granite, Dune and Fjord

### Granite, Dune and Fjord are over budget

```dax
EVALUATE SUMMARIZECOLUMNS('gold_program_summary'[program_name], "Budget Remaining", [Budget Remaining]) ORDER BY [Budget Remaining] DESC
```

```text
Project Meadow | 3.114e+04
Project Cedar | 2.86e+04
Project Lantern | 2.805e+04
Project Kestrel | 2.753e+04
Project Ember | 1.994e+04
Project Harbor | 1.823e+04
Project Prism | 1.816e+04
Project Juniper | 1.434e+04
Project Alder | 6241
Project Fjord | -4597
Project Dune | -5241
Project Granite | -1.189e+04
```
