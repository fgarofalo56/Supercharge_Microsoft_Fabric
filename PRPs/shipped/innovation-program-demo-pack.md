---
name: innovation-program-demo-pack
status: shipped
started: 2026-12-01
shipped: 2026-12-02
pr: 175
ac_not_met: [AC12]
issues: [176, 179]
branch: prp/innovation-program-demo-pack
priority: P0
order: 100
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-01
execution: session
max_lanes: 2
---

# PRP: Innovation-program demo pack + Fabric Demo Hub redesign

> **Public repo.** This PRP describes the demo neutrally: a made-up *appointment-reminder pilot* inside an *innovation program*. Audience context, the deadline's meeting details, presenter run notes and the cloud-account specifics are in the operator's **private, gitignored brief** `temp/demo-briefs/innovation-program-demo-brief.md`. Read it before starting. **Never** copy names, people, meeting details, tenant, account or workspace IDs, or internal run notes from it into commits, issues, PR bodies or docs. IDs come from operator memory (`healthcare_demo_workspaces.md`, `tut57_deployed_resources.md`, `azure_subscriptions.md`) and environment variables at runtime.

## Goal
Build a customer demo pack in the operator's demo tenant (Fabric F64) by **end of day 2026-12-03**, with an Act 1 dry run on 2026-12-03 and the demo on 2026-12-04. Five pieces, in this order:

1. **Demo Hub redesign.** The Rayfin "Fabric Demo Hub" app becomes a very professional, dynamic and technical showcase of the full art of the possible, with Fabric at the core plus AI, Azure and multi-cloud.
2. **3-act storyline** for an appointment-reminder pilot:
   - **Act 1, connect, don't copy.** OneLake shortcuts to AWS S3, ADLS Gen2, Google Cloud Storage and a SharePoint folder; a Databricks Unity Catalog mirror; a Snowflake mirror standing in for a SaaS CRM; and a SharePoint list via Copy job. Then the lineage view.
   - **Act 2, no-code.** Power Query (Dataflow Gen2) combines the sources, and Copilot builds a Power BI report page from a prompt.
   - **Act 3, ask it, then act on it.** A published Fabric data agent, used as a tool inside a Copilot Studio agent in Teams and Microsoft 365 Copilot, plus an Activator alert to Teams and a Power Automate flow.
   - **Close.** One page across every program.
3. **Program command center.** Intake list, synthetic multi-cloud costs plus Fabric usage, an "over budget?" data agent and a spend alert to Teams.
4. **Power BI usage and adoption dashboard.** Synthetic data shaped exactly like the Power BI activity log and Capacity Metrics timepoints, plus a data agent.
5. **Veteran access explorer.** Real public VA facility locations joined to *synthetic* wait-time and access metrics, on a map, with a data agent.

Everything is registered in the hub under a new section. It ships now because there's a fixed customer date, and because the same pieces later fold into the VA showcase program (#169).

## Acceptance criteria
- [x] **AC1 Hub redesign shipped.**
  - The hub has one design-token system in `src/global.css` with working dark and light themes.
  - It has an animated architecture hero: sources → OneLake → engines → AI and apps. The hero honours `prefers-reduced-motion`.
  - It keeps a live KPI strip.
  - It has a capability map covering Fabric workloads, Azure AI / Foundry and multi-cloud (AWS, GCP, Snowflake, Databricks). Every tile links to a demo or a doc.
  - It has at least 3 guided journeys: "Connect, don't copy", "No-code to report", and "Agent in Teams". Each is an ordered list of steps that deep-link into demos.
  - Every demo shows a readiness badge. A button that `resolveButtons` can't resolve shows a visible "link missing" state instead of being dropped silently.
  - It is redeployed with `npx rayfin up`. Evidence is browser screenshots of both themes at 1440 px and about 400 px wide, with no horizontal scroll at 400 px, saved to `temp/innovation-demo/evidence/hub/`.
- [x] **AC2 Hub tests.**
  - `npm run lint`, `npm test` and `npm run build` in the hub show no new failures against the baseline recorded in item 0.
  - The existing `App.spec.tsx` invariants hold for every new demo: each resolves a workspace button and a primary button, and search finds it.
  - New specs cover reduced motion in the hero, journey step resolution, and the readiness / "link missing" badge.
- [x] **AC3 Generators (public).**
  - Running `python data_generation/generate.py --dataset <key>` emits `bronze_<domain>_<entity>.parquet` files for each new key: `appointment_reminder`, `program_portfolio`, `pbi_activity` and `va_access`.
  - Output is deterministic for a fixed seed. Unit tests pass.
  - `pbi_activity` uses the exact activity-log casing (`Id, RecordType, CreationTime, Operation, UserId, Activity, ItemName, WorkSpaceName, WorkspaceId, CapacityId, CapacityName, ArtifactId, ArtifactKind, DatasetName, ReportName, ConsumptionMethod, DistributionMethod, IsSuccess`), plus a capacity timepoint table (`Timepoint, Workspace, ItemKind, ItemName, Operation, User, DurationSeconds, TotalCUSeconds, TimepointCUSeconds, ThrottlingSeconds, PctOfBaseCapacity`).
  - `va_access` **reads real facility rows from a CSV the operator supplies (path in `VA_FACILITIES_CSV`)**. If the CSV is missing, it raises instead of inventing facilities.
- [x] **AC4 Manifests (public).**
  - There are three new demo_deploy manifests: `program-command-center`, `pbi-usage-adoption` and `veteran-access-explorer`, with B/S/G notebooks numbered `59`, `60` and `61`.
  - Each validates through `manifest.py`.
  - `local-run <id> --rerun` passes for all three, giving non-empty and idempotent gold tables.
  - A new optional manifest key `workspace:` overrides the default `UC - <title>`. It is unit-tested.
  - The README is updated and there's a CHANGELOG line under Unreleased.
- [x] **AC5 Act 1 sources live.**
  - In workspace `Demo - Appointment Reminder Pilot`, lakehouse `lh_pilot` has working shortcuts to S3 (us-east-2 demo account, read-only IAM user), ADLS Gen2, GCS (HMAC) and a SharePoint folder.
  - The Databricks UC mirror (reusing the Tutorial 57 workspace, plus a new facility-reference schema) and the Snowflake mirror (XS warehouse, auto-suspend at 60 s or less, only the needed tables) both report `Mirrored` or `Running`.
  - A Copy job loads the SharePoint list (pilot-site tracker).
  - `SELECT COUNT(*)` is above 0 through the SQL endpoint for every source table.
  - The lineage view shows all sources, with a screenshot in evidence.
  - No data is copied for the shortcut sources.
  - Dataverse is in scope **only if** item 0 finds an environment. Otherwise it's descoped and recorded.
- [x] **AC6 Act 2 no-code.**
  - A prebuilt Dataflow Gen2 combines appointments, reminder logs and outreach into gold tables. It's the backup for the live build.
  - A Direct Lake semantic model and a report exist over those gold tables.
  - A Copilot prompt for a report page is rehearsed and works. The prompt text and a screenshot are saved to evidence.
  - The report answers "Which pilot sites cut no-shows the most?"
- [x] **AC7 Act 3 agent and alerts.**
  - A published Fabric data agent answers "Which pilot sites cut no-shows the most?" correctly, checked against a SQL ground truth.
  - A Copilot Studio agent uses the data agent as a tool and answers the same question in its test pane.
  - If item 0 confirms publish rights (a Microsoft 365 Copilot license, credits, or pay-as-you-go), the agent is published to Teams and Microsoft 365 Copilot, and each surface answers. Otherwise the gap is recorded in the evidence file, and the fallback talk track is in the private runbook.
  - An Activator rule on a report measure posts to a Teams channel and starts a Power Automate flow. Both fired at least once, with screenshots.
- [x] **AC8 Command center, close page and PBI usage live.**
  - `python -m scripts.demo_deploy deploy program-command-center` succeeds, and so does the same command for `pbi-usage-adoption`.
  - `validate` is green for both.
  - The command-center report has a one-page "all programs" view (usage, spend, status), which is the storyline's close page.
  - The "Which programs are over budget?" agent answer matches SQL.
  - A spend Activator alert posted to Teams.
  - The PBI-usage report shows active users, report views, CU by workspace, top reports and the adoption trend.
- [x] **AC9 Veteran explorer live.**
  - `deploy veteran-access-explorer` succeeds and `validate` is green.
  - A report page shows facilities on an Azure Maps visual (the tenant setting is checked in item 0) and is labeled "synthetic access metrics".
  - The agent answers at least 2 sample questions that match SQL.
- [x] **AC10 Hub registration.**
  - The hub has a new left-nav section, "Innovation Program", with the storyline as a journey (Acts 1–3 plus Close), the command center, PBI usage and the Veteran explorer.
  - Each entry has a status badge, 3–5 talking points, at least 2 copyable questions that were actually run against its agent, and deep links that resolve.
  - The storyline page opens with the source-connection diagram.
  - Live KPIs come from at least one new model via a new Rayfin semantic-model connector.
  - The catalog is rebuilt with `build_catalog.py`, extended to `Demo - *` workspaces. The hub is redeployed and verified in a browser, with one deep link opened per demo.
- [x] **AC11 Cost and teardown.**
  - Every AWS, GCP, Azure and Snowflake resource carries a `project=fabric-demo` tag or label, or the nearest equivalent.
  - The AWS cost to date is under $100 (`aws ce get-cost-and-usage` output in evidence).
  - A teardown script exists (not run) at `temp/innovation-demo/teardown.sh`, with a neutral follow-up issue to run it after 2026-12-04.
  - The Snowflake mirror is stopped after validation and restarted at least 1 h before the dry run. The runbook covers this.
- [ ] **AC12 Runbook and dry run.**
  - The private presenter runbook is at `temp/demo-briefs/innovation-program-runbook.md`. It covers the click path per act, reset steps, the fallbacks and the pre-demo checklist (capacity resumed, Snowflake mirror running, `rayfin login`, the AWS key still valid).
  - The operator has done the Act 1 dry run on 2026-12-03 and the result is recorded.
- [x] **AC13 Public-repo hygiene.** `git diff origin/main...HEAD` contains no tenant, workspace, account or item IDs, no customer names, no meeting details and no secrets. Check this with a grep for GUID patterns, the account-id suffix and the names in the private brief, run locally without printing the matches into public artifacts.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Hub version control (the hub is gitignored and had no own repo) | Local-only git / new private GitHub repo / leave as-is | **Local-only `git init`** in `temp/demo-apps/fabric-demo-hub`, with a baseline commit before any change and no remote (operator, 2026-12-01). Hub work runs serially in the main checkout because worktrees don't contain gitignored paths |
| 2 | Workspace layout | One per demo / one shared / two | **One per demo**: `Demo - Appointment Reminder Pilot`, `Demo - Program Command Center`, `Demo - Power BI Usage & Adoption`, `Demo - Veteran Access Explorer`, all on the existing demo F64 (operator) |
| 3 | Copilot Studio / M365 Copilot licensing gaps | Try trials, then fall back / stop and wait / skip Copilot Studio | **Try trials, then fall back** (operator). Research found a **Copilot Studio trial can build and test but can't publish**, so the fallback is the test pane plus the Fabric data agent UI, with the Teams alert via Activator, and the talk track for the M365 Copilot surface |
| 4 | Priority and execution | P0 session 2 lanes / P0 session 4 lanes / P1 | **P0, `execution: session`, `max_lanes: 2`** (operator). There's a live smoke, operator-only credential steps, and a shared tenant and browser |
| 5 | VA data (data.va.gov "Access to Care" `6et8-yryh` has no columns, last updated 2019; wait-time files stop in 2021) | Real sites + synthetic waits / archived real / fully synthetic | **Real facility locations from the VA Facilities API plus synthetic wait-time and access metrics**, labeled synthetic everywhere (operator). The operator requests the free API key; it lives only in an env var and is never printed |
| 6 | Public repo footprint | Hybrid / all private / max public | **Hybrid** (operator). Public: neutral generators, notebooks, demo_deploy manifests, the manifest `workspace:` key, tests, README and CHANGELOG. Private (`temp/`): the hub, shortcut and connection wiring, Copilot Studio and Activator setup, the storyline scripts, the runbook and evidence |
| 7 | Hub `AGENTS.md` says "don't auto-run unit tests", but the operator's done means tests pass | — | **The operator's definition of done wins**: the hub's lint, test and build are gates for this PRP (orchestrator decision, recorded) |
| 8 | SharePoint list "mirroring" | — | Not a Fabric feature. Use **Copy job** with the SharePoint Online List connector (orchestrator, per Microsoft Learn) |
| 9 | Credentials | — | The operator creates every access key (AWS IAM user key, GCS HMAC, Snowflake password or key-pair, VA API key) and types it into the Fabric connection dialog or an env var. The orchestrator creates users, policies and service accounts **without** generating keys, and never echoes a secret (global rules §1) |
| 10 | Capacity | — | Stays **F64 through the 2026-12-04 demo**. The teardown follow-up scales it to F16 or pauses it, per the operator's standing preference. Resume it before the build if it's paused |
| 12 | Teams license missing in the tenant (E5 no-Teams SKU only) | Operator adds trial / Claude starts trial / email + Flow fallback | **The operator adds a Teams trial or license** (operator, 2026-12-01) |
| 13 | Tenant setting "Users can access Microsoft Copilot in Power BI and Microsoft Fabric" was off | Enable now / test first / leave off | **Enabled 2026-12-01** through the admin API (operator yes) |
| 14 | Dataverse (default environment exists) | Descope / include if time | **Descoped** (operator, 2026-12-01) |
| 15 | Capacity size during the build (it was found Active at F16) | F16 now, F64 on 12-03 / F64 now | **F16 while building; scale to F64 the morning of 2026-12-03, before the dry run**, then hold through 12-04 (operator, 2026-12-01). Amends #10 |
| 16 | ADLS source blocked: the tenant-root policy `MCAPSGovDeployPolicies` (`StorageAccount_PublicNetwork_Modify`) forces public network access off | Other-tenant sub / operator exemption / talk track | **ADLS account in the operator's other-tenant subscription**; the operator types a read-only SAS into the Fabric connection (operator, 2026-12-01). No policy exemption |
| 17 | Databricks CLI token fails (AADSTS500011: the Azure Databricks app isn't in the tenant) | — | The `pilot_ref` schema and tables were created through the operator's browser session in the workspace SQL editor; the `EXTERNAL USE SCHEMA` grant was run there with operator approval |
| 18 | Teams still unlicensed on 2026-12-02 (Graph: no Teams SKU) | Orchestrator drives the trial / operator adds it / email + Flow fallback | **The orchestrator drives the Teams Enterprise trial in the M365 admin center** in the operator's signed-in browser; the operator approves (operator, 2026-12-02). Amends #12 |
| 19 | VA API key still not set (item 8 blocked) | Public HIFLD/data.gov CSV / get the API key / descope | **Use a public, no-key federal download of real VHA facility locations** (HIFLD / data.gov). The source URL is recorded in `temp/innovation-demo/va/`, and the metrics stay labeled synthetic (operator, 2026-12-02). `VA_FACILITIES_CSV` still points at the normalized CSV, so AC3 is unchanged. Amends #5 |
| 20 | Orchestrator worktree | — | The integration branch is checked out at `temp/wt-demo-pack`, and the live and private work needs the main checkout's `temp/`. So the orchestrator runs from the main checkout rather than `.claude/worktrees/prp-<name>` (resume s-00ae37, 2026-12-02) |
| 21 | Close before the Act 1 dry run? (the VA PRP `va-mission-showcase` depends on this one) | Close now with the dry run deferred / dry run first | **Close now.** AC12's dry-run part is recorded as *deferred*: the operator runs Act 1 before the 12-04 demo, and the result goes in `temp/innovation-demo/dry-run.md` (operator, 2026-12-02) |
| 11 | Snowflake mirror cost | — | XS warehouse, `AUTO_SUSPEND=60`, mirror only the outreach tables, stop the mirror between the build and the dry run (mirroring keeps the warehouse awake) |

## Context manifest (curated codebase intelligence)

Sources: a codebase-analyst run on 2026-12-01, a docs research run on 2026-12-01, and direct reads of `origin/main` @ `3adc14a`. **The local checkout's `docs/use-case-depth` branch is behind main and lacks `scripts/demo_deploy/`. Branch this PRP from `origin/main`.**

### Files that matter
**Public repo (`origin/main`)**
- `scripts/demo_deploy/` is the proven deploy toolkit: REST from the laptop, then workspace, `lh_bronze/silver/gold`, notebooks, a B→S→G pipeline, a Direct Lake model, a PBIR report and a published lakehouse agent.
  - `__main__.py:88-147`: `deploy` flow.
  - `__main__.py:150+`: `validate`.
  - `manifest.py:17` `MAX_FACT_ROWS`; `:90-91` `workspace_name` → `UC - {title}` (add the override here); `:100` `parse()`.
  - `agent.py:14` `MIN_FEWSHOTS = 3`, `:83` `build_definition`, `:154` `deploy_agent`.
  - `usecases/_schema.yaml` (manifest contract) and the `README.md` local-run section (Docker; `--rerun` idempotency).
- `scripts/demo_deploy/usecases/commercial-healthcare-operations.yaml`: the manifest to copy, with measures, relationships, `visual`, `dax_smoke`, and an agent with 4 few-shots.
- `data_generation/generators/dataset_catalog.py:130` `DATASET_OUTPUTS` (key → output files) plus `DEFAULT_COUNTS`. The `generate.py:296-302` dataset-key dispatch is where new keys are registered.
- `data_generation/generators/base_generator.py`:
  - class at `:26`, `generate_record` at `:75-78` (abstract), `generate()` at `:80-112`.
  - `hash_value` at about `:260-280` needs `FABRIC_POC_HASH_SALT`. Synthetic IDs don't need hashing, so avoid it in the new generators.
- Tests:
  - `tests/test_demo_deploy_manifest.py`: `list_ids` and invalid-manifest cases.
  - `tests/test_use_case_contracts.py:553-559` asserts `len(USE_CASES) == 19`. **New manifests are not use cases.** Check whether any test iterates *all* manifests and would demand a `docs/use-cases` page. If so, scope it to `USE_CASES` rather than adding pages (`test_use_case_depth` requires exactly 18 use-case pages of at least 5000 words).
  - `tests/test_write_idempotency_contract.py`: every overwrite needs `.option("overwriteSchema","true")`.
- Doc prior art to cite in talk tracks (don't edit):
  - `docs/features/onelake-shortcuts-s3-gcs-dataverse.md`, `docs/features/mirroring.md`
  - `docs/tutorials/24-snowflake-to-fabric/`, `docs/tutorials/57-databricks-better-together/`
  - `docs/features/data-agents.md`, `docs/features/data-activator.md`, `docs/features/fabric-unified-admin-monitoring.md`

**Private (operator machine, gitignored)**
- Hub `temp/demo-apps/fabric-demo-hub/`: React 19, Vite 8, TypeScript 5.7, Tailwind v4 (CSS-first), vitest 4, plus framer-motion and lucide-react (already declared).
  - **Routing:** hash routing in `src/lib/route.ts:12,25`.
  - **Nav:** built from `sections` in `src/App.tsx:37-44`.
  - **Pages:** `src/components/pages.tsx`, with HomePage `:99`, LiveKpis `:46-97`, SectionPage `:173`, DemoPage `:187`, SearchPage `:331`.
  - **Demo schema:** `src/data/demos.ts`. Interface `:54-72`, ButtonSpec `:35`, `sections` `:1126`, `resolveButtons` `:1220` (silently drops unmatched buttons, which AC1 fixes). Example entry `cms-lakehouse` `:96-125`.
  - **Catalog:** `src/data/demo-catalog.json`, `{tenant, workspaces[{name,id,url,description,kind,jumpstart,items[]}]}`, loaded by `src/data/catalog.ts`.
  - **Theme:** `src/global.css` (`@custom-variant dark` `:5`, `@theme static` `:9`, light tokens `:35+`, `.dark` `:142`) plus `src/hooks/use-theme.ts`.
  - **KPI hook:** `src/hooks/use-semantic-model-query.ts:44-52` → `getRayfinClient().connectors[name].executeQuery`. Connector wiring is in `src/lib/connectors.ts` (below the `@generated` line) and `rayfin/rayfin.yml` (connector `cms`, `fabric-semanticmodel`, delegated auth).
  - **Specs:** `src/App.spec.tsx` (invariants) and `src/main.spec.tsx:84-116` (the "late translations" test).
- `temp/demo-deploy-prior-art/`:
  - `build_catalog.py`: `SHOWCASE` about `:24-26`, `UC - ` / `JS - ` prefixes, `ROUTE` `:11-20`. Delete the stale `build_catalog.py.bak`.
  - `fabapi.py`: `token` `:16-26`, `call` `:29-41` (doesn't raise on HTTP errors), `lro` `:44-63`, `ensure_item` `:113-127`, `run_job` `:130`.
  - `ask_agent.py:17-35` runs agent Q&A for AC7, AC8 and AC9 ground-truth checks.
  - `deploy_cms_wh.py:37-50` runs T-SQL via pyodbc with a token in attribute 1256.
- `temp/use-case-demo-deployments/hub/gen_cards.py` and `verify_links.py` generate hub cards and check deep links. Reuse both for AC10.

### Patterns to match
- **Manifest plus notebooks:** `scripts/demo_deploy/usecases/commercial-healthcare-operations.yaml` and its `notebooks/{bronze,silver,gold}/50_*.py`, in Databricks source format (`# COMMAND ----------`, `# MAGIC %md`), with `mode("overwrite").option("overwriteSchema","true")`.
- **Generator:** inherit `BaseGenerator`, put the module under a new package `data_generation/generators/programs/`, and register it in `DATASET_OUTPUTS` like the industry keys the last PRP wired.
- **Fabric REST for items the toolkit doesn't cover** (shortcuts, connections, mirrors, Copy job, Activator): `fabapi.call`/`lro` style, `az` token, no secrets.
  - Create Shortcut: `POST workspaces/{ws}/items/{lh}/shortcuts`, with target `amazonS3 {location, subpath, connectionId}`, `googleCloudStorage`, `adlsGen2`, or a SharePoint folder (`oneDriveSharePoint`).
  - The connection must already exist. The operator creates it in the UI so they can type the key.
- **Data agent publish and Q&A:** `scripts/demo_deploy/agent.py` plus `temp/demo-deploy-prior-art/ask_agent.py`.
- **Hub card content:** follow the `cms-lakehouse` entry shape in `demos.ts`. The talking-point tone follows the existing Repo Use Cases section.

### Conventions
- **Python:** snake_case, type hints, ruff and mypy clean, Conventional Commits (`feat(demo-pack): …`), and a CHANGELOG line under Unreleased.
- **Workspaces:** `Demo - <Title>`. Lakehouses: demo_deploy's `lh_*`; the storyline uses `lh_pilot`. Tables: `[layer]_[domain]_[entity]` (for example `gold_pilot_site_noshow`).
- **Cloud resources:** name prefix `fabric-demo-…`, tag `project=fabric-demo`. AWS lives only in **us-east-2**; other regions are denied by policy in that account.
- **Hub:** English-only copy, neutral branding, no mock data on screen (hub `AGENTS.md` rule 1). Use `npx rayfin`, never bare `rayfin`. Run `run-dax-query` before writing any new DAX (rule 4). Adding the new semantic-model connectors is consented by this PRP (rule 3).

### Gotchas
1. **Tenant-level Private Link is on.** Spark can't call Fabric REST (403), and Spark sessions take 3–6 min to start. All orchestration runs from the laptop through REST. Prefer the Docker `local-run` for notebook iteration.
2. **The Fabric new-item and connection wizards are cross-origin iframes,** which browser automation can't click into. Use REST via the page's token or `az`, and have the **operator** complete connection dialogs that take credentials.
3. **S3 shortcut:**
   - The IAM user needs `s3:GetObject`, `s3:ListBucket` and `s3:GetBucketLocation` on the demo bucket only. Use SSE-S3, not KMS; KMS requires extra rights or you get a 403.
   - The location is `https://<bucket>.s3.us-east-2.amazonaws.com`.
   - The bucket must not be behind a VPC or firewall.
   - `aws login` sessions are short, so re-run `aws login` when they expire.
4. **GCS shortcut:** an HMAC key on a service account with `storage.objects.get` and `storage.objects.list`. Endpoint `https://<bucket>.storage.googleapis.com`. Creating the HMAC prints the secret, so **the operator runs that one command**.
5. **SharePoint folder shortcut:** folder level only (no lists, no subsites), organizational-account auth, and it throttles with 429s. The list goes through **Copy job** (SharePoint Online List connector) instead.
6. **Snowflake mirroring:**
   - Privileges: `CREATE STREAM`, `SELECT`, `SHOW`/`DESCRIBE tables`.
   - Identifiers are case-sensitive and a mismatch **fails silently**.
   - Views sync only every 12 h, so use tables.
   - Replication is continuous and keeps the warehouse awake (see Clarification 11).
7. **Databricks mirror:** new schemas need `EXTERNAL USE SCHEMA` granted by the operator, who is the catalog owner. The deploy SP can't do it. Then refresh the mirror. Read the mirror through `abfss`, not `synapsesql` (memory `tut57_deployed_resources.md`).
8. **Copilot:**
   - Power BI Copilot needs a paid F2+ capacity and the tenant setting "Users can use Copilot and other features powered by Azure OpenAI".
   - The new setting "Make Microsoft Copilot available in Power BI and Fabric" is **off by default until 2026-12-08**, so check and enable it in item 0.
   - Standalone or app-scoped Copilot is retiring. Demo Copilot *inside the report*.
9. **Data agent in M365 Copilot:** Microsoft Learn contradicts itself. The connected-agent page says it's validated in Teams only; the newer "tool" page shows M365 Copilot. **Rehearse Teams first.**
   - Publishing to M365 Copilot has no public API; do it in the UI.
   - End users need Read on the agent **and** on the underlying data.
10. **Activator:**
    - The tenant admin can block the Teams app (`TeamsAppBlockedInTenant`), so check it in item 0.
    - Report alerts on Azure Maps visuals need the Location field, not lat/long. Put the alert on a card or table measure instead.
    - Recipient throttling applies.
11. **`resolveButtons` silently drops unmatched buttons.** AC1 makes this visible, so don't regress it while adding cards.
12. **Hub language:** `src/services/language.service.ts` can switch the Fabric *chrome* language to the host's. Demo copy stays English. Don't change this behaviour (it's covered by `main.spec.tsx:84-116`). Record the baseline result of that test in item 0, since it may already fail.
13. **Hub delegated auth:** KPIs run as the viewer, so viewers need Read and Build on each new model.
14. **`demo-catalog.json` and `rayfin.yml` carry tenant and item IDs.** They stay in `temp/`. Nothing under `temp/` is ever staged in the public repo.
15. **No live "Access to Care" dataset** (see Clarification 5).
    - VA Facilities API: https://developer.va.gov/explore/facilities, `apikey` header.
    - Fetch the facility list privately to `temp/innovation-demo/va/facilities.csv` and point `VA_FACILITIES_CSV` at it.
    - Generator unit tests use a 3-row **fictional** fixture under `validation/unit_tests/programs/fixtures/`.
16. **AWS spend:** the budget alert is at $100. Tiny objects only, under 50 MB total. No NAT gateways, compute or KMS keys.

### External references
- S3 shortcut: https://learn.microsoft.com/fabric/onelake/create-s3-shortcut (Authorization, Limitations). Create Shortcut REST: https://learn.microsoft.com/rest/api/fabric/core/onelake-shortcuts/create-shortcut
- GCS shortcut: https://learn.microsoft.com/fabric/onelake/create-gcs-shortcut (Authorization)
- ADLS Gen2 shortcut: https://learn.microsoft.com/fabric/onelake/create-adls-shortcut
- SharePoint / OneDrive shortcut: https://learn.microsoft.com/fabric/onelake/shortcuts/create-onedrive-sharepoint-shortcut
- SharePoint Online List connector: https://learn.microsoft.com/fabric/data-factory/connector-sharepoint-online-list-overview and https://learn.microsoft.com/fabric/data-factory/copy-job-connectors
- Snowflake mirroring: https://learn.microsoft.com/fabric/mirroring/snowflake and https://learn.microsoft.com/fabric/mirroring/snowflake-limitations
- Databricks mirroring: https://learn.microsoft.com/fabric/mirroring/azure-databricks-tutorial
- Dataverse link (only if available): https://learn.microsoft.com/power-apps/maker/data-platform/fabric-link-to-data-platform
- Copilot report pages: https://learn.microsoft.com/power-bi/create-reports/copilot-prompts-report-pages. Tenant setting: https://learn.microsoft.com/fabric/iq/connectors/copilot-power-bi-fabric. Dataflow Gen2 Copilot: https://learn.microsoft.com/fabric/data-factory/copilot-fabric-data-factory-get-started
- Data agent:
  - Create: https://learn.microsoft.com/fabric/data-science/how-to-create-data-agent
  - Sharing: https://learn.microsoft.com/fabric/data-science/data-agent-sharing
  - Copilot Studio tool: https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-studio-tool
  - M365 Copilot: https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-365-copilot
- Copilot Studio licensing (the trial can't publish): https://learn.microsoft.com/microsoft-copilot-studio/requirements-licensing-subscriptions
- Activator actions: https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/rule-actions. Power Automate: https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-trigger-power-automate-flows. From Power BI: https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-get-data-power-bi
- Lineage: https://learn.microsoft.com/fabric/governance/lineage
- Activity log schema: https://learn.microsoft.com/fabric/enterprise/powerbi/service-admin-auditing and https://learn.microsoft.com/fabric/admin/operation-list. Capacity Metrics timepoint: https://learn.microsoft.com/fabric/enterprise/metrics-app-timepoint-page (F64 = 64 CU-s/s = 1,920 CU-s per 30 s timepoint)
- Azure Maps visual tenant setting: https://learn.microsoft.com/fabric/admin/service-admin-portal-integration#users-can-use-the-azure-maps-visual
- Rayfin / Fabric Apps CLI: https://learn.microsoft.com/fabric/apps/cli-reference

## Implementation blueprint

**Waves and lanes (max 2):**
- **Wave 1:** item 0, the orchestrator and operator together.
- **Wave 2:**
  - Lane A: item 1, the hub, serial in the main checkout.
  - Lane B: item 2 then item 3, the public code, in a worktree.
- **Wave 3:**
  - Lane A: item 4, the Act 1 sources (live, operator steps), then item 5, the storyline workspace.
  - Lane B: items 7 and 8, the live deploys, after item 3 merges.
- **Wave 4:**
  - Item 6, Act 3, after item 5.
  - Item 9, hub registration, after items 1, 6, 7 and 8.
  - Item 10, runbook, teardown and dry run.

Only one Spark-heavy deploy runs on the capacity at a time. The orchestrator owns the browser session; lanes queue for it.

### Item 0 — Preflight, baselines and operator asks
- **Deliverable:** `temp/innovation-demo/preflight.md`.
  - Capacity state: resume it and confirm F64.
  - Tenant settings, checked in the browser admin portal: Azure OpenAI/Copilot, "Make Microsoft Copilot available in Power BI and Fabric", the data agent settings, Azure Maps visual, "Set alert" for Activator, "Users can access data stored in OneLake with apps external to Fabric".
  - Licensing:
    - Copilot Studio: check it, and start the self-service trial if it's missing.
    - M365 Copilot licenses: check them.
    - Whether the Activator Teams app is blocked.
  - Whether a Dataverse environment exists.
  - CLIs on PATH and signed in: `aws`, `gcloud`, `snow`/`snowsql`, `az`, `node`, `npx rayfin`.
  - Docker running, for `local-run`.
  - Hub local git: `git init`, a `.gitignore` (`node_modules/`, `dist/`, `rayfin/.env`, `.env*`, `rayfin/.deployments.json`), and a baseline commit. **First** confirm that the late background agent from the previous PRP ("Item 9b: Demo Hub Repo Use Cases", which finished 2026-12-01 after this PRP was written) left the hub consistent: the "Repo Use Cases" section renders, `npm run build` passes, and the demo count is as expected. Baseline whatever state is actually there, and record it.
  - Hub baseline: `npm run lint`, `npm test`, `npm run build`, with pass/fail counts and the named failing tests.
- **Operator asks, batched into one hand-off with ready-to-run `! <command>` lines or a `temp/*.ps1`:**
  - `aws login`.
  - `gcloud auth login`.
  - Snowflake connection setup.
  - VA API key sign-up, then set `VA_FACILITIES_API_KEY` in the environment.
  - `npx rayfin login`.
  - Anything the licensing check finds missing.
- **Owned files:** `temp/innovation-demo/preflight.md`, `temp/demo-apps/fabric-demo-hub/.gitignore`, `temp/demo-apps/fabric-demo-hub/.git/**`
- **Must NOT touch:** hub `src/**`, any public repo file.
- **Depends on:** none.
- **Acceptance criteria:**
  - The preflight file lists every check as OK, MISSING or FIXED, with the fallback chosen for each MISSING.
  - The hub baseline commit exists (`git -C temp/demo-apps/fabric-demo-hub log --oneline -1`).
  - The baseline test result is recorded.
- **Pattern references:** global CLAUDE.md §5 (operator asks), the brief's "Tenant" section.

### Item 1 — Demo Hub redesign  (lane A)
- **Deliverable:** the AC1 and AC2 features.
  - Load the `frontend-design` skill first.
  - Design tokens in `src/global.css` for both themes.
  - New components under `src/components/`: hero (SVG plus framer-motion, with a reduced-motion fallback), capability map, journeys, readiness badge, KPI strip restyle.
  - `resolveButtons` reports unresolved buttons instead of dropping them.
  - An empty "Innovation Program" section scaffold, filled by item 9.
  - New specs.
  - Commit in the hub's local git per logical step. Redeploy with `npx rayfin up --workspace-id <hub ws id from memory> --yes`, then capture screenshots in the browser.
- **Owned files:** `temp/demo-apps/fabric-demo-hub/src/**` except `src/data/demo-catalog.json`; `temp/demo-apps/fabric-demo-hub/index.html`; `temp/demo-apps/fabric-demo-hub/public/**`; `temp/demo-apps/fabric-demo-hub/package.json`; `temp/demo-apps/fabric-demo-hub/package-lock.json`; `temp/innovation-demo/evidence/hub/**`
- **Must NOT touch:** `rayfin/rayfin.yml`, `rayfin/connectors/**`, `src/data/demo-catalog.json`, `src/services/language.service.ts`, any public repo file.
- **Depends on:** 0.
- **Acceptance criteria:** AC1 and AC2. No demo card is lost: the count of demos is at least the baseline of 46.
- **Pattern references:** `src/components/pages.tsx:46-97` (KPI), `src/data/demos.ts:96-125` (entry), `src/global.css:5-142` (tokens), `src/App.spec.tsx` (invariants).

### Item 2 — Neutral generators  (lane B)  [P with item 1]
- **Deliverable:** package `data_generation/generators/programs/` with:
  - `appointment_reminder.py`: facilities, pilot sites, appointments, reminder-app logs, reminder-vendor logs, outreach results, and a site-tracker list. Built so a pilot cohort shows a measurable drop in no-shows against control sites, so "which sites cut no-shows most" has a clear answer.
  - `program_portfolio.py`: program intake, daily cloud cost by provider (AWS, Azure, GCP) and service, Fabric CU usage by workspace, and budgets. At least 2 programs are over budget.
  - `pbi_activity.py`: activity events plus capacity timepoints with the AC3 columns.
  - `va_access.py`: synthetic wait times, access scores and appointment volumes per facility from `VA_FACILITIES_CSV`.
  - Register all of them in `DATASET_OUTPUTS` and `DEFAULT_COUNTS`, with unit tests.
- **Owned files:** `data_generation/generators/programs/**`, `data_generation/generators/dataset_catalog.py`, `data_generation/generate.py`, `validation/unit_tests/programs/**`, `validation/unit_tests/test_dataset_keys.py` (delta 2026-12-01, operator-approved: exclude program keys from the casino-builder check; the CLI test uses the VA fixture)
- **Must NOT touch:** `notebooks/**`, `scripts/**`, `temp/**`.
- **Depends on:** 0.
- **Acceptance criteria:**
  - AC3.
  - `uv run pytest validation/unit_tests/programs -q` passes.
  - Ruff is clean.
  - The no-show and over-budget signals are asserted in tests.
  - Each generator stays at or under 500k rows by default.
- **Pattern references:** `data_generation/generators/base_generator.py:26-112`, `dataset_catalog.py:130`, `generate.py:296-302`.

### Item 3 — Notebooks + manifests + `workspace:` key  (lane B)
- **Deliverable:**
  - `notebooks/{bronze,silver,gold}/59_program_portfolio*.py`, `60_pbi_activity*.py` and `61_va_access*.py`.
  - Manifests `scripts/demo_deploy/usecases/{program-command-center,pbi-usage-adoption,veteran-access-explorer}.yaml`. Each has measures, relationships, a `dax_smoke`, and an agent with at least 4 few-shots. The command-center agent includes "Which programs are over budget?"
  - The optional `workspace:` key in `manifest.py` and `_schema.yaml`.
  - A README section on the new demos.
  - A CHANGELOG line.
- **Owned files:** `notebooks/bronze/59_*.py`, `notebooks/bronze/60_*.py`, `notebooks/bronze/61_*.py`; the same three patterns under `notebooks/silver/` and `notebooks/gold/`; `scripts/demo_deploy/manifest.py`; `scripts/demo_deploy/usecases/_schema.yaml`; `scripts/demo_deploy/usecases/program-command-center.yaml`; `scripts/demo_deploy/usecases/pbi-usage-adoption.yaml`; `scripts/demo_deploy/usecases/veteran-access-explorer.yaml`; `scripts/demo_deploy/README.md`; `tests/test_demo_deploy_manifest.py`; `tests/test_use_case_contracts.py` (only if a test must be scoped to `USE_CASES`); `CHANGELOG.md`
- **Must NOT touch:** `docs/use-cases/**`, `data_generation/**` (item 2's), the other manifests.
- **Depends on:** 2.
- **Acceptance criteria:**
  - AC4.
  - `local-run <id> --rerun` passes for all 3.
  - Gate commands pass.
  - The draft PR opens at the first merge.
- **Pattern references:** `scripts/demo_deploy/usecases/commercial-healthcare-operations.yaml`, `notebooks/*/50_*.py`, `manifest.py:90-100`.

### Item 4 — Act 1 external sources (live)
- **Deliverable:** generate `appointment_reminder` locally, then:
  - **AWS:** an S3 bucket `fabric-demo-appointments-<suffix>` in us-east-2, SSE-S3, tagged. Upload the appointments. Create IAM user `fabric-demo-s3-reader` with an inline read-only policy scoped to the bucket. **The operator** creates the access key in the console.
  - **Azure:** an RG `rg-fabric-demo-innovation` in the DLZ subscription (eastus2, tagged), with an ADLS Gen2 account and container `reminder-app-logs`. Upload the logs. Grant the operator Storage Blob Data Reader.
  - **GCP:** a project and bucket `fabric-demo-vendor-logs-<suffix>` (labeled), a service account with `roles/storage.objectViewer`, and the upload. **The operator** runs the HMAC create.
  - **Databricks:** schema `better_together.pilot_ref` with facility reference tables, loaded through the Tutorial 57 cluster. **The operator** grants `EXTERNAL USE SCHEMA`.
  - **Snowflake:** database `FABRIC_DEMO`, schema `OUTREACH`, tables loaded from CSV, XS warehouse with `AUTO_SUSPEND=60`.
  - **SharePoint:** site "Appointment Reminder Pilot" with document library folder `Project Documents` (3–5 neutral generated docs) and list `Pilot Site Tracker`. Create these in the browser with the operator signed in.
  - **Dataverse:** only if item 0 found an environment.
  - All commands go into `temp/innovation-demo/act1/setup_*.sh` so the setup is reproducible.
- **Owned files:** `temp/innovation-demo/act1/**`, `temp/innovation-demo/teardown.sh`
- **Must NOT touch:** public repo files, the existing Tutorial 57 schemas or mirror.
- **Depends on:** 0, 2.
- **Acceptance criteria:**
  - Every source is listable by its CLI.
  - Tags are present.
  - `teardown.sh` covers every resource created, with a dry-run flag. It is not run.
  - The AWS spend check is recorded.
- **Pattern references:** gotchas 3–7 and 16; the brief's "AWS demo account" section.

### Item 5 — Storyline workspace: Acts 1–2 (live)
- **Deliverable:**
  - Workspace `Demo - Appointment Reminder Pilot` with lakehouse `lh_pilot`.
  - Connections: the **operator** creates the S3, GCS and Snowflake connections in the UI; the orchestrator creates ADLS and SharePoint with an org account.
  - Shortcuts via the Create Shortcut REST API (S3, ADLS, GCS, SharePoint folder).
  - Databricks mirror (a new item in this workspace over `better_together`, `pilot_ref` schema) and Snowflake mirror.
  - Copy job for the SharePoint list.
  - Prebuilt Dataflow Gen2 → `gold_pilot_*` tables.
  - Direct Lake model and a backup report.
  - A published data agent with at least 4 few-shots.
  - Scripts `temp/innovation-demo/storyline/*.py` (using `fabapi`/`demo_deploy.fabric`), plus `validate_storyline.py` that prints a table with columns source | kind | rows | status.
- **Owned files:** `temp/innovation-demo/storyline/**`, `temp/innovation-demo/evidence/storyline/**`
- **Must NOT touch:** public repo files, the hub.
- **Depends on:** 4.
- **Acceptance criteria:** AC5, AC6. `validate_storyline.py` is all green. The agent answer matches SQL ground truth.
- **Pattern references:** `fabapi.py:29-127`, `scripts/demo_deploy/agent.py:83-185`, `ask_agent.py:17-35`, gotchas 2–9.

### Item 6 — Act 3: Copilot Studio, Teams, M365 Copilot, Activator (live)
- **Deliverable:**
  - A Teams team "Program Alerts (Demo)" with channel `pilot-alerts`.
  - An Activator rule on the no-show-rate measure → a Teams channel post, plus a custom action → a Power Automate flow (for example, it creates a follow-up item in the SharePoint tracker list).
  - Copilot Studio agent "Pilot Insights" with the Fabric data agent added as a tool, tested in the test pane.
  - Published to Teams and M365 Copilot if licensed (Clarification 3).
- **Owned files:** `temp/innovation-demo/act3/**`, `temp/innovation-demo/evidence/act3/**`
- **Must NOT touch:** the item 5 scripts, the hub, public repo files.
- **Depends on:** 5.
- **Acceptance criteria:** AC7.
- **Pattern references:** gotchas 9–10, the Activator and Copilot Studio references.

### Item 7 — Command center + PBI usage deploys (live)  [P with items 4–6]
- **Deliverable:**
  - `python -m scripts.demo_deploy deploy program-command-center` and `deploy pbi-usage-adoption`, then `validate` for each.
  - Report polish in Power BI web, ideally Copilot-assisted, which doubles as rehearsal. This includes the "all programs" close page (usage, spend, status) and the PBI-usage pages (active users, views, CU by workspace, top reports, trend).
  - A spend Activator alert to the Teams channel from item 6. If item 6 isn't done yet, create the team here and item 6 reuses it.
  - Agent ground-truth checks.
- **Owned files:** `temp/innovation-demo/command-center/**`, `temp/innovation-demo/pbi-usage/**`, `temp/innovation-demo/evidence/{command-center,pbi-usage}/**`
- **Must NOT touch:** public repo files (any fix found here goes back through item 3's branch), the hub.
- **Depends on:** 3.
- **Acceptance criteria:** AC8.
- **Pattern references:** `scripts/demo_deploy/README.md` usage, `__main__.py:88-147`.

### Item 8 — Veteran access explorer (live)  [P with items 4–6]
- **Deliverable:**
  - `temp/innovation-demo/va/fetch_facilities.py` reads the VA Facilities API (VHA facilities: id, name, lat/long, state, type; key from env, never printed) and writes `facilities.csv`.
  - `deploy veteran-access-explorer` with `VA_FACILITIES_CSV` set, then `validate`.
  - An Azure Maps report page labeled "synthetic access metrics".
  - Agent sample questions checked against SQL.
- **Owned files:** `temp/innovation-demo/va/**`, `temp/innovation-demo/evidence/va/**`
- **Must NOT touch:** public repo files, the hub.
- **Depends on:** 3 (and the API key from item 0).
- **Acceptance criteria:** AC9.
- **Pattern references:** gotcha 15, Azure Maps reference.

### Item 9 — Hub registration
- **Deliverable:**
  - Extend `build_catalog.py` to keep `Demo - *` workspaces (kind `showcase`), then rebuild `demo-catalog.json`.
  - Add `demos.ts` entries and the "Innovation Program" section: the storyline as a journey (Acts 1–3 plus Close) opening with the source-connection diagram, the command center, PBI usage and the Veteran explorer. Questions are only ones that were actually run against each agent.
  - Add a new Rayfin `fabric-semanticmodel` connector for the storyline or command-center model, with live KPIs. Run `run-dax-query` first.
  - Run `verify_links.py`, `npm run lint`, `npm test`, `npm run build`, then `npx rayfin up`.
  - Verify in the browser and save screenshots.
- **Owned files:** `temp/demo-apps/fabric-demo-hub/src/data/**`, `temp/demo-apps/fabric-demo-hub/src/queries/**`, `temp/demo-apps/fabric-demo-hub/src/lib/connectors.ts`, `temp/demo-apps/fabric-demo-hub/rayfin/rayfin.yml`, `temp/demo-apps/fabric-demo-hub/rayfin/connectors/**`, `temp/demo-deploy-prior-art/build_catalog.py`, `temp/demo-deploy-prior-art/build_catalog.py.bak` (delete), `temp/innovation-demo/evidence/hub-registration/**`
- **Must NOT touch:** public repo files, `src/global.css`, the item 1 components (except to fix a bug, recorded).
- **Depends on:** 1, 6, 7, 8.
- **Acceptance criteria:** AC10, AC2 (re-run).
- **Pattern references:** `demos.ts:96-125`, `use-semantic-model-query.ts:44-52`, `rayfin.yml` (the `cms` connector), `temp/use-case-demo-deployments/hub/gen_cards.py`, `verify_links.py`.

### Item 10 — Runbook, cost check, teardown plan, dry run
- **Deliverable:**
  - The private runbook `temp/demo-briefs/innovation-program-runbook.md` (AC12 contents, incorporating the brief's run notes).
  - The cost evidence (`aws ce get-cost-and-usage`, the Snowflake credit usage).
  - A stopped Snowflake mirror plus restart instructions.
  - The neutral follow-up GitHub issue "Tear down demo-pack cloud resources after 2026-12-04". It names no customer and only references `temp/innovation-demo/teardown.sh`.
  - The operator's Act 1 dry-run result recorded.
- **Owned files:** `temp/demo-briefs/innovation-program-runbook.md`, `temp/innovation-demo/evidence/cost/**`, `temp/innovation-demo/dry-run.md`
- **Must NOT touch:** the brief (read-only), public repo files.
- **Depends on:** 9.
- **Acceptance criteria:** AC11, AC12, AC13.
- **Pattern references:** the brief's "Run notes" and "Deadline" sections.

## Owned files (all items)
- Public:
  - `data_generation/generators/programs/**`, `data_generation/generators/dataset_catalog.py`, `data_generation/generate.py`
  - `validation/unit_tests/programs/**`, `validation/unit_tests/test_dataset_keys.py` (delta 2026-12-01)
  - `notebooks/bronze/59_*.py`, `notebooks/bronze/60_*.py`, `notebooks/bronze/61_*.py`, and the same patterns under `notebooks/silver/` and `notebooks/gold/`
  - `scripts/demo_deploy/manifest.py`, `scripts/demo_deploy/usecases/_schema.yaml`, `scripts/demo_deploy/usecases/program-command-center.yaml`, `scripts/demo_deploy/usecases/pbi-usage-adoption.yaml`, `scripts/demo_deploy/usecases/veteran-access-explorer.yaml`, `scripts/demo_deploy/README.md`
  - `tests/test_demo_deploy_manifest.py`, `tests/test_use_case_contracts.py`
  - `CHANGELOG.md`
  - `PRPs/backlog/innovation-program-demo-pack.md`
- Private (gitignored): `temp/demo-apps/fabric-demo-hub/**`, `temp/demo-deploy-prior-art/build_catalog.py`, `temp/demo-deploy-prior-art/build_catalog.py.bak`, `temp/innovation-demo/**`, `temp/demo-briefs/innovation-program-runbook.md`

## Validation gates
Run from the repo root in bash. Forward slashes are deliberate.

```bash
# Repo fast gate (lint + doc-contract tests)
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast

# Items 2-3: generators, manifests, contracts, idempotency
uv run pytest validation/unit_tests/programs tests/test_demo_deploy_manifest.py tests/test_demo_deploy_cli.py tests/test_use_case_contracts.py tests/test_write_idempotency_contract.py -q
uv run ruff check data_generation/ validation/ scripts/demo_deploy/
for id in program-command-center pbi-usage-adoption veteran-access-explorer; do
  FABRIC_POC_HASH_SALT=local VA_FACILITIES_CSV=validation/unit_tests/programs/fixtures/va_facilities_fixture.csv \
    python -m scripts.demo_deploy local-run "$id" --rerun || exit 1
done
python -m scripts.demo_deploy deploy program-command-center --dry-run

# Items 7-8 (live; needs az login + DEMO_* env from operator memory)
python -m scripts.demo_deploy validate program-command-center
python -m scripts.demo_deploy validate pbi-usage-adoption
python -m scripts.demo_deploy validate veteran-access-explorer

# Item 5 (live, private)
python temp/innovation-demo/storyline/validate_storyline.py

# Items 1 and 9 (hub; compare against the item-0 baseline)
(cd temp/demo-apps/fabric-demo-hub && npm run lint && npm test && npm run build)
python temp/use-case-demo-deployments/hub/verify_links.py

# AC13 hygiene (prints only a count, never the matches)
git diff origin/main...HEAD | grep -cE '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'   # expect 0
```

## Live smoke
Required. This PRP is almost entirely live (UI, external clouds, Fabric, Copilot).
- **Orchestrator** (browser plus REST): hub screenshots in both themes and both widths; every deep link opened once; `validate_storyline.py` and `demo_deploy validate` green; each agent asked its sample questions, with answers matched to SQL; the Activator alerts fired; the Copilot Studio test pane answers.
- **Operator:** types every credential (AWS key, GCS HMAC, Snowflake, VA API key), signs in (`aws login`, `gcloud auth login`, `npx rayfin login`, Fabric and M365 MFA), grants Databricks `EXTERNAL USE SCHEMA`, and does the Act 1 dry run on 2026-12-03.
- **Budget caps:**
  - AWS: under $100 total for the month (the budget alert exists); expected under $1.
  - GCP: free-tier-sized.
  - Snowflake: XS with auto-suspend, mirror stopped when idle.
  - Fabric: the existing F64.
- **Locks:** a single browser session owned by the orchestrator; at most one Spark-heavy deploy at a time on the capacity.

## CI parity
- CI: `.github/workflows` run pytest under Python 3.11 with uv and `mkdocs build` without `--strict`. Locally: Python 3.13 (`python`), uv-managed 3.11 for pytest/mypy. Docker is local-only, and `local-run` isn't in CI.
- The hub (Node, vitest) has no CI. Its gates run locally only.
- Draft PR opened at first item merge: yes (the item 3 branch).

## Constants mirroring ACs
| Constant (file) | AC | Test that asserts it |
|-----------------|----|----------------------|
| `MIN_FEWSHOTS = 3` (`scripts/demo_deploy/agent.py:14`); this PRP requires ≥4 per new manifest | AC4, AC8, AC9 | `tests/test_demo_deploy_manifest.py`: new test asserting the 3 new manifests have ≥4 few-shots |
| `MAX_FACT_ROWS = 10_000_000` (`manifest.py:17`); the new generators default to ≤500k | AC3 | `validation/unit_tests/programs/test_defaults.py` asserts `DEFAULT_COUNTS[k] <= 500_000` for the 4 new keys |
| Over-budget programs ≥2 (`program_portfolio.py`) | AC8 | `validation/unit_tests/programs/test_program_portfolio.py` |
| Pilot cohort no-show reduction > control (`appointment_reminder.py`) | AC6, AC7 | `validation/unit_tests/programs/test_appointment_reminder.py` |
| AWS cap $100 (AWS Budgets, not code) | AC11 | n/a (live: `aws budgets describe-budgets` output in evidence) |

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed
- [x] Owned files are glob-precise (they feed the overlap check)
- [x] No other live claim overlaps the owned files (overlap preview 2026-12-01: no live claims)
- [x] The live smoke is decided
- [x] A constants-mirror test is listed for each numeric AC

## Execution state
| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 0 | merged | (main checkout, temp/) | opus | preflight.md complete (every check OK/MISSING/FIXED with decisions 12-16); hub baseline 6cba926: lint 0 err/2 warn; test 193 pass/1 fail (main.spec late translations)/1 skip; build ok | 2026-12-02 |
| 1 | merged | hub local git main ef8db85 | sonnet | lint 0 err/2 warn (=baseline); test 206 pass/1 pre-existing fail/1 skip; build ok; rayfin up x2 ok; screenshots both themes 1440+400, no h-scroll on 6 routes (evidence/hub); 2 legacy buttons now show link-missing | 2026-12-01 |
| 2 | merged | prp/innovation-program-demo-pack | sonnet | unit 518 pass/1 skip; ruff clean; snyk 0; merged ff c8eec3b; draft PR #175 | 2026-12-01 |
| 3 | merged | prp/innovation-program-demo-pack 558566f | sonnet | 281 targeted + 1138 full pass; local-run --rerun PASS x3 (idempotent); ruff clean; snyk 0 new; hygiene 0; pushed PR #175 | 2026-12-01 |
| 4 | merged | temp/innovation-demo/act1 | sonnet+opus | S3, ADLS (HG sub), GCS (fabric-demo-ntbj6g), Databricks pilot_ref, Snowflake FABRIC_DEMO (2423 rows, svc user key-pair) all live + tagged; AWS $0; SharePoint site /sites/AppointmentReminderPilot (M365 group, desc tagged project=fabric-demo) + Project Documents (4 docx, REST 200) + list Pilot Site Tracker (12 items) on 2026-12-02; teardown dry-run OK incl. group delete | 2026-12-02 |
| 5 | merged | temp/innovation-demo/storyline | opus+sonnet | AC5: 4 table shortcuts + SharePoint Files shortcut + Snowflake and Databricks mirrors + SharePoint list via pipeline (Copy job REST rejects list source); validate_storyline ALL GREEN; lineage screenshots; S3/GCS/ADLS re-uploaded with UTC timestamps (scheduled_ts/event_ts/sent_ts visible). AC6: df_pilot_gold (creds bound in UI, broken empty table folder removed, funnel query rewritten) refreshes all 3 gold tables = wh_pilot_gold row for row; sm_pilot + rpt_pilot; Copilot report-page prompt rehearsed + saved fallback page; agent 2/2 = SQL. evidence/storyline | 2026-12-02 |
| 6 | merged | temp/innovation-demo/act3 (live) | opus | Copilot Studio Pilot Insights (Fabric IQ Data MCP -> da_pilot_insights; PAYG credits) answers = SQL in test pane, Teams and M365 Copilot Chat; Activator act_pilot_alerts: channel post in Program Alerts (Demo)/pilot-alerts + custom action -> Power Automate -> SharePoint follow-up item (both fired). evidence/act3/README.md. AC7 met | 2026-12-02 |
| 7 | merged | temp/wt-demo-pack (live) | sonnet | deploy+validate OK both (CC gold 780, PBI gold 67); agents match SQL (over budget: Granite, Dune, Fjord; PBI top-10 rank-10 tie only); 2026-12-02: pages added via PBIR updateDefinition. CC "All Programs" close page (7 visuals; first page; DAX spend 599,507.67 / budget 770,012.91 / 3 over budget). PBI "Usage Overview" + "Adoption Trend" (6+6 visuals). DAX failures 0; validate re-run green both (780 / 67). Snapshot + restore script in command-center/report_snapshot.py. Browser check: all pages render (screenshots in evidence/{command-center,pbi-usage}); Top-10 TopN filter was malformed (blank), fixed via pbi-usage/fix_topn.py. Teams team "Program Alerts (Demo)" + channels pilot-alerts, program-spend (Graph). Spend alert "Programs Over Budget becomes > 0" -> Teams message to operator, Activator item in CC workspace. Alert FIRED: Teams message 12:26 AM ET (value 3), evidence/command-center/spend-alert-teams.jpg. AC8 met | 2026-12-02 |
| 8 | merged | temp/wt-demo-pack (live) + temp/innovation-demo/va | sonnet | deploy+validate green (gold 3,741); 1,247 real VHA facilities from HRSA GIS (no key, ~2018 VAST snapshot, SOURCE.md); page 'Facility Access Map' (azureMap renders in browser, synthetic label, top-15 table) + titles/column polish (va/fix_page2.py); agent 3/3 match SQL (evidence/va/agent_ground_truth.md). Browser-verified 2026-12-02: map renders, top-15 shows avg wait (Dodge City 47.1 = agent/SQL); evidence/va/facility-access-map.jpg. AC9 met | 2026-12-02 |
| 9 | merged | temp/demo-apps/fabric-demo-hub (local git) | sonnet+opus | hub abc4336 + fe8d1d6 + 9502f21 (status fix). Innovation Program section, pilot journey opens with source diagram, live sm_pilot KPIs (13.3/22.9/10.1/0.7/31.8 = DAX), CC/PBI/VA cards with ground-truth questions; catalog 45->49 ws. Gates = baseline (216 pass / 1 pre-existing fail); verify_links ALL OK; rayfin up ok; browser: dark+light 1440, no h-scroll at 400px (iframe). evidence/hub-registration | 2026-12-02 |
| 10 | merged | temp/demo-briefs + temp/innovation-demo | opus | runbook temp/demo-briefs/innovation-program-runbook.md (links, checklist, click path per act, resets, fallbacks); AWS cost $0.00 (evidence/cost); SF mirror Stopped; teardown.sh dry-run OK + issue #176 (neutral); AC13 hygiene on public diff: guid 0 / acct 0 / names 0 / secrets 0. PR #175 merged to main a5c3fe0 (CI 12/12, review rule 1→0→1 restored identical, operator-approved; evidence/merge). 02:45 ET health check green (storyline ALL GREEN, 3x validate OK 780/67/3,741, verify_links ALL OK; health-1202/); demo_day.py (status/up/down, snyk 0) + dry-run.md template; 3 merged agent worktrees removed. 12-02 ~10:20 ET operator ran demo_day up (F64 Active, SF mirror Running); post-restart SQL endpoint stale metadata fixed via refreshMetadata (now in demo_day up), storyline ALL GREEN; dry run moved to 12-02. Closed with the Act 1 dry run DEFERRED (Clarification 21). Remaining for the operator: operator Act 1 dry run 12-03 (dry-run.md), F64 scale + SF mirror start 12-03 AM | 2026-12-02 |

## Completion note (filled at ship)
**Shipped 2026-12-02.**

**Commits and PR:** the public code merged via PR #175 (merge commit `a5c3fe0`; head `4b66d45`; CI: all check runs succeeded, auto-merge skipped). The main review rule was relaxed 1→0→1 for the merge, with the operator's approval, and restored identically (`temp/innovation-demo/evidence/merge/`). Private work lives in gitignored `temp/` (hub local git `abc4336`/`fe8d1d6`/`9502f21`, storyline, act3, the command-center, pbi-usage and va scripts, and the runbook).

**Evidence per AC:**
- **AC1, AC2, AC10:** Execution-state items 1 and 9 (`temp/innovation-demo/evidence/hub*`).
- **AC3, AC4:** items 2 and 3; PR #175 CI.
- **AC5, AC6:** item 5; `validate_storyline.py` ALL GREEN, re-run 12-02 after the mirror restart (`temp/innovation-demo/health-1202/storyline-after-up.log`).
- **AC7:** item 6 (`evidence/act3/README.md`).
- **AC8, AC9:** items 7 and 8; `validate` green, re-run 12-02 (`health-1202/*.log`).
- **AC11:** item 10 (`evidence/cost`, `teardown.sh` dry run, issue #176).
- **AC13:** item 10 hygiene counts (0/0/0/0).

**Deviations:**
- **AC5:** the SharePoint list loads through a pipeline copy activity, not a Copy job, because the Copy job REST API rejects the list source.
- **AC3/AC9:** the facility source is a public HRSA VHA locations snapshot rather than the VA Facilities API (Clarification 19).
- **Dates:** the capacity was scaled to F64 and the Snowflake mirror started on 12-02, a day early. `demo_day.py` was added: status, plus `up` and `down`; `up` now refreshes SQL-endpoint metadata after a mirror restart.

**Descoped:** Dataverse (Clarification 14).

**Follow-ups:**
- #176: teardown after 12-04.
- #179: record the deferred dry run.
- The Teams-trial billing reminders in `temp/innovation-demo/followups.md`.

### Acceptance criteria not met
- **AC12 Runbook and dry run.**
  - **Measured:** the runbook is complete (`temp/demo-briefs/innovation-program-runbook.md`); the operator's Act 1 dry run has **not** been done or recorded yet.
  - **Target:** the dry run is done and recorded.
  - **Decision:** the operator, 2026-12-02 (Clarification 21), closed the PRP before the dry run so the dependent PRP `va-mission-showcase` could start. The dry run happens before the 12-04 demo and is recorded in `temp/innovation-demo/dry-run.md`.
  - **Follow-up:** issue #179.

## Close-out checklist
- [ ] AC table: each AC met or not met, with the decision for every not-met one
- [ ] CI green, with evidence
- [ ] Claim released
- [ ] Worktrees removed
- [ ] CHANGELOG line (or "n/a: release-please")
- [ ] TOOL_REGISTRY entry
- [ ] Kit deploy needed? (yes/no)
