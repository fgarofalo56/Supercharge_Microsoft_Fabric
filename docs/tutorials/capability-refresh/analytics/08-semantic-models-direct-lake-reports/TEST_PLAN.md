# 08: Test Plan, Semantic Models and Direct Lake: Modes, PBIP/TMDL Dev Loop, Distribution and Report Authoring

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is a simulation of documented rules. Sections 2 and 3 are unexecuted procedures; no result below is evidence of Fabric behaviour until you record it.

Walkthrough: [README.md](README.md)

## 1. Local deterministic validation

Run from the repository root. Working directory: `<repo-root>`.

- [ ] `export FABRIC_POC_HASH_SALT=<any-local-string>`
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py` -> exit 0, prints `PREFLIGHT OK for semantic-models-direct-lake-reports (no network calls were made)`.
- [ ] With the salt unset, `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py` -> exit 1 and prints `PREFLIGHT FAILED` naming `FABRIC_POC_HASH_SALT`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/sample_inputs/generated` -> exit 0, `wrote 5 files to <out> (89277 bytes, seed=8)`.
- [ ] Re-run the generator with `--out <second-dir>`; `manifest.json` is byte-identical (seeded, deterministic).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/local_validation.py` -> exit 0; 24 `PASS`, 0 `FAIL`; last line `LOCAL VALIDATION OK (simulation only; not executed in Fabric)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py` (default dry run) -> exit 0; prints `DRY RUN (no network calls)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py --execute` -> exit 2 and prints that `--scope-file` is required.
- [ ] Fixtures under `sample_inputs/generated/` stay under 200 KB in total.

Selected expected output:

```text
PASS sales_fact has 2000 rows (got 2000)
INFO total amount: 182760.88; by category: {'beverage': 44745.77, 'food': 70271.39, 'retail': 67743.72}
PASS sql_view: directquery-fallback
LOCAL VALIDATION OK (simulation only; not executed in Fabric)
```

## 2. Portal manual validation

Record the observed value next to each box. A preview item must be labelled preview in anything you publish. *Docs only* rows have nothing to tick except confirming the label.

- [ ] `analytics-spark-excel-onelake-get-data` (Public preview, Portal): In Excel for Windows choose Get Data > OneLake catalog and pick `fact_sales`. Expect: The table loads 2,000 rows.
- [ ] `analytics-pbi-direct-lake-on-onelake` (GA, Local+Portal): Local: scenarios `onelake_small` -> direct-lake and `onelake_rows_over_f64` -> error. Portal: step 4. Expect: Model queries succeed with storage mode Direct Lake; exceeding a guardrail fails the refresh instead of falling back.
- [ ] `analytics-pbi-direct-lake-on-sql-fallback` (GA, Local+Portal): Local: nine scenarios (small, view, RLS, DirectLakeOnly, rows over F64, files over F2 and at the F2 limit). Portal: step 5. Expect: `sql_view` and `sql_rls` -> directquery-fallback; `sql_view_directlakeonly` -> error; 1,001 files on F2 -> fallback, 1,000 -> direct-lake.
- [ ] `analytics-pbi-direct-lake-m-parameters-pipelines` (Public preview, Docs only unless the tenant is approved for preview): On a preview tenant bind a parameter to the lakehouse and promote through a pipeline stage. Expect: The Test stage model reads the Test lakehouse's 2,000 rows.
- [ ] `analytics-pbi-direct-lake-pbip-remote-modeling` (Public preview, Portal): Open the remote model in Desktop, save as PBIP, commit to a test Git repo you own. Expect: The repo holds `definition/` TMDL files; no direct publish button for Direct Lake.
- [ ] `analytics-pbi-tmdl-view` (GA, Local+Portal): Local: the deterministic TMDL rendering check. Portal: step 6 in Desktop (GA) or web (preview). Expect: A measure `Total Sales` returns 182,760.88 for the fixture (seed 8).
- [ ] `analytics-pbi-semantic-views` (Public preview, Docs only unless the tenant is approved for preview): Follow the feature page on a preview tenant. Expect: The published model is read-only and inherits lakehouse permissions.
- [ ] `analytics-pbi-semantic-model-auto-description` (Public preview, Docs only unless the tenant is approved for preview): On a Copilot-enabled preview tenant generate a description for the demo model. Expect: A description appears in the catalog details; review it before keeping it.
- [ ] `analytics-pbi-composite-models` (GA, Local+Portal): Local: five table-mode combinations. Portal: step 5 and the composite-models feature page. Expect: `directlake_sql` + `directquery` and `directlake_sql` + `dual` rejected; the others allowed.
- [ ] `analytics-pbi-dax-user-defined-functions` (GA, Docs only): Use the feature page `dax-user-defined-functions.md`; no snippet is reproduced here. Expect: Per the feature page.
- [ ] `analytics-pbi-org-apps` (GA, Portal): Create an org app with two audiences and add the demo report. Expect: Each audience sees only its pages; local check: 1 and 25 audiences allowed, 26 rejected.
- [ ] `analytics-pbi-org-apps-nov-2026` (GA, Docs only): Do not demonstrate; re-check the monthly update before any demo. Expect: Nothing to observe.
- [ ] `analytics-pbi-visual-style-presets-slicers-accessibility` (GA, Portal): Apply a preset and a list slicer to the sales report. Expect: Formatting changes appear; keyboard navigation works on the slicer.
- [ ] `analytics-pbi-report-authoring-preview-items` (Public preview, Docs only unless the tenant is approved for preview): Enable the preview in Desktop and add a card trend chart. Expect: Trend line shows daily amount; label the report as preview.
- [ ] `analytics-pbi-paginated-reports` (GA, Portal): Build a one-page paginated report over the model in the web editor. Expect: A tabular page totals 182,760.88 across the outlets.
- [ ] `analytics-pbi-scorecards-metrics` (GA, Portal): Create a scorecard with one metric (total sales). Expect: The metric status reflects your target; it is absent from the org app.
- [ ] `analytics-pbi-onedrive-sharepoint-integration` (GA, Portal): Place a PBIX in a SharePoint library you own and open it. Expect: The file renders in the service view.
- [ ] `analytics-pbi-azure-maps-sovereign` (GA, Docs only): Documentation only; see the US Government feature page. Expect: No claim made; nothing to observe.
- [ ] `analytics-pbi-power-query-new-experience` (Public preview, Portal): Enable the toggle in Desktop and open the Query editor. Expect: The new editor opens; label as preview.
- [ ] `analytics-pbi-visual-calculations-custom-totals` (GA, Portal): Add a visual calculation `Running total` and set a matrix total to Average. Expect: The running total ends at the table total; the total row shows the average.
- [ ] `analytics-pbi-input-slicer` (GA, Portal): Add an input slicer on `amount`. Expect: Entering a value filters the visuals.
- [ ] `analytics-pbi-modern-visual-defaults-themes` (GA, Portal): Switch the theme and observe the formatting pane. Expect: Defaults apply to new visuals.
- [ ] `analytics-pbi-connectivity-previews` (Public preview, Docs only unless the tenant is approved for preview): Enable the previews in Desktop options and connect to the demo lakehouse. Expect: The connector lists the lakehouse tables.
- [ ] `analytics-pbi-direct-lake-calculated-columns-tables` (Public preview, Docs only unless the tenant is approved for preview): On a preview tenant add a calculated column; prefer notebook-computed Gold columns for production. Expect: The column evaluates; the model stays Direct Lake.
- [ ] `analytics-pbi-approx-distinct-string-index-fulltext` (Public preview, Docs only unless the tenant is approved for preview): Use only the approximate distinct count if available; compare to the exact count. Expect: Exact distinct `cashier_hash` is 40; the approximate value is close but not asserted equal.
- [ ] `analytics-pbi-web-modeling-copilot-settings-pane` (Public preview, Docs only unless the tenant is approved for preview): Open the web editor and the settings pane. Expect: Settings load; label preview items as preview.
- [ ] `analytics-pbi-copilot-in-reports` (GA, Portal): On a Copilot-enabled capacity open a report and request a summary. Expect: A summary is produced; verify numbers against the 182,760.88 total, never trust unchecked.
- [ ] `analytics-pbi-report-ribbon-on-object-web` (Public preview, Portal): Edit a report on the web. Expect: Design ribbon present; preview items labelled.
- [ ] `analytics-pbi-subscriptions-export` (Public preview, Docs only unless the tenant is approved for preview): Subscribe yourself to the report; do not rely on org app subscriptions. Expect: A subscription email arrives; no export-limit claim.
- [ ] `analytics-pbi-teams-sharepoint-outlook` (GA, Portal): Add the report as a Teams tab and a SharePoint embed. Expect: The report renders in both.
- [ ] `analytics-pbi-mobile-apps` (GA, Portal): Open the org app on a mobile device. Expect: Audience content renders; page indicator may be absent.
- [ ] `analytics-pbi-azure-maps-visual-updates` (GA, Portal): Add the map visual with `outlet_name`. Expect: Markers render for the 8 outlets (if geographic data is supplied).
- [ ] `analytics-pbi-pbip-pbir-default-ga` (GA, Local+Portal): Local: TMDL rendering is deterministic. Portal: save a report as PBIP and inspect the folder. Expect: The PBIP holds a `*.Report` and `*.SemanticModel` folder with PBIR files.
- [ ] `analytics-pbi-odbc-to-adbc-transition` (GA, Docs only): Documentation only; validate your connector in a test report before the default changes. Expect: No observation scripted.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric (as of 2026-12-04).** No result exists. Do not mark any box until a human has run it in an approved tenant.

Prerequisites:

- [ ] A written approval naming the workspace, the Fabric capacity and a budget cap; recorded in a scope JSON file (`workspace_id`, `capacity_name`, `budget_usd`, `approved_by`, plus the group-specific id the script names).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py --scope-file <path-to-scope.json>` exits 0.
- [ ] Signed in with an identity that has the minimal permissions in the README (Azure CLI, Visual Studio Code or a managed identity); no secret on the command line.

Approved-scope run (only after the approval above):

- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py` first, and review the planned operations.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py --execute --scope-file <path-to-scope.json>` -> exit 0 or a clear stop message; polling is bounded (`--max-polls`, default 20).
- [ ] Open `temp/fabric-capability-refresh/item4b/created_resources.json` (the state file) and confirm it lists every id created.

Manual checks after the smoke run:

- [ ] The resources created exist in the approved workspace only.
- [ ] Capacity usage in the Capacity Metrics app stays within the approved budget.
- [ ] Cleanup done by recorded id (README cleanup section); nothing deleted by wildcard.

Evidence to attach when it is eventually run: tenant, region, SKU, date, scope file name (not its secrets), outputs, and any deviation from the README expectations.
