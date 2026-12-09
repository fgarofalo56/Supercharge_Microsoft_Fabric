# 🧪 Test Plan: Capability Refresh Intelligence 05 (data-agents-operations-agent)

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (12): `intel-operations-agent-core`, `intel-operations-agent-investigator-performance`, `intel-operations-agent-pipelines`, `intel-data-agent-core`, `intel-data-agent-sdk-evaluation`, `intel-data-agent-service-principal`, `intel-data-agent-copilot-studio-m365`, `intel-data-agent-foundry-service`, `intel-data-agent-mcp-and-visuals`, `intel-data-agent-topics-nl2sql-rows`, `intel-data-agent-alm-git-deployment`, `intel-operations-agent-observability-investigation`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network, no model calls.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/generate_sample_inputs.py --out temp/data-agents-operations-agent` | `wrote ...` lines, exit 0 (this group hashes synthetic principal ids, so the salt is required; without it the generator exits 2 with a message naming `FABRIC_POC_HASH_SALT`) |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/local_validation.py --inputs temp/data-agents-operations-agent` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/preflight.py` (no `FABRIC_*` or `AZURE_*` variables set) | `PREFLIGHT FAILED`, exit 2 |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 1 and step 2 on 2026-12-04 (default seed):

```text
wrote {out-dir}/bindings.json (205 bytes)
wrote {out-dir}/keywords.json (274 bytes)
wrote {out-dir}/manifests.json (517 bytes)
wrote {out-dir}/mcp_exposed.json (23 bytes)
wrote {out-dir}/metrics.json (1403 bytes)
wrote {out-dir}/pipeline_runs.json (937 bytes)
wrote {out-dir}/published_agents.json (23 bytes)
wrote {out-dir}/questions.json (2494 bytes)
wrote {out-dir}/roles.json (454 bytes)
wrote {out-dir}/sp_configs.json (572 bytes)
wrote {out-dir}/tables.json (374 bytes)
wrote {out-dir}/topics.json (219 bytes)
LOCAL SIMULATION - nothing here ran in Fabric
PASS  every cited table is readable by the asking role
PASS  every answered question cites at least one table
PASS  SAR question from ops_analyst is refused, not answered
PASS  routing accuracy 1.00 >= 0.8
PASS  answers have the expected schema
PASS  rows never exceed 1000
PASS  answers above the cap are flagged truncated
PASS  topics reference only configured tables
PASS  principal ids are 12-char hashes
PASS  service principal + lakehouse + setting on is accepted
PASS  KQL-backed agent is rejected
PASS  managed identity is rejected
PASS  missing tenant setting is rejected
PASS  Foundry agent with two data agents is flagged
PASS  MCP exposes only published agents
PASS  transition fires <= state fires for every machine
PASS  machine M03 sustained heat: 6 state fires, 1 transition
PASS  machine M05 two episodes: 5 state fires, 2 transitions
PASS  quiet machines never fire
PASS  daily action count 11 <= cap 288
PASS  every failed run gets a mapped cause
PASS  advice carries no write action
PASS  dev and test manifests have all required keys
PASS  dev/test differ only in sources and published flag
PASS  coverage map has all 12 row ids of the group
PASS  README mentions every row id (missing: [])
PASS  README carries an availability label for every row
PASS  no row in this group is advertised as runnable while deprecated
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note. Check grounding, permissions and schema or bounded metrics; do not compare exact answer text.

- [ ] `intel-operations-agent-core` (GA): Locally: a state condition fires on every 5-minute evaluation while it holds; a transition condition fires once per crossing; daily action count stays under the cap. In the portal: the agent starts, evaluates on its schedule and the Teams message appears for the approved recipient only.
- [ ] `intel-operations-agent-investigator-performance` (Public preview): Insights list the fired rule and its evidence; the performance view shows run counts. Record exactly what is shown; the preview surface can differ from the article.
- [ ] `intel-operations-agent-pipelines` (Public preview): Locally: each failed run gets a cause from a fixed error-code map and a read-only recommendation (no write action). In the portal: the agent reports the failure for health-monitoring scenarios only.
- [ ] `intel-data-agent-core` (GA): Locally: every cited table is one the asking role can read, and a question about a table the role cannot read is refused instead of answered. In the portal: answers cite only tables the signed-in user can read; compare schema and cited tables, not exact wording.
- [ ] `intel-data-agent-sdk-evaluation` (Public preview): Locally: routing accuracy is a bounded metric (at least 0.8 on the evaluation set) and every answer has the expected schema. In the notebook: score the same checks (cited tables, row count, schema); do not assert exact answer strings.
- [ ] `intel-data-agent-service-principal` (Public preview): Locally: the validator accepts a lakehouse-backed agent with a service principal, and rejects a KQL-backed agent or a managed identity. In the portal: the call succeeds for the lakehouse agent and is refused otherwise.
- [ ] `intel-data-agent-copilot-studio-m365` (GA): The Copilot Studio agent calls the data agent and the answer cites the same tables. A user without a license or without read access gets a refusal. Where Learn pages still say preview, trust the matrix label (GA) but record what you see.
- [ ] `intel-data-agent-foundry-service` (Public preview): Locally: a Foundry agent bound to two data agents is flagged (one data agent per Foundry agent). In the portal: the tool is added once and queries run under the signed-in user's identity.
- [ ] `intel-data-agent-mcp-and-visuals` (GA): Locally: only published agents are exposed over MCP. In the portal: an unpublished agent has no endpoint; the published one returns an answer and, for aggregate questions, a visualization.
- [ ] `intel-data-agent-topics-nl2sql-rows` (Public preview): Locally: results above 1,000 rows are truncated and flagged; every topic maps only to configured sources. In the portal: the answer states the truncation; the graph source (NL2GQL) is preview and optional.
- [ ] `intel-data-agent-alm-git-deployment` (GA): Locally: dev and test manifests have the same required keys and differ only in workspace-bound source ids. In the portal: the deployed agent keeps instructions and example queries; re-point its sources before first use.
- [ ] `intel-operations-agent-observability-investigation` (Public preview): The explanation names the failing activity and error code; the session is read-only and is not saved. Billing for this surface is not currently enabled per the matrix, so record whether you see any capacity usage.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, optional `max_model_calls` of 20 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with at least Viewer on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: one `step N list <ItemType> -> HTTP 200, <count> item(s)` line per item type (DataAgent, OperationsAgent, Notebook); the script then repeats the manual portal and notebook steps. It creates and deletes nothing. Model calls stay at zero unless you add `--allow-model-calls N` within the approved cap, and even then the script only prints notebook steps.

Manual checks after the run: the capacity cost for the period stays within the scope budget; Copilot and AI capacity usage matches the number of questions you asked; every portal-only capability has its observation recorded in Section 2.
