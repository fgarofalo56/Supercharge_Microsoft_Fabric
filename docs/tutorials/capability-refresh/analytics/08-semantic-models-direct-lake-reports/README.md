# 08: Semantic Models and Direct Lake: Modes, PBIP/TMDL Dev Loop, Distribution and Report Authoring

![Status](https://img.shields.io/badge/Status-Authored%2C%20not%20executed%20in%20Fabric-orange) ![Group](https://img.shields.io/badge/Bundle-Analytics-blue) ![Rows](https://img.shields.io/badge/Capability%20rows-34-informational)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    This walkthrough was authored from Microsoft Learn and the repository's capability matrix. No step has been run against a Fabric tenant by this repository. The local scripts are a **simulation of documented rules** and prove nothing about service behaviour. A feature page's Complete badge is neither product availability nor execution evidence.

!!! note "Local simulation versus Fabric"
    Steps marked **LOCAL** run on your machine with Python and pandas and never touch Fabric. Steps marked **FABRIC** or **PORTAL** need an approved workspace and capacity. Expected observations are written next to each; record yours in `TEST_PLAN.md` and treat any difference as a finding.

**Test plan:** [TEST_PLAN.md](TEST_PLAN.md) | **Scripts:** `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/`

## 🎯 Business use case

A casino resort's food, beverage and retail finance team publishes a semantic model over synthetic sales (2,000 sales lines, 8 outlets, 40 hashed cashier ids, no PII). They need to choose Direct Lake on OneLake versus Direct Lake on the SQL analytics endpoint, understand exactly when queries fall back to DirectQuery, work on the model as TMDL in a PBIP project, and ship reports through org apps.

Related use-case page: [Retail demand forecasting](../../../../use-cases/retail-demand-forecasting.md).

## ✅ Availability (as of 2026-12-04)

Labels come from the capability matrix (`docs/validation/fabric-capability-coverage.yaml`). Never present a preview item as generally available, and never run a roadmap or unconfirmed item.

| Row id | Availability | Mode | Caveat |
|---|---|---|---|
| `analytics-spark-excel-onelake-get-data` | Public preview | Portal | Public preview; Excel for Windows. |
| `analytics-pbi-direct-lake-on-onelake` | GA | Local+Portal | GA by absence of a preview marking. Fabric capacity only; no gateways; no DirectQuery fallback; OneLake security replaces SQL endpoint security. |
| `analytics-pbi-direct-lake-on-sql-fallback` | GA | Local+Portal | GA. Single Fabric data source; falls back for SQL views, SQL granular security and guardrail breaches unless the behavior is DirectLakeOnly. |
| `analytics-pbi-direct-lake-m-parameters-pipelines` | Public preview | Docs only unless the tenant is approved for preview | Public preview; data source rules are unsupported for Direct Lake on OneLake, so M parameters are the path. |
| `analytics-pbi-direct-lake-pbip-remote-modeling` | Public preview | Portal | Public preview; publishing directly from Desktop is not available; publish through the Fabric source-control integration; use a private remote model per developer. |
| `analytics-pbi-tmdl-view` | GA | Local+Portal | Desktop GA; web is public preview and does not persist scripts; initial workspace-to-Git connection omits saved TMDL scripts. |
| `analytics-pbi-semantic-views` | Public preview | Docs only unless the tenant is approved for preview | Public preview; lakehouses only; generated model is read-only (no XMLA, no Desktop remote modeling). |
| `analytics-pbi-semantic-model-auto-description` | Public preview | Docs only unless the tenant is approved for preview | Public preview (Copilot prerequisites); What's new calls it Auto-Description, the article calls it Auto-Summary. |
| `analytics-pbi-composite-models` | GA | Local+Portal | GA. Direct Lake on SQL cannot be composite with DirectQuery or Dual; Direct Lake on OneLake can combine with Import (web modeling) and DirectQuery (XMLA tools). |
| `analytics-pbi-dax-user-defined-functions` | GA | Docs only | Marked GA in the matrix, but the matrix lane did not verify the stage against an official source; treat the label as unverified. |
| `analytics-pbi-org-apps` | GA | Portal | GA. Audiences up to 25; coexists with workspace apps; scorecards cannot be included; no custom-visual SSO. |
| `analytics-pbi-org-apps-nov-2026` | GA | Docs only | The 'Apps page updates' item is Coming soon: roadmap-like, not runnable. |
| `analytics-pbi-visual-style-presets-slicers-accessibility` | GA | Portal | GA items; card trend charts, Gantt, table/matrix filter action buttons are Preview (see the preview row). |
| `analytics-pbi-report-authoring-preview-items` | Public preview | Docs only unless the tenant is approved for preview | Public preview. |
| `analytics-pbi-paginated-reports` | GA | Portal | GA; no subscriptions in org apps. |
| `analytics-pbi-scorecards-metrics` | GA | Portal | GA; scorecards cannot be included in org apps. |
| `analytics-pbi-onedrive-sharepoint-integration` | GA | Portal | GA. |
| `analytics-pbi-azure-maps-sovereign` | GA | Docs only | Sovereign clouds; commercial documentation does not establish a FedRAMP posture for this repository. |
| `analytics-pbi-power-query-new-experience` | Public preview | Portal | Public preview. |
| `analytics-pbi-visual-calculations-custom-totals` | GA | Portal | GA (custom totals GA May 2026; earlier March 2026 custom totals were preview). |
| `analytics-pbi-input-slicer` | GA | Portal | GA (February 2026; numeric column support May 2026). |
| `analytics-pbi-modern-visual-defaults-themes` | GA | Portal | GA; earlier March to July 2026 rows were preview, the later GA rows supersede them. |
| `analytics-pbi-connectivity-previews` | Public preview | Docs only unless the tenant is approved for preview | Public preview. |
| `analytics-pbi-direct-lake-calculated-columns-tables` | Public preview | Docs only unless the tenant is approved for preview | Public preview; Direct Lake on OneLake only. Not supported on Direct Lake on SQL. |
| `analytics-pbi-approx-distinct-string-index-fulltext` | Public preview | Docs only unless the tenant is approved for preview | Public preview; 'Coming soon' items may not be available. |
| `analytics-pbi-web-modeling-copilot-settings-pane` | Public preview | Docs only unless the tenant is approved for preview | Mixed stages: Copilot in web modeling and the settings pane are preview. |
| `analytics-pbi-copilot-in-reports` | GA | Portal | GA within reports; narrative visual embedding is preview; standalone and app-scoped Copilot retire in January 2027. |
| `analytics-pbi-report-ribbon-on-object-web` | Public preview | Portal | Mixed: Design ribbon GA; the other two are preview. |
| `analytics-pbi-subscriptions-export` | Public preview | Docs only unless the tenant is approved for preview | Subscriptions for reports in org apps are preview or unconfirmed (sources differ); the Export to Excel row limit change is Coming soon, not shipped. |
| `analytics-pbi-teams-sharepoint-outlook` | GA | Portal | Teams tabs and SharePoint embedding GA; Outlook live sharing preview; Teams preview cards Coming soon. |
| `analytics-pbi-mobile-apps` | GA | Portal | GA; mobile page indicator is rolling out and flagged preview. |
| `analytics-pbi-azure-maps-visual-updates` | GA | Portal | GA; sovereign availability is a separate row. |
| `analytics-pbi-pbip-pbir-default-ga` | GA | Local+Portal | GA (September 2026); PBIR-Legacy reports convert on edit-and-save with a backup. |
| `analytics-pbi-odbc-to-adbc-transition` | GA | Docs only | GA; new drivers are available to validate before they become default. |

Feature pages (corrected in this refresh; this walkthrough does not override them):

- [Direct Lake](../../../../features/direct-lake.md)
- [Composite models](../../../../features/composite-models.md)
- [Semantic views and descriptions](../../../../features/semantic-model-views-and-descriptions.md)
- [TMDL and developer mode](../../../../features/tmdl-power-bi-developer-mode.md)

## 🔧 Prerequisites

| Need | Detail |
|---|---|
| Local | Python 3.11.5 or later, `pandas` and `pyyaml` from the repository requirements, run from the repository root |
| Region and SKU | Fabric capacity (F or P SKU) only for Direct Lake; no gateways. F64 guardrails: 5,000 Parquet files, 5,000 row groups, 1,500 million rows per table. F2 to F32: 1,000 files and row groups, 300 million rows. |
| License | Power BI Pro or PPU to author and share on non-F64 capacities; users on an F64 or larger capacity can consume with a Free license. Copilot items need the Copilot prerequisites; Microsoft 365 Copilot in Power BI needs a Microsoft 365 Copilot license. |
| Environment | `FABRIC_POC_HASH_SALT` set to any non-empty string for local runs (used to hash synthetic identifiers; never commit a real value) |
| Cloud approval | A scope file naming the approved workspace, capacity, budget and approver; only needed for `cloud_smoke.py --execute` |

### Tenant and workspace settings

- Users can create Fabric items; XMLA endpoint read/write enabled for DirectQuery-on-Direct-Lake composite edits through XMLA tools.
- Git integration and workspace-to-repository connection enabled for Direct Lake PBIP publishing.
- Copilot and AI tenant switches (only for the Copilot rows); org apps enabled for the audience.

### Authentication and minimal permissions

Local scripts need no credentials. `cloud_smoke.py` uses `DefaultAzureCredential` (your signed-in identity or a managed identity); no secret is stored in a file or typed on a command line.

| Task | Minimal permission |
|---|---|
| Create or edit a semantic model; TMDL web editing | Write permission on the model (workspace Contributor or higher) |
| Build reports and query the model | Build permission on the model |
| Refresh the model (`cloud_smoke.py --execute`) | Write permission on the model (`Dataset.ReadWrite.All` scope) |
| Org apps and audiences (up to 25) | Workspace Contributor or higher to author; audience members to read |
| Direct Lake on OneLake data security | OneLake security roles replace SQL endpoint security; users need OneLake read access |

## 🧪 Part A: LOCAL simulation (no Fabric)

All commands run from the repository root. Working directory: `<repo-root>`.

1. Set the salt (placeholder value; any non-empty string):

   ```bash
   export FABRIC_POC_HASH_SALT=<any-local-string>
   ```
2. Check the environment (no network calls). Expect exit 0 and `PREFLIGHT OK`:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py
   ```
3. Generate the deterministic inputs (seeded; reruns are byte-identical; output is not committed):

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/sample_inputs/generated
   ```
   Expect `wrote 5 files to <out> (89277 bytes, seed=8)`.
4. Run the local assertions. Expect exit 0:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/local_validation.py
   ```
   Expect 24 `PASS` lines, no `FAIL`, ending with the last line below. Selected expected lines:

   ```text
   PASS sales_fact has 2000 rows (got 2000)
   INFO total amount: 182760.88; by category: {'beverage': 44745.77, 'food': 70271.39, 'retail': 67743.72}
   PASS sql_view: directquery-fallback
   LOCAL VALIDATION OK (simulation only; not executed in Fabric)
   ```

## ☁️ Part B: FABRIC and PORTAL steps (approved scope only)

Run these only in a workspace and capacity you have approved in writing. Replace every `<placeholder>` with your own value; record the id of everything you create (cleanup uses those ids only).

1. **Create the lakehouse tables (Fabric portal).** Upload `sales_fact.csv` and `dim_outlet.csv` to `lh_gold` `Files/landing/`, load them as Delta tables `fact_sales` (2,000 rows) and `dim_outlet` (8 rows). Record `<workspace-id>` and `<lakehouse-id>`.
2. **Verify row counts (SQL analytics endpoint).**

   ```sql
   SELECT COUNT(*) AS fact_rows FROM dbo.fact_sales;     -- expect 2000
   SELECT SUM(amount) AS total_amount FROM dbo.fact_sales; -- expect 182760.88 (seed 8)
   ```
3. **Create the semantic models.** In the lakehouse choose New semantic model (Direct Lake on OneLake) with both tables and relationship `fact_sales[outlet_id]` to `dim_outlet[outlet_id]`; create a second model through the SQL analytics endpoint (Direct Lake on SQL). Record each model id.
4. **Direct Lake on OneLake check.** Open the OneLake model in the web editor; read the storage mode of each table. Expect Direct Lake and no `DirectLakeBehavior` fallback option.
5. **Direct Lake on SQL and fallback.** On the SQL model read `DirectLakeBehavior` (Automatic by default). Create a SQL view over `fact_sales`, add it to the model, and query it; with Automatic expect DirectQuery fallback, and with `DirectLakeOnly` expect an error. Use DAX query tracing or Performance Analyzer to see the mode. Composite check: try adding a DirectQuery table to the SQL model and expect rejection.
6. **TMDL view (Desktop).** Documented syntax; apply in TMDL view and run:

   ```
   table fact_sales
   	column sale_id
   		dataType: int64
   		sourceColumn: sale_id
   	column amount
   		dataType: double
   		sourceColumn: amount
   	measure 'Total Sales' = SUM(fact_sales[amount])
   ```

   Expect `Total Sales` = 182,760.88. This snippet is documented syntax only; the real model already carries these objects, so run it against a scratch copy.
7. **Report authoring and distribution (portal only).** Build a one-page report; try the visual features listed in the row sections (label every preview item); create an org app with up to 25 audiences; add a paginated report and a scorecard where noted.
8. **Optional refresh (approved scope only).** `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py` prints the one enhanced-refresh call; `--execute` needs `--scope-file`.

The dry-run scripted equivalent is `python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py` (prints the planned REST calls and portal steps, makes no network calls). `--execute --scope-file <path-to-scope.json>` is only for an approved tenant; the scope file must name `workspace_id`, `capacity_name`, `budget_usd` and `approved_by`.

## 🔎 Row-by-row sections and verification

Every capability row has one section: what it is, how to verify it, and what you should observe. **Local** results come from Part A; **Portal** results from Part B. Anything marked *Docs only* has no runnable step here.

### `analytics-spark-excel-onelake-get-data`

- **Availability:** Public preview. **Mode:** Portal. Public preview; Excel for Windows.
- **What:** Load OneLake data in Excel with the OneLake catalog and the modern Get Data experience.
- **Verify:** In Excel for Windows choose Get Data > OneLake catalog and pick `fact_sales`.
- **Expect:** The table loads 2,000 rows.

### `analytics-pbi-direct-lake-on-onelake`

- **Availability:** GA. **Mode:** Local+Portal. GA by absence of a preview marking. Fabric capacity only; no gateways; no DirectQuery fallback; OneLake security replaces SQL endpoint security.
- **What:** Direct Lake on OneLake reads Delta tables with no SQL endpoint dependency and never falls back.
- **Verify:** Local: scenarios `onelake_small` -> direct-lake and `onelake_rows_over_f64` -> error. Portal: step 4.
- **Expect:** Model queries succeed with storage mode Direct Lake; exceeding a guardrail fails the refresh instead of falling back.

### `analytics-pbi-direct-lake-on-sql-fallback`

- **Availability:** GA. **Mode:** Local+Portal. GA. Single Fabric data source; falls back for SQL views, SQL granular security and guardrail breaches unless the behavior is DirectLakeOnly.
- **What:** Direct Lake on the SQL analytics endpoint with the `DirectLakeBehavior` property (Automatic or DirectLakeOnly).
- **Verify:** Local: nine scenarios (small, view, RLS, DirectLakeOnly, rows over F64, files over F2 and at the F2 limit). Portal: step 5.
- **Expect:** `sql_view` and `sql_rls` -> directquery-fallback; `sql_view_directlakeonly` -> error; 1,001 files on F2 -> fallback, 1,000 -> direct-lake.

### `analytics-pbi-direct-lake-m-parameters-pipelines`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview; data source rules are unsupported for Direct Lake on OneLake, so M parameters are the path.
- **What:** Parameterize the Direct Lake source for deployment pipelines.
- **Verify:** On a preview tenant bind a parameter to the lakehouse and promote through a pipeline stage.
- **Expect:** The Test stage model reads the Test lakehouse's 2,000 rows.

### `analytics-pbi-direct-lake-pbip-remote-modeling`

- **Availability:** Public preview. **Mode:** Portal. Public preview; publishing directly from Desktop is not available; publish through the Fabric source-control integration; use a private remote model per developer.
- **What:** Edit a Direct Lake model from Power BI Desktop as a PBIP project.
- **Verify:** Open the remote model in Desktop, save as PBIP, commit to a test Git repo you own.
- **Expect:** The repo holds `definition/` TMDL files; no direct publish button for Direct Lake.

### `analytics-pbi-tmdl-view`

- **Availability:** GA. **Mode:** Local+Portal. Desktop GA; web is public preview and does not persist scripts; initial workspace-to-Git connection omits saved TMDL scripts.
- **What:** Script and edit the model as TMDL.
- **Verify:** Local: the deterministic TMDL rendering check. Portal: step 6 in Desktop (GA) or web (preview).
- **Expect:** A measure `Total Sales` returns 182,760.88 for the fixture (seed 8).

### `analytics-pbi-semantic-views`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview; lakehouses only; generated model is read-only (no XMLA, no Desktop remote modeling).
- **What:** YAML semantic views in a lakehouse; publishing creates a managed read-only Direct Lake on OneLake model.
- **Verify:** Follow the feature page on a preview tenant.
- **Expect:** The published model is read-only and inherits lakehouse permissions.

### `analytics-pbi-semantic-model-auto-description`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview (Copilot prerequisites); What's new calls it Auto-Description, the article calls it Auto-Summary.
- **What:** AI-generated description of a semantic model in the OneLake catalog.
- **Verify:** On a Copilot-enabled preview tenant generate a description for the demo model.
- **Expect:** A description appears in the catalog details; review it before keeping it.

### `analytics-pbi-composite-models`

- **Availability:** GA. **Mode:** Local+Portal. GA. Direct Lake on SQL cannot be composite with DirectQuery or Dual; Direct Lake on OneLake can combine with Import (web modeling) and DirectQuery (XMLA tools).
- **What:** Mix storage modes in one model.
- **Verify:** Local: five table-mode combinations. Portal: step 5 and the composite-models feature page.
- **Expect:** `directlake_sql` + `directquery` and `directlake_sql` + `dual` rejected; the others allowed.

### `analytics-pbi-dax-user-defined-functions`

- **Availability:** GA. **Mode:** Docs only. Marked GA in the matrix, but the matrix lane did not verify the stage against an official source; treat the label as unverified.
- **What:** DAX user-defined functions.
- **Verify:** Use the feature page `dax-user-defined-functions.md`; no snippet is reproduced here.
- **Expect:** Per the feature page.

### `analytics-pbi-org-apps`

- **Availability:** GA. **Mode:** Portal. GA. Audiences up to 25; coexists with workspace apps; scorecards cannot be included; no custom-visual SSO.
- **What:** Org apps as a Fabric item with audiences.
- **Verify:** Create an org app with two audiences and add the demo report.
- **Expect:** Each audience sees only its pages; local check: 1 and 25 audiences allowed, 26 rejected.

### `analytics-pbi-org-apps-nov-2026`

- **Availability:** GA. **Mode:** Docs only. The 'Apps page updates' item is Coming soon: roadmap-like, not runnable.
- **What:** Drag-drop navigation, multitasking and convert-to-audiences updates.
- **Verify:** Do not demonstrate; re-check the monthly update before any demo.
- **Expect:** Nothing to observe.

### `analytics-pbi-visual-style-presets-slicers-accessibility`

- **Availability:** GA. **Mode:** Portal. GA items; card trend charts, Gantt, table/matrix filter action buttons are Preview (see the preview row).
- **What:** Visual style presets, list slicer modes, date picker defaults, accessibility updates.
- **Verify:** Apply a preset and a list slicer to the sales report.
- **Expect:** Formatting changes appear; keyboard navigation works on the slicer.

### `analytics-pbi-report-authoring-preview-items`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview.
- **What:** Card visual trend charts, Gantt updates, table/matrix filter action buttons.
- **Verify:** Enable the preview in Desktop and add a card trend chart.
- **Expect:** Trend line shows daily amount; label the report as preview.

### `analytics-pbi-paginated-reports`

- **Availability:** GA. **Mode:** Portal. GA; no subscriptions in org apps.
- **What:** Paginated reports, including in org apps.
- **Verify:** Build a one-page paginated report over the model in the web editor.
- **Expect:** A tabular page totals 182,760.88 across the outlets.

### `analytics-pbi-scorecards-metrics`

- **Availability:** GA. **Mode:** Portal. GA; scorecards cannot be included in org apps.
- **What:** Scorecards and metrics.
- **Verify:** Create a scorecard with one metric (total sales).
- **Expect:** The metric status reflects your target; it is absent from the org app.

### `analytics-pbi-onedrive-sharepoint-integration`

- **Availability:** GA. **Mode:** Portal. GA.
- **What:** Open and view Power BI files stored in OneDrive and SharePoint.
- **Verify:** Place a PBIX in a SharePoint library you own and open it.
- **Expect:** The file renders in the service view.

### `analytics-pbi-azure-maps-sovereign`

- **Availability:** GA. **Mode:** Docs only. Sovereign clouds; commercial documentation does not establish a FedRAMP posture for this repository.
- **What:** Azure Maps in Azure Government (GCC and GCC High).
- **Verify:** Documentation only; see the US Government feature page.
- **Expect:** No claim made; nothing to observe.

### `analytics-pbi-power-query-new-experience`

- **Availability:** Public preview. **Mode:** Portal. Public preview.
- **What:** New Power Query experience toggle from Get Data.
- **Verify:** Enable the toggle in Desktop and open the Query editor.
- **Expect:** The new editor opens; label as preview.

### `analytics-pbi-visual-calculations-custom-totals`

- **Availability:** GA. **Mode:** Portal. GA (custom totals GA May 2026; earlier March 2026 custom totals were preview).
- **What:** Visual calculations (including small multiples) and custom totals.
- **Verify:** Add a visual calculation `Running total` and set a matrix total to Average.
- **Expect:** The running total ends at the table total; the total row shows the average.

### `analytics-pbi-input-slicer`

- **Availability:** GA. **Mode:** Portal. GA (February 2026; numeric column support May 2026).
- **What:** Input slicer to filter or enter values.
- **Verify:** Add an input slicer on `amount`.
- **Expect:** Entering a value filters the visuals.

### `analytics-pbi-modern-visual-defaults-themes`

- **Availability:** GA. **Mode:** Portal. GA; earlier March to July 2026 rows were preview, the later GA rows supersede them.
- **What:** Modern visual defaults and customizable theme formatting panes.
- **Verify:** Switch the theme and observe the formatting pane.
- **Expect:** Defaults apply to new visuals.

### `analytics-pbi-connectivity-previews`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview.
- **What:** Desktop connectivity previews (new Get Data experience and others).
- **Verify:** Enable the previews in Desktop options and connect to the demo lakehouse.
- **Expect:** The connector lists the lakehouse tables.

### `analytics-pbi-direct-lake-calculated-columns-tables`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview; Direct Lake on OneLake only. Not supported on Direct Lake on SQL.
- **What:** Calculated columns and tables (user-context aware) on Direct Lake on OneLake.
- **Verify:** On a preview tenant add a calculated column; prefer notebook-computed Gold columns for production.
- **Expect:** The column evaluates; the model stays Direct Lake.

### `analytics-pbi-approx-distinct-string-index-fulltext`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview; 'Coming soon' items may not be available.
- **What:** Approximate distinct count, string index and full-text.
- **Verify:** Use only the approximate distinct count if available; compare to the exact count.
- **Expect:** Exact distinct `cashier_hash` is 40; the approximate value is close but not asserted equal.

### `analytics-pbi-web-modeling-copilot-settings-pane`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Mixed stages: Copilot in web modeling and the settings pane are preview.
- **What:** Web modeling Copilot, semantic model settings pane, model options.
- **Verify:** Open the web editor and the settings pane.
- **Expect:** Settings load; label preview items as preview.

### `analytics-pbi-copilot-in-reports`

- **Availability:** GA. **Mode:** Portal. GA within reports; narrative visual embedding is preview; standalone and app-scoped Copilot retire in January 2027.
- **What:** Copilot summary, narrative, Explore within reports.
- **Verify:** On a Copilot-enabled capacity open a report and request a summary.
- **Expect:** A summary is produced; verify numbers against the 182,760.88 total, never trust unchecked.

### `analytics-pbi-report-ribbon-on-object-web`

- **Availability:** Public preview. **Mode:** Portal. Mixed: Design ribbon GA; the other two are preview.
- **What:** Report ribbon on the web, on-object interaction updates.
- **Verify:** Edit a report on the web.
- **Expect:** Design ribbon present; preview items labelled.

### `analytics-pbi-subscriptions-export`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Subscriptions for reports in org apps are preview or unconfirmed (sources differ); the Export to Excel row limit change is Coming soon, not shipped.
- **What:** Report subscriptions and export.
- **Verify:** Subscribe yourself to the report; do not rely on org app subscriptions.
- **Expect:** A subscription email arrives; no export-limit claim.

### `analytics-pbi-teams-sharepoint-outlook`

- **Availability:** GA. **Mode:** Portal. Teams tabs and SharePoint embedding GA; Outlook live sharing preview; Teams preview cards Coming soon.
- **What:** Power BI in Microsoft 365.
- **Verify:** Add the report as a Teams tab and a SharePoint embed.
- **Expect:** The report renders in both.

### `analytics-pbi-mobile-apps`

- **Availability:** GA. **Mode:** Portal. GA; mobile page indicator is rolling out and flagged preview.
- **What:** Power BI mobile apps and org app audiences.
- **Verify:** Open the org app on a mobile device.
- **Expect:** Audience content renders; page indicator may be absent.

### `analytics-pbi-azure-maps-visual-updates`

- **Availability:** GA. **Mode:** Portal. GA; sovereign availability is a separate row.
- **What:** Azure Maps visual updates.
- **Verify:** Add the map visual with `outlet_name`.
- **Expect:** Markers render for the 8 outlets (if geographic data is supplied).

### `analytics-pbi-pbip-pbir-default-ga`

- **Availability:** GA. **Mode:** Local+Portal. GA (September 2026); PBIR-Legacy reports convert on edit-and-save with a backup.
- **What:** PBIP GA and PBIR as default report format.
- **Verify:** Local: TMDL rendering is deterministic. Portal: save a report as PBIP and inspect the folder.
- **Expect:** The PBIP holds a `*.Report` and `*.SemanticModel` folder with PBIR files.

### `analytics-pbi-odbc-to-adbc-transition`

- **Availability:** GA. **Mode:** Docs only. GA; new drivers are available to validate before they become default.
- **What:** ODBC to ADBC driver transition for supported connectors.
- **Verify:** Documentation only; validate your connector in a test report before the default changes.
- **Expect:** No observation scripted.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| Query returns an error in DirectLakeOnly | That is the documented behavior when Direct Lake cannot serve the query; fix the view or security cause, optimize Delta tables or switch to Automatic. |
| Refresh fails on Direct Lake on OneLake | A guardrail was exceeded (no fallback exists); run OPTIMIZE or reduce files and row groups, or use a larger SKU. |
| TMDL web edits disappear | TMDL scripts are not persisted in the web (preview); keep scripts in the PBIP/Git repo. |
| Cannot publish Direct Lake PBIP from Desktop | Documented limitation: publish through the Fabric source-control integration. |
| Copilot items missing | Check the Copilot prerequisites and tenant switches; items are preview or retiring as labelled. |

## 💰 Cost bounds

- Fabric capacity is the main cost. Direct Lake refresh (reframing) is metadata-light; the fixture is 2,000 rows.
- Copilot and preview features consume capacity under their own rules; use only on a tenant you approved.
- Pause the capacity at the end; set `budget_usd` in the scope file to an amount you approve.

## 🧹 Cleanup (only what you created)

Delete by recorded id or exact name. Never delete by wildcard or name pattern, and never touch a resource you did not create.

- Delete only the two semantic models you recorded (OneLake model and SQL model) and the reports you created.
- Delete the org app and the audiences you created, by recorded name.
- Drop `fact_sales`, `dim_outlet` and any SQL view you created in `lh_gold`.
- Delete the test Git repository folder or branch you created for PBIP; do not touch other branches.
- Delete `lh_gold` only if you created it and recorded its id.
- Delete `sample_inputs/generated/` locally.

## 🔗 Related

- [Direct Lake](../../../../features/direct-lake.md)
- [Composite models](../../../../features/composite-models.md)
- [Semantic views and descriptions](../../../../features/semantic-model-views-and-descriptions.md)
- [TMDL and developer mode](../../../../features/tmdl-power-bi-developer-mode.md)
- [Retail demand forecasting](../../../../use-cases/retail-demand-forecasting.md)
- [TEST_PLAN.md](TEST_PLAN.md)
