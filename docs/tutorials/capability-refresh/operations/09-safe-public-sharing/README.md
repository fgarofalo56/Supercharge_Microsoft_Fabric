# Operations 09: Safe public sharing (Publish to web and model exposure)

!!! warning "Not executed in Fabric (as of 2026-12-14), apart from the read-only assessment"
    The portal steps in Part B were not executed in Fabric, and this group has no mutating cloud step. The read-only assessment (`cloud_smoke.py --assess`) and the read-only estate sweep did run on 2026-12-14; what ran, and what it does not prove, is in [Live evidence (2026-12-14)](../../../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14). The local steps run a **simulation** in plain Python over synthetic files. The scanner reads text files and never contacts Fabric. Nothing in this group is ever published to the web.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 2 (0 public preview) | **Verified against official docs:** 2026-12-14 | **Execution evidence:** not-executed-in-fabric

---

## Business use case

A fictional federal health reporting program (synthetic data, no real agency, state or county) wants to put a public dashboard on the web. The report shows monthly counts of services by region group, age band and service category. The risk this demo makes visible: **Publish to web exposes the whole semantic model, not just the visuals**. Microsoft Learn states that anyone can access the underlying data in the model even if the report does not display it, so a hidden column is not a protected column.

The demo contrasts two models of the same program:

| Model | Tables | Result of the scanner |
|---|---|---|
| Over-wide (a deliberate anti-pattern, fixture only) | person-level detail, claim lines, plus the aggregate the report needs | fails: sensitive column names, person-level keys, hidden columns that are still queryable |
| Governed (aggregate only) | one aggregate table and a period table; counts below 11 suppressed; person-level data stays in the lakehouse | passes |

The scanner is a pre-publish review aid. It runs locally on TMDL text, so it works before anything is deployed. A second script, the estate sweep, joins existing embed codes to the schemas that the metadata scanning API returns and scores each published model the same way.

Related feature pages: [Tenant settings reference](../../../../features/tenant-settings-reference.md); [OneLake catalog](../../../../features/onelake-catalog.md). The exposure-control and labelling feature pages are written by a separate work item and are not linked from here until they are published.

## Capabilities covered

Both rows are GA. The Publish to web article and the embed-code article carry no preview banner. No row in this group is public preview.

| Row id | Capability | Availability (2026-12-14) | Official source |
|---|---|---|---|
| `ops-publish-to-web-embed-code-governance` | Publish to web: tenant setting and embed-code governance (OneLake catalog > Govern > Configurations > Embed codes) | GA | [Learn](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web) |
| `ops-pre-publish-model-review` | Pre-publish model review: what Publish to web exposes, and a scanner for it | GA (the exposure behaviour it reviews is the GA Publish to web feature; the scanner itself is this repository's tool, not a Fabric feature) | [Learn](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web) |

## Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | None for Part A. Part B reads tenant admin pages; no capacity is created. |
| Region | Any. Publish to web can be unavailable tenant-wide when tenant-level Private Link blocks public internet access; that is a valid finding, not an error. |
| License | None for the local steps. The metadata scanning API needs no extra licence. |
| Tenant settings | Read-only. This demo never changes a tenant setting. Do not enable Publish to web to try it. |
| Permissions | Part A needs none. Reading the Publish to web setting, listing embed codes and running the metadata scan need a Fabric administrator (or a service principal allowed by the admin API tenant setting). Sign in with the lowest role that works and grant nothing. |
| Local tools | Python 3.11.5+, repository dependencies installed (`uv sync`). The scanner is standard library only. |

## How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Scan the two fixture models, run the estate sweep over fixture JSON, and check the small-cell rule on generated data.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations and rollback. Not executed in Fabric.
3. **Part C (cloud smoke test, read-only).** `--assess` reads the Publish to web setting and lists embed codes where the caller is allowed.

**Approval rule.** This group has no administrative change at all: `MUTATIONS` in `cloud_smoke.py` is empty and `--execute` only refuses. Turning Publish to web off, scoping it to a group, or deleting an embed code are separate portal actions for a Fabric administrator with their own approval.

---

## Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what a pre-publish review should find. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. The repo's `temp/` is git-ignored, for example `temp/operations-09`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/generate_sample_inputs.py --out <out-dir>
```

Expected: `person_detail.csv`, `program_summary.csv` and `manifest.json` are written; output is identical on every run for the same salt.

**Step A2: run the local assertions.**

```bash
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/local_validation.py --inputs <out-dir>
```

Expected: `PASS` for both row ids, `PASS  README mentions all 2 row ids`, exit 0.

**Step A3: scan the two fixture models.** Expected: the over-wide directory exits 1 and lists every planted column; the governed directory exits 0.

```bash
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_scanner.py scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/fixtures/over_wide
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_scanner.py scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/fixtures/governed --json
```

**Step A4: run the estate sweep offline.** Expected: five embed codes: one exposed, one clean, three `schema unavailable`; exit 1 (an exposed model wins). The three unavailable outcomes are a model never refreshed, a model with object-level security, and a report that is not in the scan.

```bash
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py
```

**Step A5: preflight and dry-run.** With nothing configured, preflight exits 2 with no network call; the smoke script prints its plan.

```bash
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/preflight.py
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py
```

### What fails a scan

| Finding kind | Meaning | Fails the scan? |
|---|---|---|
| `sensitive-name` | A column name matches a pattern (government id, personal name, contact, birth, small geography, health, financial, credential). Names are matched on tokens, so `classname` or `shipping` do not trip `ssn` or `pin`. | Yes |
| `detail-grain` | A table has a person-level key (`person_id`, `patientId`, `member key`). Its rows are about individuals. | Yes |
| `hidden-column` | A column or table is hidden. It is always reported. | Only when it is **not structural**. A hidden relationship key, `isKey` column or sort-by column is ordinary in an aggregate model and does not fail on its own. |
| `unscannable-table` | A table has neither columns nor measures (for example only a partition or a calculated source), so there is nothing to inspect. A measures-only table with a partition gets a non-blocking note instead. | Yes (the note: no) |
| `quasi-identifier` | A column named exactly `Age`, `Gender`, `Sex`, `Race`, `Ethnicity`, `Latitude`, `Longitude`, `BirthYear`, `Name` or `Notes`. Normal in an aggregate model, so it is a note for a person to look at. | No |
| `possible-person-table` | One table holds three or more quasi-identifier columns together with a bare `Name` column or with no numeric or aggregate column (numeric data type, `sum`/`average`-style summarisation, or an aggregate word such as `count` or `total` in the name). It looks like a person-level table. | Yes |
| `suppressed-match` | A sensitive pattern matched, but the name reads as an aggregate (`DiagnosisCount`, `TotalSalary`, `EmailOpenRate`) or is on a short explicit list (`PhoneCalls`, `IcdChapter`). Listed so it is not hidden. Never applied to government-id or personal-name patterns: `ssn_count` still blocks. | No |

Each column is matched on its display name **and** its `sourceColumn`, so `Harmless` over `sourceColumn: SSN` blocks. Measures are not columns and are never scored. An input that is empty, has no tables or cannot be parsed raises an error and exits 2: it never reads as clean. Patterns are configurable (`--patterns <file.json>`).

**What a pass means.** The scanner is name-based. It does not read data, DAX or Power Query (M). Passing means "no listed pattern matched in the column names", not "this model is safe to publish": a column can hold sensitive values under a bland name, and a measure can expose what a column hides. A person still reviews the model before anything is published.

The sweep treats a schema as complete only when every table came back with columns. A table with no columns, a table with measures but no columns (the API does not say whether columns were withheld), a `schemaRetrievalError` or a `schemaMayNotBeUpToDate` flag keeps a dataset from being `clean`: it is `exposed` if the visible tables already show exposure, otherwise `schema unavailable`, with the reason in the notes. Live mode lists every embed-code page (a bounded loop; a failed page or the bound stops the run with exit 2 instead of reporting on a partial list) and includes personal workspaces, because Publish to web also works from My Workspace. If `--max-workspaces` truncates the workspace list, the sweep says so and any embed code whose report was not scanned is `schema unavailable`.

---

## Part B: Fabric portal walkthrough (manual, not executed)

### P-01. Publish to web: tenant setting and embed-code governance (`ops-publish-to-web-embed-code-governance`)

**Availability:** GA, verified 2026-12-14 ([official article](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web)). **Execution:** not executed in Fabric. **Minimum role:** Fabric administrator.

**Documented restrictions:** Publish to web is not supported for a model that uses row-level security. When tenant-level Private Link blocks public internet access, the setting is greyed out tenant-wide. Learn does not list a sensitivity label or a tag as a blocker.

**Steps** (Fabric portal, read only):

1. Open the admin portal tenant settings and find Publish to web. Record whether it is enabled, and whether it is scoped to a security group. Do not change it.
2. Open OneLake catalog > Govern > Configurations > Embed codes. Record the number of embed codes and whether any belong to a workspace that holds sensitive data. Do not delete anything.
3. Optional: in the activity log, search `PublishToWebReport` (creation of an embed code) and `UpdatedAdminFeatureSwitch` for the `PublishToWeb` switch.

**Expected observations:** a setting state you can write down; a list of embed codes (possibly empty). Learn states that Publish to web access is not logged for auditing, so an empty access log is not evidence that nobody viewed a report.

**Rollback:** no change is made, so there is nothing to roll back.

**Verification:** local: run Step A4 and expect `PASS  ops-publish-to-web-embed-code-governance`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Pre-publish model review (`ops-pre-publish-model-review`)

**Availability:** GA, verified 2026-12-14 ([official article](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web)). **Execution:** not executed in Fabric. **Minimum role:** the model owner for the review; nothing for the local scan.

**Steps:**

1. Export the semantic model definition to TMDL (for example from Power BI Desktop developer mode or the model's definition in a Git-connected workspace).
2. Run `exposure_scanner.py <tmdl-directory>`. Fix every blocking finding by **removing the column or table from the model**, not by hiding it.
3. Re-scan until it exits 0, then add the human review: who approved the data product for public release, and whether small cells are suppressed.

**Expected observations:** the over-wide fixture fails with each planted column listed; the governed fixture passes.

**Rollback:** none; the scanner writes nothing.

**Verification:** local: run Steps A2 and A3 and expect `PASS  ops-pre-publish-model-review`. Portal: tick **P-02**.

### Which controls block, alert or describe

Identification is not blocking. Each control below is classified, and the classification is the point: only the first group stops anything, and only for the thing it names.

| Control | Type | What it does for this pattern |
|---|---|---|
| Publish to web tenant setting off, or scoped to a security group | blocks | Decides who can create an embed code at all. |
| Tenant-level Private Link with public access blocked | blocks | Greys out Publish to web tenant-wide. |
| Row-level security on a model | blocks | Publish to web does not support such a model; it is not a way to publish a protected model safely. |
| Object-level security role (governed fixture) | blocks, for workspace Viewers only | Hides a column from Viewers. Admin, Member and Contributor bypass it, and it is not a Publish to web control. |
| Purview DLP for Fabric | alerts | Evaluates a semantic model for sensitive info types on publish, republish and refresh; can show a policy tip, raise an alert or restrict access for users. Learn does not say what restricting access does to an existing anonymous embed code. Models published or owned by a service principal are not evaluated. Needs Purview licensing. |
| Embed code review (Govern > Configurations) | describes | Lists existing embed codes so an administrator can decide; deleting one is a manual step. |
| Activity log (`PublishToWebReport`) | describes | Records that an embed code was created. It does not record who viewed it. |
| Sensitivity labels and tags | describes | Classify items. Learn does not list either as a Publish to web blocker. |
| This exposure scanner and the estate sweep | describes | A review aid on column names. It becomes a gate only if you wire it into a pipeline you own. |

**Object-level security caveat.** The governed fixture carries a role with `metadataPermission: none` on one operational column to show the TMDL syntax. Object-level security applies to workspace Viewers only and is not a Publish to web control. The safe design is a model that physically contains only data cleared for the public. Small-cell suppression reduces re-identification risk but does not remove it, and disclosure avoidance is a statistical review, not a product feature.

---

## Part C: Cloud smoke test (read-only)

Not executed in Fabric apart from the read-only assessment in steps 3 and 4, which ran (see [Live evidence](../../../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14)). Working directory: repository root.

1. `python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/preflight.py` exits 0 only when `FABRIC_TENANT_ID` and `FABRIC_POC_HASH_SALT` are set and valid.
2. Default (no network): `python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py` prints the plan and exits 0.
3. Read-only assessment, needing a signed-in identity (DefaultAzureCredential): `python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py --assess`. It reads the Publish to web tenant setting and lists embed codes. A caller who is not a Fabric administrator gets `needs admin` for that step; a tenant where the setting is unavailable (for example under Private Link) reports `unavailable`. Both are results, not failures.
4. Live estate sweep, read-only, Fabric administrator only: `python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py --assess --admin`. The metadata scan is started with a POST (`workspaces/getInfo`); that call is a read operation and runs only behind these two flags.
5. `--execute` always refuses: there is no mutating operation in this group.

Sweep exit codes: 1 if any model is exposed, 3 if none is exposed but a schema is unavailable, 0 only when every embed code was scored clean, 2 for unusable input or a live listing that could not be read in full. A model with no returned schema is never reported as clean.

### Error recovery

| Symptom | Likely cause | Recovery |
|---|---|---|
| `PREFLIGHT FAILED` | Missing or malformed variable | Set the named variable; ids must be GUIDs. Nothing was contacted. |
| `needs admin` or HTTP 401 / 403 | Caller is not a Fabric administrator | Expected for the role-negative check. Ask the owner for the role; do not self-grant. |
| `unavailable` or HTTP 404 on the setting | Private Link or a tenant restriction | Record it as a finding. |
| `schema unavailable` in the sweep | Model never refreshed, object-level security, or report not in the scan | Refresh or republish the model and rescan; for object-level security, review the model definition directly. |
| HTTP 429 / 5xx | Throttling or a service error | The script honours Retry-After within bounded retries; wait and rerun, never loop. |

### Cost bounds

The scanner and the offline sweep are free and make no call. `--assess` makes a handful of read-only GET requests; the live sweep adds one metadata scan per 100 workspaces, bounded by `--max-workspaces`. No capacity is created or scaled.

### Cleanup

Nothing is created in Fabric, so there is nothing to clean up. Delete the local `<out-dir>` if you wish. Do not delete embed codes as part of this demo.

---

## Sample inputs

See `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/sample_inputs/README.md` for the recipe. The TMDL fixtures are under `fixtures/over_wide/` and `fixtures/governed/`; the sweep fixtures are under `fixtures/sweep/`.

## Related

- [Operations bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
