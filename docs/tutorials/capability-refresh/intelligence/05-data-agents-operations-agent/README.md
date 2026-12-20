# 🤖 Capability Refresh Intelligence 05: Data Agents and Operations Agents

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Intelligence** › **Data Agents and Operations Agents**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud, no model calls). Part B lists **portal and notebook steps** with expected observations taken from the official articles. 6 of 11 capabilities here are **public preview**, and one more row is kept only as a retirement note; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A casino floor-operations team wants to ask questions of slot telemetry and maintenance tickets in plain language (data agent), and to have a monitoring agent notice a machine whose temperature stays high and notify a Teams channel (operations agent). The synthetic inputs are four tables with per-role read permissions, 12 evaluation questions, a 5-minute metric series for six machines, a service principal configuration with deliberate defects, and a short list of failed pipeline runs. There is no patient, player or employee data: principals are synthetic role names and their identifiers are salted hashes (`FABRIC_POC_HASH_SALT`). The matrix points to a healthcare-operations use-case page for the same pattern.

Use-case page: [Commercial healthcare operations](../../../../use-cases/commercial-healthcare-operations.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-operations-agent-core` | Operations agent (Eventhouse or ontology knowledge, playbook, Teams actions) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent) |
| `intel-operations-agent-investigator-performance` | Operations agent: investigator insights, performance view, Workspace OAP | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent-actions) |
| `intel-operations-agent-pipelines` | Operations agent for pipelines (Data Factory) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/operations-agent-for-pipelines) |
| `intel-data-agent-core` | Fabric data agent (lakehouse, warehouse, semantic model, KQL, mirrored DB, ontology sources) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/concept-data-agent) |
| `intel-data-agent-sdk-evaluation` | Data agent Python SDK and evaluation | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-end-to-end-tutorial) |
| `intel-data-agent-service-principal` | Data agent service principal authentication | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-service-principal) |
| `intel-data-agent-copilot-studio-m365` | Data agent in Copilot Studio (GA) and Microsoft 365 Copilot | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-studio-tool) |
| `intel-data-agent-foundry-service` | Data agent in Azure AI Foundry Agent Service (and observability): retiring, not part of this walkthrough | **Deprecated** | [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-foundry) |
| `intel-data-agent-mcp-and-visuals` | Data agent as MCP server (tasks GA), data agent visualizations (GA), source routing (GA) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server) |
| `intel-data-agent-topics-nl2sql-rows` | Data agent topics, schema object descriptions and NL2SQL on the standard runtime (the 1,000-row limit and the graph source are Public preview) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-runtime) |
| `intel-data-agent-alm-git-deployment` | Data agent ALM: diagnostics, Git integration and deployment pipelines | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/concept-data-agent) |
| `intel-operations-agent-observability-investigation` | Fabric observability investigation (operations agent explains failed pipeline runs from Monitor hub) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent/fabric-observability-investigation-overview) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant. Availability applies per sub-feature: a GA parent does not make its preview children GA.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | A capacity region where Copilot and Azure OpenAI features are available. Operations agents need the cross-geo AI setting enabled if your capacity is outside the US and EU. |
| SKU | F2 or larger (or P1 or larger) paid Fabric capacity. Operations agents are not available on trial capacity. |
| License and AI capacity | Fabric capacity with Copilot enabled. Data agent and operations agent questions consume Copilot and AI capacity (Copilot and AI meter). Teams is needed for operations agent actions and recipients. |
| Tenant settings | Copilot, Azure OpenAI processing and (outside US/EU) cross-geo processing; 'Service principals can use Fabric APIs' only for the service principal row; the Teams integration for the operations agent. |
| Permissions | Contributor on a scratch workspace; Read on only the source items an agent should see. Use a second, lower-privileged test user to check permission trimming. |

Notebook steps for the SDK rows use the preview `fabric.dataagent.client` package inside a Fabric notebook; they are not run by this repo.

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library plus `pyyaml`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data with a deterministic stub in place of any model. A pass means the demo logic is sound (grounding, permissions, schema, bounded metrics); it says nothing about the service and does not compare model answer text.

**Step A1. Generate deterministic inputs.** Working directory: repository root. This script hashes synthetic principal ids and therefore requires `FABRIC_POC_HASH_SALT`; set it to any non-empty value.

```bash
FABRIC_POC_HASH_SALT=<any-non-empty-value> python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/data-agents-operations-agent`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/local_validation.py --inputs <out-dir>
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned read-only REST calls each with its documentation link, the portal and notebook steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is **read-only**: it lists workspace items of the types this group uses (`DataAgent`, `OperationsAgent`, `Notebook`) with the documented List Items API and prints counts. It creates and deletes nothing. Everything else is a portal or notebook step; no preview REST API is called.

To run it you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "max_model_calls": 0, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

`max_model_calls` is optional (default 0, ceiling 20). Model calls are opt-in: `--allow-model-calls N` only prints the bounded notebook steps, and N may not exceed that cap. Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script retries only 429/503 (bounded) and pages at most 5 times.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Expected observations are grounding, permission and schema checks plus bounded metrics, never exact model answer strings. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-operations-agent-core`: Operations agent (Eventhouse or ontology knowledge, playbook, Teams actions)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent))
- **Mode**: Local simulation plus portal
- **Restrictions**: Not on trial capacity; needs Teams, Copilot and Azure OpenAI tenant settings; cross-geo setting outside US/EU; delegated (OBO) identity with Entra Agent ID; rules run every 5 minutes (state vs transition conditions); not supported in GCC High per repo note. Conflicting stale wording: real-time-intelligence-compare says "Operations agent (preview)" and the tenant setting cites preview terms.
- **Do**: Run the local rule model (state vs transition conditions on a 5-minute series). In the portal, create an operations agent on a scratch Eventhouse table, write goals and instructions, define one playbook action to a Teams recipient and start it.
- **Expect**: Locally: a state condition fires on every 5-minute evaluation while it holds; a transition condition fires once per crossing; daily action count stays under the cap. In the portal: the agent starts, evaluates on its schedule and the Teams message appears for the approved recipient only.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: state vs transition rules, action cap; then record the portal observation in your run notes.

#### `intel-operations-agent-investigator-performance`: Operations agent: investigator insights, performance view, Workspace OAP

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent-actions))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: Open the agent after at least one rule has fired and look for the investigator insights and the performance view (preview). If your tenant offers Workspace outbound access protection, note the setting but do not change it.
- **Expect**: Insights list the fired rule and its evidence; the performance view shows run counts. Record exactly what is shown; the preview surface can differ from the article.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-operations-agent-pipelines`: Operations agent for pipelines (Data Factory)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-factory/operations-agent-for-pipelines))
- **Mode**: Local simulation plus portal
- **Restrictions**: Health-monitoring scenarios only; cross-lane with Data Factory (dm). Observability investigation (agent-assisted pipeline failure analysis from Monitor hub) has its own preview row
- **Do**: Run the local pipeline-failure classification. In the portal, start the operations agent for pipelines (preview) on a scratch workspace and let it watch one pipeline you fail on purpose.
- **Expect**: Locally: each failed run gets a cause from a fixed error-code map and a read-only recommendation (no write action). In the portal: the agent reports the failure for health-monitoring scenarios only.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: failure classification, read-only; then record the portal observation in your run notes.

#### `intel-data-agent-core`: Fabric data agent (lakehouse, warehouse, semantic model, KQL, mirrored DB, ontology sources)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/concept-data-agent))
- **Mode**: Local simulation plus portal
- **Restrictions**: Needs F2+/P1+; cross-geo AI processing setting; standalone Copilot setting for Copilot scenarios. Several child Learn pages (tutorial, SP, Copilot Studio consume, Foundry) still carry preview banners. CONFLICT noted 2026-12-04: concept-data-agent (full fetch) says "generally available feature" while copilot-ai-feature-state lists Data agent as Preview. Kept GA (specific article); up to 5 data sources, 100 example queries per source, responses capped at 25 rows x 25 columns, English only, read-only; Purview protections for agents are preview
- **Do**: Run the local permission-trimmed grounding check. In the portal, create a data agent over a lakehouse with the four synthetic tables, add instructions and example queries, and ask the 12 evaluation questions.
- **Expect**: Locally: every cited table is one the asking role can read, and a question about a table the role cannot read is refused instead of answered. In the portal: answers cite only tables the signed-in user can read; compare schema and cited tables, not exact wording.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: permission-trimmed grounding; then record the portal observation in your run notes.

#### `intel-data-agent-sdk-evaluation`: Data agent Python SDK and evaluation

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-science/data-agent-end-to-end-tutorial))
- **Mode**: Local simulation plus portal
- **Restrictions**: End-to-end tutorial carries preview banner.
- **Do**: Run the local evaluation harness against the deterministic stub. In a Fabric notebook, use the preview SDK `fabric.dataagent.client` to run the same evaluation set, with `--allow-model-calls` bounding how many questions you send.
- **Expect**: Locally: routing accuracy is a bounded metric (at least 0.8 on the evaluation set) and every answer has the expected schema. In the notebook: score the same checks (cited tables, row count, schema); do not assert exact answer strings.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: evaluation metrics against a stub; then record the portal observation in your run notes.

#### `intel-data-agent-service-principal`: Data agent service principal authentication

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-science/data-agent-service-principal))
- **Mode**: Local simulation plus portal
- **Restrictions**: Needs 'Service principals can use Fabric APIs' tenant setting.
- **Do**: Run the local configuration validator. In the portal, enable the tenant setting for service principals, give one app registration access to the workspace and call a published agent as that principal (preview).
- **Expect**: Locally: the validator accepts a lakehouse-backed agent with a service principal, and rejects a KQL-backed agent or a managed identity. In the portal: the call succeeds for the lakehouse agent and is refused otherwise.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: auth configuration rules; then record the portal observation in your run notes.

#### `intel-data-agent-copilot-studio-m365`: Data agent in Copilot Studio (GA) and Microsoft 365 Copilot

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-studio-tool))
- **Mode**: Portal (manual)
- **Restrictions**: Needs M365 Copilot licence; same tenant/account; published agent. Older Learn page 'Consume ... Copilot Studio (preview)' still says preview; newer 'Add as a tool' page and whats-new GA row prevail. Data agent feedback in M365 Copilot is preview.
- **Do**: Publish the data agent, then add it as a tool in a Copilot Studio agent in the same tenant and ask one question from a user who has a Microsoft 365 Copilot license.
- **Expect**: The Copilot Studio agent calls the data agent and the answer cites the same tables. A user without a license or without read access gets a refusal. Where Learn pages still say preview, trust the matrix label (GA) but record what you see.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-data-agent-foundry-service`: Data agent in Azure AI Foundry Agent Service (retiring; not part of this walkthrough)

- **Availability**: **Deprecated** ([official article](https://learn.microsoft.com/fabric/data-science/data-agent-foundry)). Read 2026-12-15, the article says: "This integration is retiring and replaced by the Fabric IQ (OneLake Catalog) tool. Starting November 6, 2026, it won't be supported." The article is still titled "(preview)".
- **Mode**: None. This row was removed from the local simulation coverage and from the portal steps on 2026-12-15.
- **Do**: Don't build a new Foundry agent on the Microsoft Fabric tool. For an existing one, follow the migration article, [Consume Fabric data agent from Microsoft Foundry via Fabric IQ](https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq) (public preview; matrix row `intel-data-agent-foundry-fabric-iq-tool`, no demo yet).
- **Expect**: Nothing to observe here. The sample inputs still contain a Foundry binding and `local_validation.py` still flags a Foundry agent bound to two data agents, but that check no longer stands for a supported capability.
- **Verify**: Nothing to verify for this row.

#### `intel-data-agent-mcp-and-visuals`: Data agent as MCP server (tasks GA), data agent visualizations (GA), source routing (GA)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server))
- **Mode**: Local simulation plus portal
- **Restrictions**: Published agent required for MCP.
- **Do**: Run the local MCP exposure check. In the portal, publish the agent, copy its MCP endpoint and ask a question that returns a chart.
- **Expect**: Locally: only published agents are exposed over MCP. In the portal: an unpublished agent has no endpoint; the published one returns an answer and, for aggregate questions, a visualization.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: published-only MCP exposure; then record the portal observation in your run notes.

#### `intel-data-agent-topics-nl2sql-rows`: Data agent topics, schema object descriptions and NL2SQL on the standard runtime

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/data-agent-runtime))
- **Mode**: Local simulation plus portal
- **Restrictions**: Topics apply to SQL sources only. The 1,000-row limit and the graph (NL2GQL) source are Public preview.
- **Do**: Run the local result-cap and topic checks. In the portal, configure two topics and ask a question that returns more than 1,000 rows.
- **Expect**: Locally: results above 1,000 rows are truncated and flagged; every topic maps only to configured sources. In the portal: the answer states the truncation; the graph source (NL2GQL) is preview and optional.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: 1,000-row cap and topics; then record the portal observation in your run notes.

#### `intel-data-agent-alm-git-deployment`: Data agent ALM: diagnostics, Git integration and deployment pipelines

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/concept-data-agent))
- **Mode**: Local simulation plus portal
- **Restrictions**: Article states no separate stage; sits inside the page that calls the data agent generally available (see conflict note on the core row).
- **Do**: Run the local manifest diff. In the portal, connect the workspace to Git, commit the data agent, and move it through a deployment pipeline to a second scratch workspace.
- **Expect**: Locally: dev and test manifests have the same required keys and differ only in workspace-bound source ids. In the portal: the deployed agent keeps instructions and example queries; re-point its sources before first use.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: manifest diff; then record the portal observation in your run notes.

#### `intel-operations-agent-observability-investigation`: Fabric observability investigation (operations agent explains failed pipeline runs from Monitor hub)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent/fabric-observability-investigation-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Pipeline run failures only; read-only; session not saved; billing not currently enabled.
- **Do**: In the Monitor hub, open a failed pipeline run you created on purpose and ask the operations agent to investigate it (preview).
- **Expect**: The explanation names the failing activity and error code; the session is read-only and is not saved. Billing for this surface is not currently enabled per the matrix, so record whether you see any capacity usage.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Operations agent cannot be created | Check that the workspace is on a paid (non-trial) capacity and that the Copilot, Azure OpenAI and Teams tenant settings are enabled. |
| Data agent answers cite no table | Confirm the agent has at least one source with the signed-in user's read access; add example queries; do not loosen permissions to make it answer. |
| Service principal call returns 401 or 403 | Enable the tenant setting for service principals, grant the workspace role, and remember KQL-backed agents and managed identities are not supported in preview. |
| SDK import fails | The `fabric.dataagent.client` package is preview and only present in a Fabric notebook runtime; do not install look-alike packages. |
| Smoke test returns HTTP 403 for an item type | Your identity lacks Viewer on the workspace; request it or record the refusal as the expected permission result. |
| Smoke test returns HTTP 429 | The script honours Retry-After up to 60 seconds and 4 attempts; wait and rerun once. |

## 💰 Cost bounds

Local simulation costs nothing. Data agent and operations agent calls draw on Copilot and AI capacity; an operations agent that is left running keeps evaluating every 5 minutes, so stop it as soon as you have your observation. Ask at most the approved number of evaluation questions (scope `max_model_calls`, ceiling 20). The read-only smoke test lists items and consumes no AI capacity.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Smoke test: creates nothing, deletes nothing.
- Portal: stop the operations agent first, then delete only the data agent, operations agent, notebook and Teams channel you created, recorded by name and item id in your run notes.
- Remove the app registration and its workspace role only if you created them for the service principal row.

## 🔗 Related

- [Data agents](../../../../features/data-agents.md)
- [Data agent API and SDK](../../../../features/data-agent-api.md)
- [Operations agent](../../../../features/operations-agent.md)
- [Fabric IQ](../../../../features/fabric-iq.md)
- [Use case: Commercial healthcare operations](../../../../use-cases/commercial-healthcare-operations.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `data-agents-operations-agent`)
