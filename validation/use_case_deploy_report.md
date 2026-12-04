# Use-case demo deployment validation report

**Date:** 2026-12-01 · **Branch:** `prp/use-case-demo-deployments` @ `d87c2b7` · **PRP:** `PRPs/active/use-case-demo-deployments.md` (AC9)

Produced by `python -m scripts.demo_deploy validate --all`, run against the operator's demo tenant after every use case had been deployed with `python -m scripts.demo_deploy deploy <id>`. Tenant, workspace and item IDs are deliberately left out of this report.

## Results (19/19 green)

| use case                             | pipeline     | gold rows | model refresh | DAX       | report | agent |
|--------------------------------------|--------------|-----------|---------------|-----------|--------|-------|
| agricultural-analytics               | OK Completed | OK 1,787  | OK Completed  | OK 1 rows | OK     | OK    |
| antitrust-analytics                  | OK Completed | OK 16     | OK Completed  | OK 1 rows | OK     | OK    |
| casino                               | OK Completed | OK 30,266 | OK Completed  | OK 1 rows | OK     | OK    |
| commercial-healthcare-operations     | OK Completed | OK 5,025  | OK Completed  | OK 1 rows | OK     | OK    |
| energy-grid-analytics                | OK Completed | OK 15,039 | OK Completed  | OK 1 rows | OK     | OK    |
| environmental-compliance-analytics   | OK Completed | OK 25,114 | OK Completed  | OK 1 rows | OK     | OK    |
| federal-justice-analytics            | OK Completed | OK 1,095  | OK Completed  | OK 1 rows | OK     | OK    |
| financial-fraud-detection            | OK Completed | OK 20,636 | OK Completed  | OK 1 rows | OK     | OK    |
| insurance-claims-analytics           | OK Completed | OK 5,124  | OK Completed  | OK 1 rows | OK     | OK    |
| manufacturing-predictive-maintenance | OK Completed | OK 12,375 | OK Completed  | OK 1 rows | OK     | OK    |
| media-audience-analytics             | OK Completed | OK 20,541 | OK Completed  | OK 1 rows | OK     | OK    |
| natural-resources-analytics          | OK Completed | OK 88     | OK Completed  | OK 1 rows | OK     | OK    |
| pharma-clinical-trials               | OK Completed | OK 1,550  | OK Completed  | OK 1 rows | OK     | OK    |
| retail-demand-forecasting            | OK Completed | OK 23,892 | OK Completed  | OK 1 rows | OK     | OK    |
| small-business-lending-analytics     | OK Completed | OK 1,374  | OK Completed  | OK 1 rows | OK     | OK    |
| telecom-churn-network                | OK Completed | OK 22,633 | OK Completed  | OK 1 rows | OK     | OK    |
| transportation-safety-analytics      | OK Completed | OK 70     | OK Completed  | OK 1 rows | OK     | OK    |
| tribal-health-analytics              | OK Completed | OK 5,030  | OK Completed  | OK 1 rows | OK     | OK    |
| weather-climate-analytics            | OK Completed | OK 2,114  | OK Completed  | OK 1 rows | OK     | OK    |

Column meanings:

- **pipeline:** the last run of the use case's bronze→silver→gold DataPipeline.
- **gold rows:** the sum of `COUNT(*)` over the model's gold tables, read through the gold lakehouse SQL endpoint. Every table is > 0.
- **model refresh:** the Direct Lake (on SQL) semantic model refresh.
- **DAX:** the manifest's smoke query, run through `executeQueries`.
- **report:** Power BI `GET reports/{id}` returns 200, and the report is bound to the model.
- **agent:** the published Data Agent's `getDefinition` round-trips with all of the model's gold tables selected.

## Idempotency (AC1)

Four use cases were deployed a second time over tables written by an earlier deploy: tribal-health-analytics, commercial-healthcare-operations, pharma-clinical-trials and manufacturing-predictive-maintenance. Every redeploy completed (`rc=0`), and bronze row counts equal the rows generated for that deploy, so nothing was duplicated:

| use case | rows generated (ingested files) | rows in lh_bronze |
|---|---:|---:|
| tribal-health-analytics | 5,000 | 5,000 |
| commercial-healthcare-operations | 5,000 (admissions) | 5,000 |
| pharma-clinical-trials | 7,000 | 7,000 |
| manufacturing-predictive-maintenance | 21,000 | 21,000 |

Locally, `python -m scripts.demo_deploy local-run <id> --rerun` rewrites every table to a stale layout, then reruns the chain. It returned identical gold counts for casino, federal-justice-analytics and manufacturing-predictive-maintenance.

## Demo Hub (AC11)

All 19 use cases are registered in the operator's Fabric Demo Hub, in a "Repo Use Cases" section; all 19 are **Ready**. Each card carries 2–3 sample questions that were actually asked of its Data Agent and returned data-backed answers. Every card's report, agent, model, lakehouse and workspace link was checked against the live item ids. The section was verified in a browser, and the casino report deep link opened and rendered.
