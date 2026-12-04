# 🧪 Test Plan: Capability Refresh Intelligence 08 (copilot-mcp-industry)

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (17): `intel-rti-mcp-eventhouse-activator-remote`, `intel-iq-m365-copilot-chat`, `intel-iq-copilot-cowork-plugin`, `intel-iq-agent-builder-copilot-studio`, `intel-iq-microsoft-copilot-in-powerbi-fabric`, `intel-iq-mcp-server`, `intel-mcp-fabric-core-remote`, `intel-mcp-other-servers-preview`, `intel-copilot-in-fabric-admin-and-regions`, `intel-dspm-for-ai-copilots-data-agents`, `intel-industry-healthcare-data-solutions`, `intel-industry-dax-copilot-integration`, `intel-iq-foundry-fabric-iq-connect`, `intel-mcp-ontology-server`, `intel-mcp-operations-agent-server`, `intel-industry-dax-copilot-data-transformation`, `intel-industry-orchestrate-multimodal-ai-insights`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network, no model calls.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/generate_sample_inputs.py --out temp/copilot-mcp-industry` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/local_validation.py --inputs temp/copilot-mcp-industry` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/preflight.py` (no `FABRIC_*` or `AZURE_*` variables set) | `PREFLIGHT FAILED`, exit 2 |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 1 and step 2 on 2026-12-04 (default seed):

```text
wrote {out-dir}/catalogue.json (995 bytes)
wrote {out-dir}/consumption.json (75 bytes)
wrote {out-dir}/foundry.json (307 bytes)
wrote {out-dir}/industry.json (798 bytes)
wrote {out-dir}/interactions.json (1071 bytes)
wrote {out-dir}/licenses.json (537 bytes)
wrote {out-dir}/requested.json (401 bytes)
wrote {out-dir}/tenant_settings.json (495 bytes)
wrote {out-dir}/usage.json (1246 bytes)
LOCAL SIMULATION - nothing here ran in Fabric
PASS  official GA and preview servers are accepted with matching stage
PASS  unofficial server is rejected
PASS  preview server claimed as GA is rejected
PASS  Eventhouse, Activator, Operations agent, Warehouse, OneLake, Data Factory, Ontology are preview
PASS  Core, Fabric IQ and data agent servers are GA
PASS  Fabric IQ server needs both delegated scopes
PASS  Fabric IQ server is refused in a sovereign cloud
PASS  licensed analyst sees only models they can read
PASS  unlicensed user is refused
PASS  model nobody can read is never shown
PASS  limited user sees fewer models than the analyst
PASS  operations agent is missing only cross-geo
PASS  M365 Copilot Chat is missing exactly the Fabric IQ plugin and cross-geo
PASS  synthetic Copilot usage 204 CU-s <= budget 300 (synthetic rate for illustration only)
PASS  flagged confidential interactions equal an independent count
PASS  Foundry connections have auth set and are distinct tools
PASS  estimated Foundry calls within the cap of 20
PASS  deprecated solutions are never deployable
PASS  healthcare solution: new customer blocked, existing allowed
PASS  DAX-dependent solutions need a subscription (existing customer proxy)
PASS  multimodal insights blocked for new customers after 2026-10-01
PASS  coverage map has all 17 row ids of the group
PASS  README mentions every row id (missing: [])
PASS  README carries an availability label for every row
PASS  no row in this group is advertised as runnable while deprecated
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note. Check grounding, permissions and schema or bounded metrics; do not compare exact answer text.

- [ ] `intel-rti-mcp-eventhouse-activator-remote` (Public preview): Locally: preview servers are labelled preview and only catalogue servers are accepted. In the client: the tool list loads after Entra sign-in and a query returns only data your own account can read.
- [ ] `intel-iq-m365-copilot-chat` (GA): Locally: the licensed user sees only semantic models they can read and the unlicensed user is refused. In the portal: the answer cites the semantic model; no answer for a model without Read.
- [ ] `intel-iq-copilot-cowork-plugin` (GA): The plugin answers from the semantic model within the user's permissions. Record the Cowork usage-based billing you see; it is separate from Fabric capacity.
- [ ] `intel-iq-agent-builder-copilot-studio` (GA): The agent answers with citations from the source and a user without access is refused. Copilot Studio availability is documented in the Copilot Studio docs, so record your tenant's behaviour.
- [ ] `intel-iq-microsoft-copilot-in-powerbi-fabric` (Public preview): The answer is grounded in the report's semantic model; a Premium workspace is not required. Record the entry points you actually see.
- [ ] `intel-iq-mcp-server` (GA): Locally: the delegated scopes Item.Read.All and Item.Execute.All are both required and sovereign clouds are refused. In the client: only semantic models you can read are listed.
- [ ] `intel-mcp-fabric-core-remote` (GA): Locally: the Core server is in the catalogue as GA. In the client: workspaces listed equal those your account can see; a write tool is used only on a scratch workspace and only after you read the tool description.
- [ ] `intel-mcp-other-servers-preview` (Public preview): Locally: each preview server is labelled preview and an unofficial server name is rejected. In the client: the tool list matches the official catalogue entry; do not add servers that are not in the catalogue.
- [ ] `intel-copilot-in-fabric-admin-and-regions` (GA): Locally: every capability's required settings are listed, cross-geo is flagged outside US/EU, and the synthetic Copilot usage stays under the CU-second budget. In the portal: settings match what you recorded; some AI features may still be preview.
- [ ] `intel-dspm-for-ai-copilots-data-agents` (Public preview): Locally: interactions touching labelled items are flagged and the flagged count equals an independent count. In Purview: the same item types appear; record what is visible, this overlaps the security walkthrough.
- [ ] `intel-industry-healthcare-data-solutions` (GA): Locally: a new customer cannot deploy the managed solution after 2026-10-01 and managed support ends 2027-12-31. In the portal: nothing is deployed by this repo.
- [ ] `intel-industry-dax-copilot-integration` (GA): Without the subscription there is nothing to run. With it, transcripts and audio land in a lakehouse organised by date; record that structure only, never content.
- [ ] `intel-iq-foundry-fabric-iq-connect` (Public preview): Locally: the ontology and data agent connections need different auth settings and neither is left empty. In Foundry: the tool lists and one question returns a grounded answer; Foundry model and agent costs apply.
- [ ] `intel-mcp-ontology-server` (Public preview): Locally: the server is preview and tied to the ontology stage. In the client: entity types and relationships match the ontology item; the article was not fully verified in the matrix, so record what you see.
- [ ] `intel-mcp-operations-agent-server` (Public preview): Locally: the server is preview. In the client: instructions, playbooks and start/stop tools are listed; starting the agent consumes Copilot and AI capacity.
- [ ] `intel-industry-dax-copilot-data-transformation` (Public preview): Terms of service come through the DAX Copilot account executive; record that you did not deploy. The row is never advertised as runnable here.
- [ ] `intel-industry-orchestrate-multimodal-ai-insights` (Public preview): Locally: the deployment rule blocks a new customer. In the portal: nothing is deployed by this repo.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, optional `max_model_calls` of 20 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with at least Viewer on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: one `step N list <ItemType> -> HTTP 200, <count> item(s)` line per item type (DataAgent, OperationsAgent, Ontology); the script then repeats the manual portal and notebook steps. It creates and deletes nothing. Model calls stay at zero unless you add `--allow-model-calls N` within the approved cap, and even then the script only prints notebook steps.

Manual checks after the run: the capacity cost for the period stays within the scope budget; Copilot and AI capacity usage matches the number of questions you asked; every portal-only capability has its observation recorded in Section 2.
