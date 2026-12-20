# 💸 Operations 01: Capacity, surge protection, autoscale billing and cost

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 17 (5 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A casino operator runs slot telemetry, marketing BI, compliance reporting and an ad-hoc development workspace on one synthetic F64 capacity. An analyst's runaway notebook in the ad-hoc workspace consumes most of the capacity for two hours; surge protection should stop that workspace without starving compliance reporting, and finance wants a cost view by workspace and a bounded Spark overflow budget.

Related use cases: [Telecom churn network (matrix use case)](../../../../use-cases/telecom-churn-network.md). Related feature pages: [Capacity surge protection and billing](../../../../features/capacity-surge-and-billing.md); [Administration, licensing and permissions](../../../../features/administration-licensing-and-permissions.md); [Unified admin and monitoring](../../../../features/fabric-unified-admin-monitoring.md); [Capacity planning and cost optimization](../../../../best-practices/capacity-planning-cost-optimization.md).

## 📋 Capabilities covered

Surge protection is a per-workspace CU cap over a rolling 24 hours (workspace level GA Nov 2026) plus a capacity-level background rejection threshold. On-demand billing and the F0 capacity are public preview. Trial capacities support neither surge protection nor on-demand billing.

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `ops-surge-workspace-level` | Workspace-level surge protection (per-workspace CU limit, rolling 24h) | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/surge-protection) |
| `ops-surge-workspace-states-block-unblock` | Workspace availability states (Available / Mission critical / Blocked), manual block, unblock and forgive | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/surge-protection) |
| `ops-surge-protection-capacity-level` | Capacity-level surge protection (background rejection threshold, recovery threshold) | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/surge-protection) |
| `ops-surge-notifications` | Surge/throttling notifications (banner; email to contacts) | Public preview | [Learn](https://learn.microsoft.com/fabric/enterprise/surge-protection) |
| `ops-surge-metrics-app-workspace-blocked-details` | Capacity Metrics app: Workspace Blocked Details page | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/metrics-app-workspace-blocked-details) |
| `ops-capacity-metrics-app` | Microsoft Fabric Capacity Metrics app (incl. Sep 2026 enhancements) | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/metrics-app) |
| `ops-chargeback-app` | Microsoft Fabric Chargeback app | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/chargeback-app) |
| `ops-sku-estimator` | Fabric SKU estimator | Public preview | [Learn](https://www.microsoft.com/microsoft-fabric/capacity-estimator) |
| `ops-autoscale-billing-spark` | Autoscale Billing for Spark (serverless, max CU cap) / On-demand billing for Spark | GA | [Learn](https://learn.microsoft.com/fabric/data-engineering/autoscale-billing-for-spark-overview) |
| `ops-on-demand-billing-f0` | On-demand billing for Fabric (F0 capacity, billing categories, spend limits) | Public preview | [Learn](https://learn.microsoft.com/fabric/enterprise/on-demand-billing) |
| `ops-capacity-management-govern` | Capacity management in OneLake catalog Govern (pause, resize, reassign, settings) | GA | [Learn](https://learn.microsoft.com/fabric/governance/onelake-catalog-manage-settings) |
| `ops-capacity-metrics-preview-report` | Fabric Capacity Metrics app preview report (Health, Compute, Workspace Detail, Storage) | Public preview | [Learn](https://learn.microsoft.com/fabric/enterprise/metrics-app) |
| `ops-capacity-metrics-on-demand-compute-pages` | Capacity Metrics app On-demand Compute page | Public preview | [Learn](https://learn.microsoft.com/fabric/enterprise/metrics-app-on-demand-compute-page) |
| `ops-capacity-alert-templates` | Capacity alert templates | GA | [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| `ops-capacity-skus-and-licenses` | Capacity SKUs, workspace types and per-user licenses (F2-F8192, Trial, P retirement) | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/licenses) |
| `ops-fabric-region-availability` | Fabric region availability (Power BI-only regions and per-region unavailable features) | GA | [Learn](https://learn.microsoft.com/fabric/admin/region-availability) |
| `ops-fabric-trial` | Fabric trial capacity (60 days, F4 or F64) | GA | [Learn](https://learn.microsoft.com/fabric/fundamentals/fabric-trial) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A paid Fabric F SKU (F2 or larger) in a sandbox you own for surge protection; F0 only for the on-demand billing preview row. Trial capacities cannot run the surge, on-demand or CMK rows. |
| Region | Any region where your capacity runs; check the region availability article before relying on a workload. |
| License | Fabric capacity license; each signed-in user needs a Fabric (Free) license plus access on the capacity. |
| Tenant settings | Read-only by default. This demo never changes a tenant setting during import, preflight or local tests; any tenant-setting change needs its own approved scope, a recorded value and a rollback (see Part B). |
| Permissions | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. |
| Local tools | Python 3.11.5+, repository dependencies installed (`uv sync`). No new packages. |

**Exact minimal roles** (use the lowest role that works; this demo grants none):

| Role | Needed for |
|---|---|
| Capacity admin | Configure surge protection, unblock workspaces, enable on-demand billing, set spend limits, install the Metrics and Chargeback apps. |
| Fabric admin | Only to read admin portal capacity pages when you are not a capacity admin (read-only). |
| Workspace admin (negative test) | A user who is a workspace admin but not a capacity admin must be denied capacity settings. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_CAPACITY_ID`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations, a role-negative check where relevant and a rollback for every administrative change. Not executed.
3. **Part C (cloud smoke test, read-only by default).** Any change needs a separately approved scope and a recorded rollback.

**Approval rule for administrative changes.** Before any step that changes a setting, write down: the approved scope (workspace, capacity, who approved, ticket), the prior value, the expected result, the rollback, and the cost or availability limit. A change without all five is not run. Nothing in import, preflight or local tests changes a tenant setting or grants a permission.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-01`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [sample inputs](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/local_validation.py --inputs <out-dir>
```

Expected: every simulated row id prints `PASS`, portal-only rows print `PORTAL`, the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned (read-only) operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing. Record the prior value before any change so you can roll it back.

### P-01. Workspace-level surge protection (per-workspace CU limit, rolling 24h) (`ops-surge-workspace-level`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/surge-protection)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Fabric F SKUs only (not F0, not P/trial/shared); soft limit evaluated every 5 min; excludes autoscale compute; not applied to Dataflow Gen1, paginated reports, scorecards, graph model, Activator (new), Dataflow Gen2 editing

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read first: Metrics app > Compute page. Note the 24-hour utilisation per workspace for `<workspace-name>` before choosing a cap.
2. Admin portal > Capacity settings > `<capacity-name>` > Surge protection > Workspace consumption: record the current state (Off or the existing rule).
3. Only with approved scope (see Part C): turn Workspace consumption on, set Rejection Threshold to `<cap-percent>` (percent of capacity CU over a rolling 24 hours) and Block duration to `<block-hours>`, then Apply.

**Expected observations:** The rule is listed under the capacity. A workspace that crosses the cap is shown as Blocked in the Workspaces table; interactive and background operations from it are rejected; other workspaces are unaffected. The limit is a soft limit evaluated about every 5 minutes, so a small overshoot is normal.

**Rollback:** Admin portal > Capacity settings > Surge protection > Workspace consumption: switch Off (or restore the recorded rule), Apply. Changing or deleting the rule does NOT unblock a workspace that is already Blocked; unblock it explicitly (see the states row).

**Verification:** local: run Step A2 and expect `PASS  ops-surge-workspace-level`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Workspace availability states (Available / Mission critical / Blocked), manual block, unblock and forgive (`ops-surge-workspace-states-block-unblock`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/surge-protection)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Capacity admin; mission-critical does not override capacity throttling; block setting changes need 'change limit then unblock'

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspaces table > gear icon in Actions > Workspace availability. Record the current state of `<workspace-name>` (Available, Mission critical or Blocked).
2. Role-negative check: sign in as a user who is a workspace Admin but NOT a capacity admin on `<capacity-name>` and open the same menu.
3. Only with approved scope: set `<workspace-name>` to Blocked, confirm operations from it are rejected, then choose Unblock and review the consumption dialog (optionally forgive recorded consumption).

**Expected observations:** Role-negative: the non-capacity-admin cannot open Capacity settings or change availability (the page or action is not offered / access is denied). Capacity admin: Blocked rejects operations; Unblock returns the workspace to Available. Without forgiving consumption, the 24-hour window does not reset, so the workspace can be blocked again soon after. Mission critical also unblocks but does not override capacity throttling.

**Rollback:** Set the workspace back to the state you recorded (normally Available), using the same menu. Mission critical is not a rollback for Blocked unless that is the recorded prior state.

**Verification:** local: run Step A2 and expect `PASS  ops-surge-workspace-states-block-unblock`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Capacity-level surge protection (background rejection threshold, recovery threshold) (`ops-surge-protection-capacity-level`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/surge-protection)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Fabric F SKUs only (not F0/P/trial); rejects new background operations when the 24-hour background percentage reaches the rejection threshold until it drops below the recovery threshold; does not stop in-progress jobs; does not block autoscale-billed operations; OneLake activity unaffected; capacity notification email to capacity admin contacts is preview

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Capacity settings > `<capacity-name>` > Surge protection > Background Operations: record the state and thresholds.
2. Only with approved scope: turn Background Operations On, set Rejection threshold `<reject-percent>` and Recovery threshold `<recover-percent>` (recovery lower than rejection), Apply.
3. Open the Metrics app Compute page and compare the 24-hour background percentage against both thresholds.

**Expected observations:** At or above the rejection threshold, new background operations are rejected (in-progress jobs keep running); they are accepted again only after the 24-hour background percentage falls below the recovery threshold. Not available on F0, P or trial capacities.

**Rollback:** Switch Background Operations Off or restore the recorded thresholds, Apply.

**Verification:** local: run Step A2 and expect `PASS  ops-surge-protection-capacity-level`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. Surge/throttling notifications (banner; email to contacts) (`ops-surge-notifications`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/surge-protection)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** 'Email workspace contacts' / 'Email capacity administrators contacts' labelled (preview); banner not labelled preview

**Steps:** (Fabric portal in a browser unless a command is shown)

1. OneLake catalog > Govern > Capacities > `<capacity-name>` > Capacity Notifications (or admin portal > Capacity settings > Throttling notifications). Record current options.
2. Only with approved scope: turn the banner on and, if you want the preview e-mail options, set recipients to `<ops-mailbox>` (semicolon separated), Apply.

**Expected observations:** Banner option on. The `Email workspace contacts (preview)` and `Email capacity admins (preview)` options are labelled preview and may be absent. When a workspace is blocked, the configured recipients receive a notification (portal observation; the local simulation only counts expected notifications).

**Rollback:** Clear the recipients and turn the options Off, Apply.

**Verification:** local: run Step A2 and expect `PASS  ops-surge-notifications`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Capacity Metrics app: Workspace Blocked Details page (`ops-surge-metrics-app-workspace-blocked-details`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/metrics-app-workspace-blocked-details)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin (Metrics app install access).

**Documented restrictions:** Last 14 days; drill-through from Health page

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Open the Microsoft Fabric Capacity Metrics app, select `<capacity-name>`, open Health, then drill through to Workspace Blocked Details.

**Expected observations:** A table of blocked workspaces for the last 14 days with block start, end and consumption. Compare the row count with the local simulation's blocked-interval table to check the shape only; values differ because the data is synthetic.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-surge-metrics-app-workspace-blocked-details`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Microsoft Fabric Capacity Metrics app (incl. Sep 2026 enhancements) (`ops-capacity-metrics-app`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/metrics-app)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Default report GA (app v3.0); a redesigned 'preview report' ships alongside it and is preview; capacity admin; app installed from AppSource; 14-day compute view; no alerts (use capacity events); semantic model not supported for reuse; not supported on workspaces with workspace-level private links

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Install the Capacity Metrics app from AppSource into a workspace you own (a change in your own workspace; remove with the cleanup step), connect `<capacity-name>` and refresh.
2. Open Compute, Storage and Health pages.

**Expected observations:** Compute shows utilisation, background and interactive rejection charts; the default report is GA (app v3.0). Data covers a rolling 14-day window.

**Rollback:** Delete the installed app workspace item you created (exact workspace id from your record).

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-capacity-metrics-app`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. Microsoft Fabric Chargeback app (`ops-chargeback-app`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/chargeback-app)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Capacity admin; data refreshes daily (not real time); semantic model supported only for the app's own reports; service principal/unattributed operations show 'Power BI Service'; user names masked when 'Show user data in the Fabric Capacity Metrics app and reports' is off; no stage banner in the full article

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Install the Microsoft Fabric Chargeback app from AppSource and connect `<capacity-name>`.
2. Open the by-workspace and by-item pages after the next daily refresh.

**Expected observations:** Cost is allocated by workspace and item. Data refreshes daily, not in real time, so a change made today will not appear until the next refresh. The local simulation proves only that allocated shares sum to the total.

**Rollback:** Delete the installed app you created (recorded workspace id).

**Verification:** local: run Step A2 and expect `PASS  ops-chargeback-app`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Fabric SKU estimator (`ops-sku-estimator`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://www.microsoft.com/microsoft-fabric/capacity-estimator)). **Execution:** not executed in Fabric. **Minimum role:** None (public web tool).

**Documented restrictions:** Public web tool

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Open the Fabric capacity estimator web tool (preview) and enter the workload mix from `sample_inputs/README.md` (synthetic).

**Expected observations:** A suggested F SKU range. Preview: treat as a starting point, then validate with real Metrics app data. Nothing is saved to your tenant.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-sku-estimator`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Autoscale Billing for Spark (serverless, max CU cap) / On-demand billing for Spark (`ops-autoscale-billing-spark`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-engineering/autoscale-billing-for-spark-overview)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Capacity admin; Spark jobs no longer use capacity CUs; queue/throttle at max CU; needs capacity quota; billed on 'Autoscale for Spark Capacity Usage CU' meter; surge limits exclude autoscale; doc now also says 'On-demand Billing for Spark'

**Steps:** (Fabric portal in a browser unless a command is shown)

1. OneLake catalog > Govern > Capacities > `<capacity-name>` > Capacity settings > On-demand Billing for Fabric Spark: record state and Maximum CU.
2. Only with approved scope and outside job windows: turn on, set Maximum CU `<max-cu>`, Apply.

**Expected observations:** Spark jobs draw from the on-demand pool up to the cap instead of the capacity. Enabling, disabling or reducing the maximum cancels running on-demand Spark jobs; there is no category spend limit for Spark.

**Rollback:** Turn the setting off or restore the recorded Maximum CU, outside job windows. Running on-demand Spark jobs are cancelled again.

**Verification:** local: run Step A2 and expect `PASS  ops-autoscale-billing-spark`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. On-demand billing for Fabric (F0 capacity, billing categories, spend limits) (`ops-on-demand-billing-f0`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/on-demand-billing)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin (and Azure permission to create resources for F0).

**Documented restrictions:** Preview ('On-demand billing is currently in preview'); F0 (zero CU) or hybrid capacity F2+; per-category spend limits (rolling 24 h, evaluated every 5 min, not a hard cap); quotas per category/subscription/region (some default 0 CU hours) and default 20 enabled capacities per subscription+region; not available on trial capacities; enabled per capacity not per workspace; not enforced for VNet data gateway; surge protection does not apply to F0; 18 billing categories (e.g. Data Warehouse, Copilot, OneLake, RTI); Spark has a separate on-demand billing scenario

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Admin portal > Capacity settings > `<capacity-name>` > Details > On-demand billing: record category states and spend limits. The check is read-only unless you have approved scope.
2. Only with approved scope: turn one category On with a 24-hour spend limit of `<limit-cu-hours>`.

**Expected observations:** Not offered on trial capacities. Spend limits are per category over a rolling 24 hours, evaluated about every five minutes, and are not a hard cap: in-progress jobs finish and are charged. A limit of 0 rejects new work for that category only.

**Rollback:** Turn the category Off (smoothed consumption then bills to the capacity per the official transition table). An F0 capacity cannot turn on-demand billing off: upgrade it with Scale > Change size instead.

**Verification:** local: run Step A2 and expect `PASS  ops-on-demand-billing-f0`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. Capacity management in OneLake catalog Govern (pause, resize, reassign, settings) (`ops-capacity-management-govern`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/onelake-catalog-manage-settings)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin or Fabric admin.

**Documented restrictions:** Capacity/Fabric admin permissions

**Steps:** (Fabric portal in a browser unless a command is shown)

1. OneLake catalog > Govern > Capacities: open `<capacity-name>` and review SKU, region, service admins and assigned workspaces. Do not pause or resize unless approved.

**Expected observations:** Details page lists SKU, region, id, admins and workspaces, including surge protection and monitoring status per workspace. Pause, resize and reassign are available only to capacity or Fabric admins.

**Rollback:** If you paused or resized under approval, resume or resize back to the recorded SKU.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-capacity-management-govern`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. Fabric Capacity Metrics app preview report (Health, Compute, Workspace Detail, Storage) (`ops-capacity-metrics-preview-report`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/metrics-app)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Preview report shown beside the GA default report in app v3.0; Health, Compute, Workspace Detail, Storage, On-demand Compute for Spark, Help pages

**Steps:** (Fabric portal in a browser unless a command is shown)

1. In the Capacity Metrics app (v3.0), open the preview report that is shown beside the default report. Preview.

**Expected observations:** Redesigned Health, Compute and Storage pages appear beside the GA default report; label any finding as preview.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-capacity-metrics-preview-report`. Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. Capacity Metrics app On-demand Compute page (`ops-capacity-metrics-on-demand-compute-pages`)

**Availability:** Public preview, verified 2026-12-17 ([official article](https://learn.microsoft.com/fabric/enterprise/metrics-app-on-demand-compute-page)). Label every result as preview. **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Part of the default report; tracks 24-hour rolling usage against on-demand billing limits. Meaningful only when on-demand billing (preview) is enabled

**Steps:** (Fabric portal in a browser unless a command is shown)

1. In the default report, open the On-demand Compute and On-demand Compute Details pages.

**Expected observations:** The pages track a 24-hour rolling window and are meaningful only when on-demand billing (preview) is enabled; otherwise they are empty.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-capacity-metrics-on-demand-compute-pages`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. Capacity alert templates (`ops-capacity-alert-templates`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/whats-new)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Creates common capacity-health alerts from ready-made patterns; built on Real-Time hub capacity events

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Real-Time hub > capacity events > create an alert from a ready-made capacity template. Use a throw-away alert named `<alert-name>` addressed only to you.

**Expected observations:** An alert (Activator rule) is created from the template. The local simulation evaluates a utilisation threshold over a synthetic series to show when the alert would fire.

**Rollback:** Delete the alert you created (exact Activator item id from your record).

**Verification:** local: run Step A2 and expect `PASS  ops-capacity-alert-templates`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-15. Capacity SKUs, workspace types and per-user licenses (F2-F8192, Trial, P retirement) (`ops-capacity-skus-and-licenses`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/licenses)). **Execution:** not executed in Fabric. **Minimum role:** None for reading; Azure permission to scale.

**Documented restrictions:** F SKUs F2 to F8192 (2 to 8192 CU); P SKUs only for existing Enterprise Agreement customers and being retired; EM/A SKUs do not support Fabric; Free-licence viewers can read Power BI content only on F64+ or P; PPU does not provision Fabric capacity; Azure features (ARM APIs, Terraform, managed private endpoints) need F SKUs

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read the licenses article and the Azure portal SKU list for `<region>`. Compare F2 to F8192 against the generated catalog.

**Expected observations:** F SKUs run F2 (2 CU) up to F8192 (8192 CU); P SKUs apply only to existing EA customers and are being retired. The simulation checks CU equals the numeric suffix.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-capacity-skus-and-licenses`. Portal: tick **P-15** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-16. Fabric region availability (Power BI-only regions and per-region unavailable features) (`ops-fabric-region-availability`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/region-availability)). **Execution:** not executed in Fabric. **Minimum role:** None (documentation) / Fabric admin to see home region.

**Documented restrictions:** Some regions are Power BI only (e.g. Chile Central, Austria East, Belgium Central, France South); features unavailable per region (Operations agent, Digital twin builder preview, Observability in Fabric, Fabric App preview); Multi-Geo lets a capacity sit in another region

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Capacity settings shows each capacity region. Compare with the region availability article for `<region>`.

**Expected observations:** Some regions are Power BI only; do not assume a Fabric workload is offered in a region. Record any gap as 'not offered in this tenant'.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-fabric-region-availability`. Portal: tick **P-16** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-17. Fabric trial capacity (60 days, F4 or F64) (`ops-fabric-trial`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/fabric-trial)). **Execution:** not executed in Fabric. **Minimum role:** User with trial rights (tenant setting allows trials).

**Documented restrictions:** 60 days; F4 or F64 equivalent; up to 1 TB OneLake; no Copilot, Trusted workspace access, Data agent/AI functions/AI services; Private Link disabled; no autoscale or on-demand billing; up to 3 SQL databases; per-tenant trial limit; content kept 14 days after expiry; not for production

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Account manager > Start trial (only if your tenant allows it). Record the capacity size shown (F4 or F64 equivalent) and the expiry date.

**Expected observations:** A 60-day trial capacity. Surge protection, on-demand billing and customer-managed keys are not available on trial capacities, so those rows must be run on a paid F SKU.

**Rollback:** Let the trial expire or remove the trial capacity you created (recorded id).

**Verification:** local: run Step A2 and expect `PASS  ops-fabric-trial`. Portal: tick **P-17** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (read-only by default)

Not executed in Fabric. Working directory: repository root.

1. `python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/preflight.py` exits 0 only when `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_CAPACITY_ID` are set and valid.
2. Default (no network): `python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py` prints the plan.
3. Read-only assessment, needing a signed-in identity (DefaultAzureCredential) and the lowest role that can read: `python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py --assess` (add `--admin` only if you are a Fabric admin). A `403` for a caller without the role is the expected role-negative result.
4. Changes: `python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py --execute --scope-file <approved-scope.json>`. The scope file must name the approved workspace, the allowed actions and a rollback file. This group has no verified mutating REST operation, so `--execute` only refuses with portal guidance.

Scope file shape: `{"approved_by": "<name>", "approval_ref": "<ticket-or-email>", "workspace_id": "<workspace-guid>", "budget_usd": 0, "allow_actions": [], "rollback_file": "temp/operations-01-rollback.json"}`

### Error recovery

| Symptom | Likely cause | Recovery |
|---|---|---|
| `PREFLIGHT FAILED` | Missing or malformed variable | Set the named variable; ids must be GUIDs. Nothing was contacted. |
| HTTP 401 | Not signed in or wrong tenant | `az login --tenant <tenant-id>`, then rerun `--assess`. |
| HTTP 403 | Caller lacks the minimal role | Expected for the role-negative check. Otherwise ask the owner for the role; do not self-grant. |
| HTTP 404 | Wrong workspace or item id, or feature not offered | Re-check the ids; record `not offered in this tenant`. |
| HTTP 429 / 5xx | Throttling or a service error | The script honours Retry-After within its bounded retries; wait and rerun, never loop. |
| Portal page missing | Feature rolling out or preview not enabled | Record it as not offered; do not substitute. |

### Cost bounds

Surge and Metrics rows cost nothing extra. The Chargeback and Metrics apps use a small amount of capacity for refreshes. On-demand billing and on-demand Spark bill per CU-hour beyond the capacity: keep the approved category spend limit or Maximum CU at or below the budget in your scope file, and remember spend limits are NOT hard caps (in-progress jobs finish and are charged). Local simulation is free.

### Cleanup

Clean up only resources whose exact ids you recorded when you created them. Never delete by wildcard, name pattern or "everything in the workspace". Undo each administrative change with its rollback line in Part B, in reverse order, and delete the rollback file only after confirming the restored state in the portal.

---

## 📦 Sample inputs

See `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/sample_inputs/README.md` for the recipe (the file lives next to the scripts).

## 🔗 Related

- [Operations bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
