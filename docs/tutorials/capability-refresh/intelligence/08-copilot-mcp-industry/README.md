# 🤖 Capability Refresh Intelligence 08: Copilot, MCP Servers and Industry Solutions

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Intelligence** › **Copilot, MCP Servers and Industry Solutions**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud, no model calls). Part B lists **portal and notebook steps** with expected observations taken from the official articles. 9 of 17 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A casino compliance analyst wants to ask Microsoft 365 Copilot and a Copilot Studio agent about suspicious-activity patterns without being shown data the analyst cannot read, wants coding agents to reach Fabric only through the official MCP servers, and wants to know what Copilot will cost on the capacity. The synthetic inputs are an MCP server catalogue with a deliberately unofficial entry, a tenant-settings checklist, a license matrix, 15 synthetic Copilot usage events, a sensitive-interaction sample for the posture view and an industry-solution lifecycle table. No real users, prompts or tenant values appear. The matrix points to a financial-fraud-detection page for the same compliance pattern.

Use-case page: [Financial fraud detection](../../../../use-cases/financial-fraud-detection.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-rti-mcp-eventhouse-activator-remote` | RTI MCP servers: remote Eventhouse and Activator servers; local RTI MCP server | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-overview) |
| `intel-iq-m365-copilot-chat` | Fabric IQ in Microsoft 365 Copilot Chat (Power BI data answers) | **GA** | [Learn](https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview) |
| `intel-iq-copilot-cowork-plugin` | Fabric IQ plugin in Copilot Cowork | **GA** | [Learn](https://learn.microsoft.com/fabric/iq/connectors/cowork-overview) |
| `intel-iq-agent-builder-copilot-studio` | Fabric IQ in Microsoft 365 Agent Builder and Copilot Studio | **GA** | [Learn](https://learn.microsoft.com/fabric/iq/connectors/agent-builder-overview) |
| `intel-iq-microsoft-copilot-in-powerbi-fabric` | Microsoft Copilot in Power BI and Fabric (embedded entry points) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/connectors/copilot-power-bi-fabric) |
| `intel-iq-mcp-server` | Fabric IQ MCP server (Power BI semantic models, DAX) | **GA** | [Learn](https://learn.microsoft.com/fabric/iq/connectors/fabric-iq-mcp) |
| `intel-mcp-fabric-core-remote` | Fabric Core MCP Server (remote) | **GA** | [Learn](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/overview-core-mcp-server) |
| `intel-mcp-other-servers-preview` | Other Fabric MCP servers: Data Warehouse MCP (preview), OneLake MCP (preview), Data Factory MCP (preview), Operations agent MCP, Eventhouse/Activator remote (preview) | **Public preview** | [Learn](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/fabric-mcp-servers-list) |
| `intel-copilot-in-fabric-admin-and-regions` | Copilot in Fabric: tenant settings, Fabric Copilot capacities, worldwide availability | **GA** | [Learn](https://learn.microsoft.com/fabric/admin/service-admin-portal-copilot) |
| `intel-dspm-for-ai-copilots-data-agents` | Data Security Posture Management for AI: Fabric Copilots and data agents | **Public preview** | [Learn](https://learn.microsoft.com/fabric/governance/microsoft-purview-fabric) |
| `intel-industry-healthcare-data-solutions` | Healthcare data solutions in Microsoft Fabric (FHIR, OMOP, DICOM, claims, SDOH) | **GA** | [Learn](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/overview) |
| `intel-industry-dax-copilot-integration` | DAX Copilot integration with Fabric (conversational data in OneLake) | **GA** | [Learn](https://learn.microsoft.com/industry/healthcare/dax-copilot-integration/overview) |
| `intel-iq-foundry-fabric-iq-connect` | Fabric IQ in Microsoft Foundry (custom agents via hosted MCP servers) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/connectors/overview) |
| `intel-mcp-ontology-server` | Ontology MCP server (entities, relationships, definitions for agents) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server) |
| `intel-mcp-operations-agent-server` | Operations agent MCP server (remote) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-remote-operations-agent) |
| `intel-industry-dax-copilot-data-transformation` | Healthcare data solutions: DAX Copilot data transformation (preview) | **Public preview** | [Learn](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/dax-copilot-data-transformation-overview) |
| `intel-industry-orchestrate-multimodal-ai-insights` | Healthcare data solutions: Orchestrate multimodal AI insights (preview) | **Public preview** | [Learn](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/orchestrate-multimodal-ai-insights-overview) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant. Availability applies per sub-feature: a GA parent does not make its preview children GA.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | A region where Copilot in Fabric is available; the feature page lists the regions and the cross-geo processing rule. The Fabric IQ MCP server is not available in sovereign clouds and Fabric IQ items are not supported in GCC High. |
| SKU | Paid Fabric capacity (F2 or larger, or P1 or larger). Copilot in Fabric also works with a Fabric Copilot capacity. Trial capacity does not cover every item. |
| License and AI capacity | Copilot and AI capacity usage is metered on the capacity. Microsoft 365 Copilot Chat and Cowork need a Microsoft 365 Copilot Premium license (Cowork also usage-based billing). Copilot in Power BI and Fabric works with Basic and Premium licenses. Healthcare data solutions and DAX Copilot have their own licensing. |
| Tenant settings | Copilot and Azure OpenAI tenant settings; cross-geo AI processing when outside US/EU; two Fabric settings plus the Microsoft 365 admin center setting for Copilot Chat; Foundry project costs apply to the Foundry row. |
| Permissions | Item.Read.All and Item.Execute.All delegated for the Fabric IQ MCP server; MCP servers act with the caller's own Fabric permissions (Entra sign-in over Streamable HTTP). |

Use only servers from the official Fabric MCP catalogue (see the Fabric MCP feature page). The industry rows are **assessment-only** here: the nonprofit and sustainability offers are deprecated and are never presented as runnable, and the healthcare delivery model changed from 2026-08-03 and 2026-10-01.

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library plus `pyyaml`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data with a deterministic stub in place of any model. A pass means the demo logic is sound (grounding, permissions, schema, bounded metrics); it says nothing about the service and does not compare model answer text.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/copilot-mcp-industry`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/local_validation.py --inputs <out-dir>
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned read-only REST calls each with its documentation link, the portal and notebook steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is **read-only**: it lists workspace items of the types this group uses (`DataAgent`, `OperationsAgent`, `Ontology`) with the documented List Items API and prints counts. It creates and deletes nothing. Everything else is a portal or notebook step; no preview REST API is called.

To run it you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "max_model_calls": 0, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

`max_model_calls` is optional (default 0, ceiling 20). Model calls are opt-in: `--allow-model-calls N` only prints the bounded notebook steps, and N may not exceed that cap. Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script retries only 429/503 (bounded) and pages at most 5 times.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Expected observations are grounding, permission and schema checks plus bounded metrics, never exact model answer strings. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-rti-mcp-eventhouse-activator-remote`: RTI MCP servers: remote Eventhouse and Activator servers; local RTI MCP server

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: none observed
- **Do**: Run the local catalogue check. In an MCP client you control, add the remote Eventhouse or Activator server (preview) from the official catalogue and list its tools.
- **Expect**: Locally: preview servers are labelled preview and only catalogue servers are accepted. In the client: the tool list loads after Entra sign-in and a query returns only data your own account can read.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: official catalogue only, preview labelled; then record the portal observation in your run notes.

#### `intel-iq-m365-copilot-chat`: Fabric IQ in Microsoft 365 Copilot Chat (Power BI data answers)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Needs Microsoft 365 Copilot Premium license; tenant settings (M365 admin center + 2 Fabric); cross-geo processing outside US/EU; not available in regions where Power BI is the only Fabric workload; MCP server not in sovereign clouds. iq/connectors/overview full fetch: M365 Copilot Chat = Generally available; Cowork plugin and Agent Builder capability GA; Copilot in Power BI and Fabric = Preview; Foundry = Preview; Fabric IQ MCP server GA; MCP server not available in sovereign clouds
- **Do**: Run the local license and permission-trimming check. In Microsoft 365 Copilot Chat with the Fabric IQ plugin enabled, ask one question about a Power BI semantic model as a licensed user and as an unlicensed user.
- **Expect**: Locally: the licensed user sees only semantic models they can read and the unlicensed user is refused. In the portal: the answer cites the semantic model; no answer for a model without Read.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: license and permission trimming; then record the portal observation in your run notes.

#### `intel-iq-copilot-cowork-plugin`: Fabric IQ plugin in Copilot Cowork

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/iq/connectors/cowork-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Needs M365 Copilot Premium and usage-based Cowork billing.
- **Do**: Enable the Fabric IQ plugin in Copilot Cowork for one licensed test user and ask one question.
- **Expect**: The plugin answers from the semantic model within the user's permissions. Record the Cowork usage-based billing you see; it is separate from Fabric capacity.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-iq-agent-builder-copilot-studio`: Fabric IQ in Microsoft 365 Agent Builder and Copilot Studio

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/iq/connectors/agent-builder-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Copilot Studio availability: see Copilot Studio docs (not resolved in this lane).
- **Do**: In Microsoft 365 Agent Builder or Copilot Studio, add a Fabric IQ source (a data agent or ontology) to a test agent and ask one question.
- **Expect**: The agent answers with citations from the source and a user without access is refused. Copilot Studio availability is documented in the Copilot Studio docs, so record your tenant's behaviour.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-iq-microsoft-copilot-in-powerbi-fabric`: Microsoft Copilot in Power BI and Fabric (embedded entry points)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/connectors/copilot-power-bi-fabric))
- **Mode**: Portal (manual)
- **Restrictions**: Basic and Premium licenses; no Premium workspace required.
- **Do**: Open the embedded Microsoft Copilot entry points in Power BI and Fabric (preview) with a Basic or Premium license and ask one question about a synthetic report.
- **Expect**: The answer is grounded in the report's semantic model; a Premium workspace is not required. Record the entry points you actually see.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-iq-mcp-server`: Fabric IQ MCP server (Power BI semantic models, DAX)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/iq/connectors/fabric-iq-mcp))
- **Mode**: Local simulation plus portal
- **Restrictions**: Delegated Item.Read.All and Item.Execute.All; not available in sovereign clouds.
- **Do**: Run the local scope check. Connect an MCP client to the Fabric IQ MCP server with an Entra work account and ask it to list semantic models.
- **Expect**: Locally: the delegated scopes Item.Read.All and Item.Execute.All are both required and sovereign clouds are refused. In the client: only semantic models you can read are listed.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: delegated scopes and sovereign-cloud rule; then record the portal observation in your run notes.

#### `intel-mcp-fabric-core-remote`: Fabric Core MCP Server (remote)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/overview-core-mcp-server))
- **Mode**: Local simulation plus portal
- **Restrictions**: Streamable HTTP + Entra sign-in; acts with caller's permissions. Item 6 (ops) may also claim; keep single owner = intel lane docs.
- **Do**: Run the local catalogue check. Connect an MCP client to the Fabric Core remote server and list workspaces.
- **Expect**: Locally: the Core server is in the catalogue as GA. In the client: workspaces listed equal those your account can see; a write tool is used only on a scratch workspace and only after you read the tool description.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: official catalogue GA entry; then record the portal observation in your run notes.

#### `intel-mcp-other-servers-preview`: Other Fabric MCP servers: Data Warehouse MCP (preview), OneLake MCP (preview), Data Factory MCP (preview), Operations agent MCP, Eventhouse/Activator remote (preview)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/fabric-mcp-servers-list))
- **Mode**: Local simulation plus portal
- **Restrictions**: Cross-lane (dm/analytics/ops); intel lane owns the AI-agent overview only. MCP catalogue (search excerpts 2026-12-04): Data Warehouse MCP server (Preview); RTI MCP overview titled (preview); remote servers: Core, Data Warehouse, Eventhouse, Activator, Operations agent, Fabric IQ, Power BI Authoring, data agent as MCP, Ontology
- **Do**: Run the local preview-label check, then add one preview server (Warehouse, OneLake or Data Factory) in a client and list its tools.
- **Expect**: Locally: each preview server is labelled preview and an unofficial server name is rejected. In the client: the tool list matches the official catalogue entry; do not add servers that are not in the catalogue.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: unofficial server rejected; then record the portal observation in your run notes.

#### `intel-copilot-in-fabric-admin-and-regions`: Copilot in Fabric: tenant settings, Fabric Copilot capacities, worldwide availability

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/admin/service-admin-portal-copilot))
- **Mode**: Local simulation plus portal
- **Restrictions**: Cross-geo processing setting; individual AI features may be preview (aka.ms/fabric/copilot-ai-feature-status).
- **Do**: Run the local tenant-settings and consumption check. In the admin portal, read (do not change) the Copilot settings and the Fabric Copilot capacity page; compare them to the checklist.
- **Expect**: Locally: every capability's required settings are listed, cross-geo is flagged outside US/EU, and the synthetic Copilot usage stays under the CU-second budget. In the portal: settings match what you recorded; some AI features may still be preview.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: tenant settings and consumption budget; then record the portal observation in your run notes.

#### `intel-dspm-for-ai-copilots-data-agents`: Data Security Posture Management for AI: Fabric Copilots and data agents

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/governance/microsoft-purview-fabric))
- **Mode**: Local simulation plus portal
- **Restrictions**: Cross-lane with Security (ops).
- **Do**: Run the local posture-flag check. In Microsoft Purview, open Data Security Posture Management for AI (preview) and find the Fabric Copilot and data agent activity.
- **Expect**: Locally: interactions touching labelled items are flagged and the flagged count equals an independent count. In Purview: the same item types appear; record what is visible, this overlaps the security walkthrough.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: sensitive-interaction flags; then record the portal observation in your run notes.

#### `intel-industry-healthcare-data-solutions`: Healthcare data solutions in Microsoft Fabric (FHIR, OMOP, DICOM, claims, SDOH)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Delivery model changing: from Aug 3 2026 downloadable source package; from Oct 1 2026 only existing customers can deploy the managed solution; managed support ends Dec 31 2027. Discover-and-build-cohorts and clinical-notes enrichment discontinued Nov 2025. Full fetch 2026-12-04: delivery model changed (downloadable package from 2026-08-03; only existing customers may deploy the managed solution from 2026-10-01; managed support ends 2027-12-31). Components without a stage label: foundations (FHIR), OMOP, DICOM, AHDS export, CMS claims, SDOH, Customer Insights data prep, care management and patient outreach analytics
- **Do**: Run the local lifecycle check; this row is an assessment, not a deployment. Read the delivery-model dates on the official page and decide whether you are an existing customer.
- **Expect**: Locally: a new customer cannot deploy the managed solution after 2026-10-01 and managed support ends 2027-12-31. In the portal: nothing is deployed by this repo.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: lifecycle and delivery rules; then record the portal observation in your run notes.

#### `intel-industry-dax-copilot-integration`: DAX Copilot integration with Fabric (conversational data in OneLake)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/industry/healthcare/dax-copilot-integration/overview))
- **Mode**: Portal (manual)
- **Restrictions**: Needs a Dragon Ambient eXperience (DAX) Copilot subscription (Nuance); raw transcripts and audio land in a lakehouse organised by date. Child capabilities DAX Copilot data transformation (preview) and Orchestrate multimodal AI insights (preview) are tracked as separate rows.
- **Do**: Assessment only: confirm whether you hold a Dragon Ambient eXperience Copilot subscription; do not deploy with synthetic data.
- **Expect**: Without the subscription there is nothing to run. With it, transcripts and audio land in a lakehouse organised by date; record that structure only, never content.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-iq-foundry-fabric-iq-connect`: Fabric IQ in Microsoft Foundry (custom agents via hosted MCP servers)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/connectors/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Foundry project, model and agent service costs apply; ontologies and data agents have different auth and capacity requirements.
- **Do**: Run the local connection-config check. In a Foundry project (preview), add a Fabric IQ hosted MCP server (ontology or data agent) as a tool to a test agent.
- **Expect**: Locally: the ontology and data agent connections need different auth settings and neither is left empty. In Foundry: the tool lists and one question returns a grounded answer; Foundry model and agent costs apply.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: Foundry connection config; then record the portal observation in your run notes.

#### `intel-mcp-ontology-server`: Ontology MCP server (entities, relationships, definitions for agents)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server))
- **Mode**: Local simulation plus portal
- **Restrictions**: Stage inherited from ontology (preview); seen only in the MCP server catalogue excerpt, article not fetched in full.
- **Do**: Run the local catalogue check. Connect an MCP client to the Ontology MCP server (preview) and list entity types.
- **Expect**: Locally: the server is preview and tied to the ontology stage. In the client: entity types and relationships match the ontology item; the article was not fully verified in the matrix, so record what you see.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: preview label inherited from ontology; then record the portal observation in your run notes.

#### `intel-mcp-operations-agent-server`: Operations agent MCP server (remote)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-remote-operations-agent))
- **Mode**: Local simulation plus portal
- **Restrictions**: MCP in RTI overview is titled (preview); configures instructions, playbooks and start/stop.
- **Do**: Run the local catalogue check. Connect an MCP client to the operations agent MCP server (preview) and read the agent's instructions; do not start the agent unless you need to.
- **Expect**: Locally: the server is preview. In the client: instructions, playbooks and start/stop tools are listed; starting the agent consumes Copilot and AI capacity.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: preview label; then record the portal observation in your run notes.

#### `intel-industry-dax-copilot-data-transformation`: Healthcare data solutions: DAX Copilot data transformation (preview)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/dax-copilot-data-transformation-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Terms of service via DAX Copilot account executive.
- **Do**: Assessment only (preview): read the official overview and the terms-of-service note; do not deploy.
- **Expect**: Terms of service come through the DAX Copilot account executive; record that you did not deploy. The row is never advertised as runnable here.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-industry-orchestrate-multimodal-ai-insights`: Healthcare data solutions: Orchestrate multimodal AI insights (preview)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/orchestrate-multimodal-ai-insights-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Managed-solution deployment only for existing customers after 2026-10-01.
- **Do**: Run the local lifecycle check. Assessment only (preview): read the official overview; the managed solution is deployable only by existing customers after 2026-10-01.
- **Expect**: Locally: the deployment rule blocks a new customer. In the portal: nothing is deployed by this repo.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: deployment rule for new customers; then record the portal observation in your run notes.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| MCP client cannot sign in | Use an Entra work or school account with the required delegated scopes; personal accounts do not work for the Fabric IQ server. |
| Copilot answers 'no data' | Check the license, the tenant settings checklist and that the signed-in user can read the semantic model; do not grant extra access to make it answer. |
| Server not in the client's list | Use only the official catalogue; do not install a community server that claims to be Fabric. |
| Industry solution cannot be deployed | Check the delivery-model dates; new customers cannot deploy the managed healthcare solution after 2026-10-01 and the nonprofit and sustainability offers are deprecated. |
| Smoke test returns HTTP 403 for an item type | Your identity lacks Viewer on the workspace; request it or record the refusal as the expected permission result. |
| Smoke test returns HTTP 429 | The script honours Retry-After up to 60 seconds and 4 attempts; wait and rerun once. |

## 💰 Cost bounds

Local simulation costs nothing and uses a synthetic usage list with a made-up rate for illustration only; read the real Copilot capacity consumption rates on Learn. Copilot in Fabric, data agents and the operations agent draw on Copilot and AI capacity; Cowork has separate usage-based billing; Foundry model and agent service costs apply to the Foundry row. Ask at most the approved number of questions (scope `max_model_calls`, ceiling 20). The read-only smoke test consumes no AI capacity.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Smoke test: creates nothing, deletes nothing.
- Portal and clients: remove only the MCP server entries, test agents and plugin enablements you added, recorded by name in your run notes; revoke any consent you granted to a test client.
- Do not delete anything in Purview or the admin portal; those steps are read-only.

## 🔗 Related

- [Copilot configuration](../../../../features/ai-copilot-configuration.md)
- [Fabric IQ conversational analytics](../../../../features/fabric-iq-conversational-analytics.md)
- [Fabric MCP](../../../../features/fabric-mcp.md)
- [Industry solutions](../../../../features/industry-solutions.md)
- [Use case: Financial fraud detection](../../../../use-cases/financial-fraud-detection.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `copilot-mcp-industry`)
