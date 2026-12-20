# 📡 Capability Refresh Intelligence 03: Eventhouse Operations, Vector Search and Security

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **[Intelligence](../index.md)** › **Eventhouse Operations, Vector Search and Security**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 3 of 9 capabilities here are **public preview**, and one more row is kept only as a retirement note; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

Press telemetry lands in an Eventhouse. Maintenance wants a derived alerts table, the latest reading per press, similar-note search over technician notes, hands-off ingestion of files arriving in storage and an access model they can explain to security. Synthetic inputs: 240 readings, 12 notes with 8-dimension vectors (random, not model output), a blob manifest, an entity model, an access configuration and 30 monitor records.

Use-case page: [Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `analytics-lakehouse-update-policies-accelerated-shortcuts` | Update policy over an accelerated OneLake shortcut (external delta table as update-policy source) | **Public preview** | [Learn](https://learn.microsoft.com/kusto/management/update-policy?view=microsoft-fabric) |
| `intel-eventhouse-kql-database-core` | Eventhouse and KQL database: tables, functions, materialized views, update policies, retention | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse) |
| `intel-eventhouse-update-policies-accelerated-shortcuts` | Eventhouse update policies with accelerated shortcuts; folders in Eventhouse tree | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/manage-monitor-table) |
| `intel-eventhouse-continuous-ingestion-azure-storage` | Continuous ingestion from Azure Storage to Eventhouse | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) |
| `intel-eventhouse-azure-monitor-ingestion` | Azure Monitor to Fabric Eventhouse: retired, not part of this walkthrough | **Retired** | [Learn](https://learn.microsoft.com/azure/azure-monitor/vm/send-fabric-destination) |
| `intel-eventhouse-entity-diagram` | Eventhouse entity diagram | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse) |
| `intel-eventhouse-security-opp-cmk-private-link` | Eventhouse outbound access protection, workspace Private Link, customer-managed keys | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse) |
| `intel-eventhouse-endpoint-lakehouse-warehouse` | Eventhouse endpoint for lakehouse and warehouse | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-as-endpoint) |
| `intel-eventhouse-vector-search` | Eventhouse vector database and vector search (KQL) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/vector-database) |
| `intel-eventhouse-openai-plugins` | Eventhouse OpenAI plugins (KQL ai_embeddings / ai_chat_completion) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region; preview features are not offered everywhere, so confirm each in the portal before starting. Business-event consumers must share the region of the Event Schema Set. |
| SKU | A Fabric capacity (or trial). Eventhouse needs a supported capacity. Vector plugins need an Azure OpenAI deployment you own; security rows need admin involvement. |
| License | Fabric license for each person; a trial capacity is acceptable for the scratch workspace. |
| Tenant settings | Ask the tenant admin which settings your capabilities need (names vary and change); this repo never changes tenant settings. |
| Permissions | Contributor or higher to create the Eventhouse; workspace admin and tenant admin for outbound access protection, customer-managed keys and Private Link; a managed identity and callout policy for the OpenAI plugins. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; `azure-eventhub` is imported only if you extend `--execute`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file (readings.csv (240), maintenance_notes.json (12), blob_manifest.json, entity_model.json, security_config.json, monitor_logs.jsonl (30)); running it twice gives byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/eventhouse-operations-security`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, exit code 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test creates ONE Eventhouse named `smk-eventhouse-<run-id>` (Create Eventhouse API, long-running; a default KQL database is created with it), resolves its id by exact name, reads it back and deletes only that Eventhouse id. KQL, update policies, ingestion, vector search and security settings are portal or KQL-editor steps.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Portal and query reference

The code below runs **in Fabric only** (a KQL queryset, dashboard or notebook). It is not executed by anything in this repository.

```kusto
// Eventhouse KQL: tables, update policy, materialized view, vector query (portal only).
.create-merge table Readings (EquipmentId: string, Ts: datetime, TempC: real, VibrationMmS: real)
.create-merge table HotAlerts (EquipmentId: string, Ts: datetime, Severity: string)
.create-or-alter function with (folder = "Policies") ReadingsToHotAlerts() {
    Readings | where TempC > 72 | project EquipmentId, Ts, Severity = iff(TempC > 80, "high", "medium")
}
.alter table HotAlerts policy update
@'[{"IsEnabled": true, "Source": "Readings", "Query": "ReadingsToHotAlerts()", "IsTransactional": false}]'
.create materialized-view LatestReading on table Readings {
    Readings | summarize arg_max(Ts, *) by EquipmentId
}
// Vector search: Notes(NoteId:string, EquipmentId:string, Text:string, Embedding:dynamic)
let q = dynamic([<8-number-query-vector>]);
Notes | extend Sim = series_cosine_similarity(q, Embedding) | top 3 by Sim desc | project NoteId, Text, Sim
```

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `analytics-lakehouse-update-policies-accelerated-shortcuts`: Update policy over an accelerated OneLake shortcut (external delta table as update-policy source)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/kusto/management/update-policy?view=microsoft-fabric))
- **Mode**: Local simulation + portal
- **Restrictions**: Preview. Source must be an external delta table (for example a OneLake shortcut) with a query acceleration policy enabled; IsTransactional must be false; update policy query cannot reference other external tables; external tables with RLS unsupported; runs asynchronously on a period as OwnerPrincipalDetails; only Add actions in the Delta log are processed (deletes ignored, updates insert duplicates unless deletion vectors on source); auto-disabled after 7 days of permanent errors. DOC CONFLICT: RTI query-acceleration-overview still says accelerated shortcuts do not support update policies
- **Feature page**: see Related below
- **Do**: Preview. Create an external delta table over a OneLake shortcut, enable a query acceleration policy, then add an update policy whose source is that table (see the KQL block). Mind the IsTransactional caveat in the restrictions.
- **Expect**: Local: prerequisites accepted for external delta + acceleration and rejected without acceleration. Portal: the policy is accepted and target rows appear.
- **Verify**: Local `PASS  accelerated shortcut prerequisites accepted ...`.

#### `intel-eventhouse-kql-database-core`: Eventhouse and KQL database: tables, functions, materialized views, update policies, retention

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Create the Eventhouse, its KQL database and the Readings table; run the KQL block (function, materialized view, hourly aggregate) in a KQL queryset.
- **Expect**: Local: pandas arg_max equals pure Python, 4 hourly bins. Portal: the materialized view returns one latest row per equipment.
- **Verify**: Local `PASS  arg_max latest-per-equipment`; portal view row count is 6.

#### `intel-eventhouse-update-policies-accelerated-shortcuts`: Eventhouse update policies with accelerated shortcuts; folders in Eventhouse tree

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/manage-monitor-table))
- **Mode**: Local simulation + portal
- **Restrictions**: Update policies on accelerated shortcuts also listed as preview in whats-new (row 'Update policies on accelerated shortcuts (Preview)'); GA row is newer.
- **Feature page**: see Related below
- **Do**: Create the update policy from the KQL block on Readings with the target HotAlerts. Test a failing query once with IsTransactional true and once false.
- **Expect**: Local: transactional failure stores nothing, non-transactional stores the source rows only. Portal: same behaviour from ingestion results.
- **Verify**: Local `PASS  update policy ...` (three checks).

#### `intel-eventhouse-continuous-ingestion-azure-storage`: Continuous ingestion from Azure Storage to Eventhouse

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Configure continuous ingestion from a scratch Azure Storage container with the generated blob names.
- **Expect**: Local: each blob is ingested once and a re-scan is a no-op. Portal: new blobs appear in the table, old ones are not duplicated.
- **Verify**: Local `PASS  continuous ingestion` (two checks); portal row count equals total rows in the blobs.

#### `intel-eventhouse-azure-monitor-ingestion`: Azure Monitor to Fabric Eventhouse (retired; not part of this walkthrough)

- **Availability**: **Retired** ([official article](https://learn.microsoft.com/azure/azure-monitor/vm/send-fabric-destination)). Read 2026-12-15, the article says: "The preview feature described in this article retires on September 1, 2026. After that date, Microsoft no longer supports the Azure Data Explorer and Fabric eventhouse destinations for data collection rules. Use the Mirror Azure Monitor (preview) feature instead."
- **Mode**: None. This row was removed from the local simulation coverage and from the portal steps on 2026-12-15.
- **Do**: Don't set up a data collection rule with a Fabric eventhouse destination. The article names Mirror Azure Monitor (public preview) as the replacement.
- **Expect**: Nothing to observe here. `local_validation.py` still runs its record-mapping check on the sample logs, but that check no longer stands for a supported capability.
- **Verify**: Nothing to verify for this row.

#### `intel-eventhouse-entity-diagram`: Eventhouse entity diagram

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [eventhouse-entity-diagrams.md](../../../../features/eventhouse-entity-diagrams.md)
- **Do**: Open the entity diagram on the Eventhouse and compare the relationships to `entity_model.json`.
- **Expect**: Local: every relationship column exists and the diagram text has three edges. Portal: the diagram shows the same relationships.
- **Verify**: Local `PASS  entity diagram` (two checks).

#### `intel-eventhouse-security-opp-cmk-private-link`: Eventhouse outbound access protection, workspace Private Link, customer-managed keys

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse))
- **Mode**: Local simulation + portal
- **Restrictions**: Cloud/region parity for GCC not established. Eventstream workspace Private Link separate (preview).
- **Feature page**: see Related below
- **Do**: Review (do not change from this repo) outbound access protection, customer-managed keys and workspace Private Link with the tenant admin. GCC parity is not established.
- **Expect**: Local: allow-list verdicts match; CMK and Private Link config carry placeholders only. Portal: a blocked egress is reported as blocked.
- **Verify**: Local `PASS  outbound access: allow-list verdicts match expectations`.

#### `intel-eventhouse-endpoint-lakehouse-warehouse`: Eventhouse endpoint for lakehouse and warehouse

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-as-endpoint))
- **Mode**: Local simulation + portal
- **Restrictions**: Status not explicit in observed excerpt; read-only endpoint; verify before demo.
- **Feature page**: see Related below
- **Do**: Query the Eventhouse endpoint for a lakehouse and for a warehouse (read-only). Status wording in the source is not explicit, so verify it in the portal before presenting.
- **Expect**: Local: selects are allowed, writes are denied. Portal: an insert is rejected.
- **Verify**: Local `PASS  read-only endpoint`.

#### `intel-eventhouse-vector-search`: Eventhouse vector database and vector search (KQL)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/vector-database))
- **Mode**: Local simulation + portal
- **Restrictions**: ai_embeddings plugin needs an Azure OpenAI deployment, callout policy and managed identity; slm_embeddings_fl() needs the Python plugin (3.11.7 sandbox) and SLM artifacts uploaded to a lakehouse. Vector16 encoding and series_cosine_similarity() are the core primitives.
- **Feature page**: [eventhouse-vector-database.md](../../../../features/eventhouse-vector-database.md)
- **Do**: Create a Notes table with an Embedding column and run the vector query in the KQL block. The ai_embeddings plugin needs an Azure OpenAI deployment, callout policy and managed identity.
- **Expect**: Local: top-1 equals the note the query was derived from. Portal: the same note ranks first.
- **Verify**: Local `PASS  vector search: top-1 ...`.

#### `intel-eventhouse-openai-plugins`: Eventhouse OpenAI plugins (KQL ai_embeddings / ai_chat_completion)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [eventhouse-vector-database.md](../../../../features/eventhouse-vector-database.md)
- **Do**: Preview. Enable the callout policy for your own Azure OpenAI endpoint and use ai_embeddings or ai_chat_completion as the article shows. No endpoint or key goes into the repo.
- **Expect**: Local: only the allow-listed endpoint is callable. Portal: a call to an unlisted endpoint is refused.
- **Verify**: Local `PASS  openai plugin callout: only allow-listed endpoint is callable`.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Update policy rejects the query | Run the function on its own first; with IsTransactional true a failing policy also fails the ingestion. |
| Accelerated shortcut policy not accepted | The source must be an external delta table with query acceleration enabled. |
| Vector plugin refused | The Azure OpenAI endpoint must be in the callout policy and the managed identity must have access. |
| Entity diagram empty | Create the tables first; the diagram is built from existing tables. |

## 💰 Cost bounds

Local simulation costs nothing. An Eventhouse consumes capacity while ingesting and queried; keep minimum consumption at the default of 0, ingest the 240-row file only, and delete the Eventhouse (its default KQL database goes with it). Azure OpenAI calls are billed separately: embed 12 notes, not more. Stay inside `budget_usd_max` (50 or less).

## 🧹 Cleanup

Remove only resource ids you created and wrote down (keep a run log in `temp/`, never in git). Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Delete the Eventhouse you created, by id (the cloud smoke test records `smk-eventhouse-<run-id>`); its child KQL database is removed with it.
- Delete the scratch storage container and any shortcut you created, by name you wrote down.
- Revert nothing in admin settings from this repo: outbound access protection, CMK and Private Link are reviewed with the tenant admin and are never toggled by these scripts.

## 🔗 Related

- [Eventhouse ingestion and security](../../../../features/eventhouse-ingestion-and-security.md)
- [Eventhouse vector database](../../../../features/eventhouse-vector-database.md)
- [Eventhouse entity diagrams](../../../../features/eventhouse-entity-diagrams.md)
- [Real-Time Intelligence](../../../../features/real-time-intelligence.md)
- [Use case: Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [Test plan for this demo](TEST_PLAN.md)
- [Intelligence bundle](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `eventhouse-operations-security`)
