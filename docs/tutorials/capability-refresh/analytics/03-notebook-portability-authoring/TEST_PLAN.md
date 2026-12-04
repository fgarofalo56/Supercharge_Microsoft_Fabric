# Test plan: Analytics 03 Notebook portability, auto-binding and AI-assisted authoring

> **Not executed in Fabric (as of 2026-12-04).** Sections 1 is run locally; sections 2 and 3 are plans.

## 1. Local deterministic validation (simulation, no Fabric)

Run from the repository root. Output is deterministic (seeded).

```bash
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/local_validation.py --inputs <out-dir>
```

Expected output of the first command:

```text
wrote {'notebooks': 2, 'shortcuts': 3} to <out-dir>
```

Expected output of the second command (exit code 0):

```text
LOCAL SIMULATION (not executed in Fabric)
PASS auto-binding-by-name: ('lh_gold', 'auto-binding')
PASS deployment-rule-overrides: ('lh_bronze_test', 'deployment-rule')
PASS unbound-when-absent: (None, 'unbound')
PASS resources-under-limit: files=2 bytes=4096 limit=52428800
PASS resources-over-limit-detected: 60 MB resource set would exceed the 50 MB commit limit
PASS gitignore-patterns: patterns=['*.tmp', 'resources/cache/']
PASS lakehouse-shortcut-definitions: shortcuts=3
PASS dar-definition: roles=1 (preview feature)
PASS dar-sync-permissions: skipped: only Admin/Member can sync DAR
PASS dar-opt-in-error: target DAR enabled but not opted in
PASS dar-sync-ok: opted in
PASS agent-scope-complete: scope has workspace, lakehouses, budget, sandbox
PASS agent-scope-missing-detected: empty scope -> 4 problems
ALL LOCAL CHECKS PASSED
```

Negative checks:

```bash
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/preflight.py          # no config -> exit 1
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py        # dry run -> exit 0, no network
```

Expected preflight output (exit code 1):

```text
PREFLIGHT FAILED (no network calls were made):
  - missing FABRIC_WORKSPACE_ID
  - missing FABRIC_CAPACITY_SKU
  - missing FABRIC_REGION
  - missing FABRIC_DEMO_CONFIRMED
```

## 2. Portal manual validation checklist

Tick each box only after observing the stated number in a test workspace; record the date, tenant region and runtime.

- [ ] Workspace is on an F SKU or trial capacity in an approved, non-production workspace.
- [ ] `analytics-spark-notebook-lakehouse-auto-binding` (Public preview): PREVIEW. Enable auto-binding on the notebook, commit, deploy Dev to Test; add a deployment rule for `Bronze_Load` and redeploy. Expect: Without a rule the Test notebook binds to the lakehouse of the same name (`lh_gold`); with the rule `Bronze_Load` binds `lh_bronze_test`. Frozen-cell status is not preserved on deploy.
- [ ] `analytics-spark-notebook-resources-in-git` (GA): Enable Resources in Git for the notebook; commit `lookup.csv`. Expect: File appears under the notebook's resources folder in the repo (**2 KB** in the sample); a set over 50 MB cannot be committed. GA label not stated in the article.
- [ ] `analytics-spark-lakehouse-git-deployment-pipelines` (GA): Sync the lakehouse to Git; open `shortcuts.metadata.json`. Expect: File lists the **3** shortcuts created for the demo. Core lakehouse metadata and shortcut definitions are GA per the article.
- [ ] `analytics-spark-notebook-agentic-tooling` (Public preview): PREVIEW. Use the notebook toolkit, Copilot inline completion or vscode.dev debugging only in the approved scope. Expect: Feature present or absent is recorded. Nothing here is advertised as runnable; feature articles were not retrieved for this pass.
- [ ] `analytics-spark-data-engineering-agent` (Public preview): PREVIEW. Run the data engineering agent only after the scope file validates (workspace, approved lakehouses, budget, sandbox). Expect: Local gate returns 0 problems for the sample scope and 4 for an empty one. The agent acts on authorized lakehouse resources, so cost and sandbox scope must be approved first.
- [ ] `analytics-spark-lakehouse-git-dar-tracking` (Public preview): PREVIEW. Opt the target in, edit a data access role, sync as Admin/Member. Expect: `data-access-roles.json` is tracked (**1** role in the sample). Contributors cannot sync DAR; an un-opted target returns `LakehouseImportUserActionNeededForObjectOverwrite`.
- [ ] `analytics-pbi-agentic-authoring-skills` (GA): Install Skills for Fabric and use the report skill in Power BI Desktop per the release notes; agent-skills authoring started as preview. Expect: Skill is listed and can create a report page from a prompt. Install steps are not scripted (not verified); the row is GA for agentic experiences and custom visuals, preview for the earlier agent-skills item.
- [ ] `analytics-pbi-remote-authoring-mcp-m365-copilot` (Public preview): PREVIEW. Connect an MCP-capable client to the remote Power BI authoring MCP server per the release notes. Expect: Only recorded as available or not. This is the authoring-side MCP; consumption and DAX MCP belongs to the Fabric IQ pages.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric.** Do not run without all of the following.

Prerequisites:

- An approved workspace id, capacity id, approver and expiry date written to a scope file, with `approved_budget_usd` within the script's cap.
- `azure-identity` installed and an Entra identity with the workspace role the relevant REST docs require (see the doc URLs printed by the dry run).
- `python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/preflight.py --config <config.json>` exits 0.

Scope file shape (`<scope-file>`):

```json
{
  "workspace_id": "<workspace-guid>",
  "capacity_id": "<capacity-guid>",
  "approved_budget_usd": 10,
  "approved_by": "<approver>",
  "expires_on": "<YYYY-MM-DD>",
  "notebook_id": "<optional-imported-notebook-guid>"
}
```

Commands:

```bash
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py                                   # dry run (default)
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py --execute --scope-file <scope-file> --ledger <ledger-file>
python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py --execute --cleanup --scope-file <scope-file> --ledger <ledger-file>
```

Manual checks after an executed run:

- [ ] The ledger lists only ids created by this run; each id exists in the portal before cleanup.
- [ ] Polling stayed within the script's bounds and the notebook job (if used) reported `Completed`.
- [ ] After `--cleanup` the listed ids no longer exist and no other item was removed.
- [ ] Portal row checks from section 2 were completed for the capabilities you claim.
