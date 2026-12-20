# 🤖 Capability Refresh Intelligence 06: Fabric IQ: Ontology, Graph, Planning and Digital Twin Builder

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Intelligence** › **Fabric IQ: Ontology, Graph, Planning and Digital Twin Builder**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud, no model calls). Part B lists **portal and notebook steps** with expected observations taken from the official articles. 10 of 12 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A federal grants office wants a shared business vocabulary (agency, program, award, recipient), a graph that answers 'which recipients does each agency reach through its programs', a planning sheet that re-allocates a fiscal-year budget across programs under growth scenarios, and a digital twin of a small facility with sensors. The synthetic inputs are an ontology definition with table bindings, 24 awards, a three-scenario budget, a driver tree and a six-asset twin. All identifiers are synthetic codes; there are no names or personal data. The matrix points to a healthcare-operations page for the same ontology pattern.

Use-case page: [Commercial healthcare operations](../../../../use-cases/commercial-healthcare-operations.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-iq-workload-overview` | Fabric IQ workload (ontology, plan, graph, data agent, operations agent, semantic model) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/get-started-with-fabric-iq) |
| `intel-iq-ontology` | Ontology (preview) item: entity types, bindings, rules, metrics, generate from semantic model, ontology agent | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/ontology/overview) |
| `intel-iq-ontology-integrations` | Ontology as data-agent context and Fabric IQ data-agent/ontology answers; ontology MCP server | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server) |
| `intel-iq-graph-item` | Graph in Microsoft Fabric (labeled property graph over OneLake, GQL/ISO 39075) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/graph/overview) |
| `intel-iq-graph-nl2gql-data-agent` | Graph-powered AI reasoning: NL2GQL through data agent | **Public preview** | [Learn](https://learn.microsoft.com/fabric/graph/overview) |
| `intel-iq-plan` | Plan (Planning) in Fabric IQ: planning sheets, PowerTable, billing personas | **GA** | [Learn](https://learn.microsoft.com/fabric/iq/plan/overview) |
| `intel-iq-plan-native-engine` | Native Planning Engine | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/plan/overview) |
| `intel-digital-twin-builder-core` | Digital twin builder (ontology modeling, mapping, contextualization, explorer, APIs) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/digital-twin-builder/overview) |
| `intel-iq-ontology-agent` | Ontology agent (natural-language ontology authoring, proposal-first changes) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-agent) |
| `intel-iq-ontology-import-export-versions` | Ontology import/export (RDF, Turtle, OWL) and named version history | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/ontology/how-to-import-export) |
| `intel-iq-ontology-graph-materialization` | Materialize a graph from an ontology (optional graph execution layer) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-graph) |
| `intel-iq-plan-components` | Planning components: planning sheets, PowerTable sheets, intelligence sheets, Infobridge | **GA** | [Learn](https://learn.microsoft.com/fabric/iq/plan/overview) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant. Availability applies per sub-feature: a GA parent does not make its preview children GA.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | A region where the Fabric IQ items you use are available. Graph lists its own supported regions; digital twin builder and ontology are not available in GCC High. |
| SKU | Paid Fabric capacity (F2 or larger for the walkthrough). Digital twin builder is incompatible with Autoscale Billing for Spark, so use a fixed-capacity workspace for that row. |
| License and AI capacity | Fabric capacity. The ontology agent and the NL2GQL data-agent source use Copilot and AI capacity; planning follows its own billing personas described on the planning page. Power BI Desktop is needed only for the twin tutorial's report step. |
| Tenant settings | The ontology (preview) and digital twin builder (preview) tenant settings; Copilot and Azure OpenAI settings for the ontology agent; graph is a separate OneLake item, queried with GQL, with its own region and compute limits. |
| Permissions | Contributor on a scratch workspace; Read on the source lakehouse tables the ontology binds to. |

Stage split to keep in mind (verified 2026-12-04): ontology and graph are **preview**, planning is **GA** with a preview native engine, operations agent is GA (see the previous walkthrough). The old ontology experience retires on 2027-01-31; build only on the new item.

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library plus `pyyaml`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data with a deterministic stub in place of any model. A pass means the demo logic is sound (grounding, permissions, schema, bounded metrics); it says nothing about the service and does not compare model answer text.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/iq-ontology-graph-plan-twin`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/local_validation.py --inputs <out-dir>
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned read-only REST calls each with its documentation link, the portal and notebook steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is **read-only**: it lists workspace items of the types this group uses (`Ontology`, `GraphModel`, `GraphQuerySet`, `Plan`, `DigitalTwinBuilder`) with the documented List Items API and prints counts. It creates and deletes nothing. Everything else is a portal or notebook step; no preview REST API is called.

To run it you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "max_model_calls": 0, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

`max_model_calls` is optional (default 0, ceiling 20). Model calls are opt-in: `--allow-model-calls N` only prints the bounded notebook steps, and N may not exceed that cap. Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script retries only 429/503 (bounded) and pages at most 5 times.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Expected observations are grounding, permission and schema checks plus bounded metrics, never exact model answer strings. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-iq-workload-overview`: Fabric IQ workload (ontology, plan, graph, data agent, operations agent, semantic model)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/get-started-with-fabric-iq))
- **Mode**: Local simulation plus portal
- **Restrictions**: Workload is labelled preview; items differ in stage (see per-item rows). Repo claims private preview/F64 opt-in (docs/features/fabric-iq.md:1023) which official docs do not state.
- **Do**: Run the local stage-label check. In the portal, open the Fabric IQ workload and list which items it offers and the label each shows.
- **Expect**: Locally: the stage map has ontology and graph as preview and plan as GA. In the portal: record the labels you see; the workload itself is labelled preview, so do not describe the whole workload as GA.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: stage labels; then record the portal observation in your run notes.

#### `intel-iq-ontology`: Ontology (preview) item: entity types, bindings, rules, metrics, generate from semantic model, ontology agent

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/ontology/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Old ontology experience retires Jan 31, 2027 (migrate); operations agent not supported with semantic-model-bound ontology (known issue); tenant settings required; not in GCC High. Full fetch 2026-12-04: preview banner; old experience retires 2027-01-31; sources include semantic models, lakehouses, eventhouses, warehouses, SQL databases, mirrored databases
- **Do**: Run the local ontology schema validation. In the portal, create an ontology item in a scratch workspace with four entity types, three relationships, bind each entity type to a lakehouse table and add one rule and one metric.
- **Expect**: Locally: every relationship endpoint exists, every key and bound column exists in its table, and the total-awarded metric matches an independent computation. In the portal: the bindings validate and the preview shows instances; operations agents are not supported with a semantic-model-bound ontology (known issue).
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: ontology schema, bindings, metric; then record the portal observation in your run notes.

#### `intel-iq-ontology-integrations`: Ontology as data-agent context and Fabric IQ data-agent/ontology answers; ontology MCP server

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server))
- **Mode**: Local simulation plus portal
- **Restrictions**: none observed
- **Do**: Run the local permission-trimmed answer check. In the portal, add the ontology as a data agent source and ask two questions as a restricted user.
- **Expect**: Locally: an agent answering over the ontology may only count recipients whose source rows the role can read. In the portal: the restricted user gets a smaller count than the owner, with the same schema; the ontology MCP server row is covered in the Copilot walkthrough.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: permission-trimmed answer count; then record the portal observation in your run notes.

#### `intel-iq-graph-item`: Graph in Microsoft Fabric (labeled property graph over OneLake, GQL/ISO 39075)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/graph/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Overview/GQL pages carry no preview banner; IQ overview lists 'Graph ... overview (preview)'; whats-new has no GA row; NL2GQL/data-agent graph source is preview. Regions list on overview page (36 regions). Compute pauses ~20 min idle; 100 GB min storage.
- **Do**: Run the local reachability model. In the portal, create a graph item from the same lakehouse tables and run a GQL path query from agency to recipient.
- **Expect**: Locally: breadth-first reachability and a join-based count give the same recipients per agency. In the portal: the graph is a separate OneLake item (not a feature of the ontology item) and the GQL result has the same column schema; record the region and compute limits you meet.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: reachability two ways; then record the portal observation in your run notes.

#### `intel-iq-graph-nl2gql-data-agent`: Graph-powered AI reasoning: NL2GQL through data agent

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/graph/overview))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: Add the graph as a data agent source (preview) and ask one path question in natural language; bound the number of questions with the approved cap.
- **Expect**: The agent returns a GQL query and a result with the same columns as your hand-written query. Compare schema and counts, not wording. It uses Copilot and AI capacity.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `intel-iq-plan`: Plan (Planning) in Fabric IQ: planning sheets, PowerTable, billing personas

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/iq/plan/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Native Planning Engine is a separate preview row (below). Full fetch of planning overview: no banner; "now available worldwide as part of the Microsoft Fabric SKU"; components planning sheets, PowerTable sheets, intelligence sheets, Infobridge; write-back to a SQL database in Fabric
- **Do**: Run the local planning arithmetic. In the portal, create a plan item with a planning sheet over a synthetic budget table and apply the growth scenario.
- **Expect**: Locally: allocations sum to the total within one cent and scenario totals equal base times growth. In the portal: the planning sheet totals match the local numbers for the same inputs.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: planning arithmetic; then record the portal observation in your run notes.

#### `intel-iq-plan-native-engine`: Native Planning Engine

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/plan/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: none observed
- **Do**: Run the local two-method comparison. In the portal, switch the plan to the native planning engine (preview) and recompute.
- **Expect**: Locally: a loop and a vectorized-style sum give the same totals. In the portal: totals before and after switching the engine are identical for the same inputs; if they differ, record it as a preview defect.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: two-method totals; then record the portal observation in your run notes.

#### `intel-digital-twin-builder-core`: Digital twin builder (ontology modeling, mapping, contextualization, explorer, APIs)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/digital-twin-builder/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Tenant setting 'Digital Twin Builder (preview)'; incompatible with Autoscale Billing for Spark; Power BI Desktop required for tutorial part 5. Full fetch 2026-12-04 confirms "What is digital twin builder (preview)?" with preview banner; separate from Azure Digital Twins; data must first be in a lakehouse
- **Do**: Run the local twin-mapping validation. In the portal, create a digital twin builder item (preview), map two source tables to entity types and add a contextualization relationship.
- **Expect**: Locally: every mapped property exists, time-series properties are numeric, relationship endpoints exist, and Autoscale Billing for Spark is off. In the portal: the explorer shows the twin instances; the item is not compatible with Autoscale Billing for Spark.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: twin mapping rules; then record the portal observation in your run notes.

#### `intel-iq-ontology-agent`: Ontology agent (natural-language ontology authoring, proposal-first changes)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-agent))
- **Mode**: Local simulation plus portal
- **Restrictions**: Preview with ontology; proposals reviewed before apply; uses connected Fabric sources.
- **Do**: Run the local proposal-first model. In the portal, ask the ontology agent (preview) to propose a new entity type and review the proposal before applying it.
- **Expect**: Locally: an unapproved proposal never changes the ontology; an approved one adds exactly its items. In the portal: nothing changes until you accept the proposal.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: proposal-first changes; then record the portal observation in your run notes.

#### `intel-iq-ontology-import-export-versions`: Ontology import/export (RDF, Turtle, OWL) and named version history

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/ontology/how-to-import-export))
- **Mode**: Local simulation plus portal
- **Restrictions**: Import only into an empty ontology; export RDF or Turtle; versions created manually.
- **Do**: Run the local export/import round trip. In the portal, export the ontology (RDF or Turtle), import it into a new empty ontology and create a named version.
- **Expect**: Locally: export then import into an empty ontology restores the same entity and relationship sets; import into a non-empty ontology is refused; versions are named in order. In the portal: import only works into an empty ontology.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: round trip and empty-target rule; then record the portal observation in your run notes.

#### `intel-iq-ontology-graph-materialization`: Materialize a graph from an ontology (optional graph execution layer)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-graph))
- **Mode**: Local simulation plus portal
- **Restrictions**: Ontology-derived schema graph holds no instance data until you opt in to materialize.
- **Do**: Run the local materialization model. In the portal, opt in to materialize a graph from the ontology and compare node counts before and after.
- **Expect**: Locally: the schema-only graph holds zero instance nodes until you opt in, then node count equals the bound row count. In the portal: no instance data appears until you materialize.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: opt-in materialization; then record the portal observation in your run notes.

#### `intel-iq-plan-components`: Planning components: planning sheets, PowerTable sheets, intelligence sheets, Infobridge

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/iq/plan/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: No banner; worldwide availability; SQL database write-back; known-limitations page.
- **Do**: Run the local driver-tree and PowerTable checks. In the portal, add a planning sheet, a PowerTable sheet and an Infobridge driver view to the plan.
- **Expect**: Locally: the driver tree recomputes revenue as units times price and write-back rows reconcile to the sheet total. In the portal: components render over the same data; read the known-limitations page before relying on write-back.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: driver tree and write-back reconcile; then record the portal observation in your run notes.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Ontology item is not offered | The tenant setting for ontology (preview) is off or your region lacks it; record it and stop. |
| Binding fails validation | Check that every bound column exists in the source table and the key column is unique. |
| Graph query returns no rows | A graph made from an ontology is schema-only until you opt in to materialize it. |
| Twin builder refuses to run | Autoscale Billing for Spark must be off for the workspace capacity. |
| Smoke test returns HTTP 403 for an item type | Your identity lacks Viewer on the workspace; request it or record the refusal as the expected permission result. |
| Smoke test returns HTTP 429 | The script honours Retry-After up to 60 seconds and 4 attempts; wait and rerun once. |

## 💰 Cost bounds

Local simulation costs nothing. The ontology agent and the NL2GQL data-agent source draw on Copilot and AI capacity; keep them to the approved number of questions. Materializing a graph and running twin builder flows consume capacity while they run, so run each once and pause the capacity afterwards. Planning is billed under its own personas (see the planning page). The read-only smoke test consumes no AI capacity.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Smoke test: creates nothing, deletes nothing.
- Portal: delete only the ontology, graph, query set, plan and twin builder items you created, recorded by name and item id in your run notes. Delete the graph before the ontology that produced it.
- Do not touch items of the old ontology experience other than to migrate them before 2027-01-31.

## 🔗 Related

- [Fabric IQ](../../../../features/fabric-iq.md)
- [Fabric IQ planning](../../../../features/fabric-iq-planning.md)
- [Graph in Fabric](../../../../features/graph-in-fabric.md)
- [Digital twin builder](../../../../features/digital-twin-builder.md)
- [Use case: Commercial healthcare operations](../../../../use-cases/commercial-healthcare-operations.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `iq-ontology-graph-plan-twin`)
