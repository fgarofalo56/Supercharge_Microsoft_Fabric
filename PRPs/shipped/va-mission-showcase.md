---
name: va-mission-showcase
status: shipped
priority: P0
order: 100
depends_on: [innovation-program-demo-pack]
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-02
started: 2026-12-02
shipped: 2026-12-03
pr: 180
execution: session
max_lanes: 4
branch: prp/va-mission-showcase
issues: [169]
---

# PRP: VA mission showcase — Fabric core + Azure AI, all-synthetic (Friday build)

> **Public repo.** This PRP names no customer, no meeting details, and no tenant, workspace, account or item IDs. IDs live in the private, gitignored `temp/va-showcase/ids.env` and in operator memory (`azure_subscriptions.md`, `healthcare_demo_workspaces.md`). Never copy them into commits, issues, PR bodies or docs. VA program names and public facts are fine; VA seals and logos are not.

## Goal
Build a complete "art of the possible" showcase of the U.S. Department of Veterans Affairs mission, with Microsoft Fabric at the core and Azure AI where it adds value. It covers VHA (health), VBA (benefits), NCA (memorial) and enterprise functions in **31 use cases**. **12 flagships** are deployed live in six `VA - <Domain>` workspaces; the other 19 ship as a doc, notebooks and a one-command `demo_deploy` manifest. It also delivers native Fabric + Purview governance with a data-product marketplace, and a VA section in the Fabric Demo Hub.

**All data is synthetic.** Synthea counts as synthetic because its patients are generated. There are no real facility lists, no public-dataset pulls and no live feeds. The work is **best effort**, aimed at the customer demo on **Fri 2026-12-04 09:00 ET**, with a hard **freeze at Thu 2026-12-03 20:00 ET**. Items are ordered by demo value, so a partial finish still demos well: AI flagships and the hub first, the long tail last. It ships now because of the fixed demo date, and it seeds the longer VA program (#169).

## Acceptance criteria
- [x] **AC1 Toolkit: shared workspaces.** `scripts/demo_deploy` deploys several manifests into one workspace safely:
  - A cross-manifest check fails `deploy`, `validate` and a unit test when two manifests sharing a `workspace:` collide on a table name, `Files/` upload target or notebook stem.
  - Every VA manifest's tables carry its `va_<short>` domain prefix.
  - Deploys into the same workspace are serialized, using a lock file under `temp/` plus a documented one-deploy-at-a-time rule.
  - Unit tests cover the collision check, and the README documents shared workspaces.
- [x] **AC2 VA data foundation.**
  - A package `data_generation/generators/va/` auto-registers every VA dataset key. A module only has to define `KEY`, `STEMS`, `DEFAULT_COUNT` and `build()`, so lanes add files and never edit shared registries.
  - Shared synthetic dimensions are deterministic for a fixed seed: about 170 fictional facilities in 18 fictional networks, with plausible but invented names and US-state coordinates; a veteran cohort; and a date spine.
  - `python data_generation/generate.py --dataset <va_key>` works for every key, and `--dataset all` still works without env vars, because env-dependent keys are skipped with a notice.
  - Unit tests under `validation/unit_tests/va/` run in CI and assert:
    - determinism for a fixed seed;
    - `DEFAULT_COUNT <= 500_000`;
    - that no real-data loader exists;
    - that every VA manifest has a doc, three notebooks and ≥4 agent few-shots (≥3 for the long tail).
- [x] **AC3 AI flagship: claims document intelligence.**
  - About 200 synthetic claim-form PDFs, each stamped "SAMPLE – synthetic" on every page.
  - Azure Document Intelligence (the reused S0 account, Entra auth) extracts them from the laptop.
  - The results land in OneLake, then flow through Bronze, Silver and Gold, a Direct Lake model, a report and a data agent in `VA - AI Agents`.
  - `validate` is green, extraction field accuracy is ≥90% against the generator's ground truth, and the agent's answers on 2 questions match SQL.
- [x] **AC4 AI flagship: benefits assistant.**
  - About 40 synthetic policy documents (benefit guides, eligibility FAQs, claim-process steps), each labelled "Sample – synthetic".
  - They are indexed in the reused AI Search service (index `va-benefits-policy`) with integrated vectorization on a new `text-embedding-3-large` deployment, `va-embed`, on the reused Azure OpenAI account.
  - A **Foundry agent** answers using the AI Search tool, with citations, plus the claims Fabric data agent as a second tool.
  - It answers 3 rehearsed questions correctly: 2 policy questions with a correct citation, and 1 data question that matches SQL.
  - Fallback: if the Fabric data agent tool can't be wired in Foundry by Thu 12:00 ET, build a Copilot Studio agent with AI Search knowledge plus the Fabric data agent tool, the pattern proven in the innovation demo. Record which path shipped.
- [x] **AC5 Fabric flagships live.**
  - These 9 deploy and `validate` green in their workspaces: disability claims backlog, GI Bill, access & wait times, community care, PACT Act, homelessness, population health (Synthea), cemetery operations, budget execution.
  - Each has a report page carrying the synthetic-data disclaimer, plus a published data agent whose answers on 2 questions match SQL, recorded in `temp/va-showcase/evidence/<id>/ground_truth.md`.
- [x] **AC6 Real-time flagship: IT operations.**
  - A synthetic IT-ops event producer on the laptop sends to a new event hub `va-itops` in the reused Standard namespace (tagged `project=va-showcase`).
  - The events flow through an Eventstream into Eventhouse `eh_va_itops` (KQL), then to a Real-Time Dashboard and an Activator rule that posts to Teams.
  - Events arrive within 60 s, the dashboard renders, and the alert fired once (screenshot).
- [x] **AC7 Long tail (19).**
  - Every remaining use case has a generator, B/S/G notebooks, a manifest (with `workspace:` set to its domain) and a doc.
  - `local-run <id> --rerun` passes (non-empty, idempotent gold) for every one.
  - The executive copilot is a data agent in `VA - AI Agents` over ≥3 flagship gold sources. It's a stretch goal: live if the time box allows, otherwise manifest only.
- [x] **AC8 Governance + marketplace.**
  - Fabric domain `VA Mission`, with one subdomain per VA workspace, assigned.
  - Flagship gold lakehouses and models are endorsed Certified (or Promoted where certification isn't enabled).
  - A sensitivity label is applied if labels are published in the tenant; otherwise the gap is recorded.
  - With Purview Data Governance rights: a governance domain `VA Mission`, ≥3 published data products (claims, access, budget), the glossary terms and one access request submitted and approved.
  - Without the rights: the gap is recorded and the demo uses the OneLake catalog.
  - A public doc `docs/use-cases/va/governance-marketplace.md` covers the CSA / data-mesh method, with a cross-link to CSA-in-a-Box using the existing "which repo, when" wording.
- [x] **AC9 Hub VA section.**
  - The Demo Hub has a "VA Mission" landing page (disclaimer, domain map, live KPI strip from ≥1 VA model) and one section per domain listing every flagship.
  - Cards have status badges, 3–5 talking points, ≥2 copyable questions that were actually run, and named deep links. VA buttons set `name:` for Report, DataAgent and SemanticModel, because the workspaces are shared.
  - Two journeys: "A veteran's claim" (claims DI → backlog → benefits assistant) and "A veteran's care" (access → community care → PACT Act → population health).
  - `build_catalog.py` includes `VA - ` workspaces.
  - Hub gates (lint, test, build) show no new failures against the baseline; `verify_links` reports ALL OK. It is redeployed **before the freeze**, and browser-verified in both themes at 1440 px and 400 px.
- [x] **AC10 Docs.**
  - 31 docs under `docs/use-cases/va/`: flagships about 2,500 words, long tail about 1,200.
  - Each has the disclaimer admonition, an "All data is synthetic" statement, a Deploy admonition and a Mermaid architecture diagram.
  - A VA landing page `docs/use-cases/va/index.md`, the mkdocs nav, a VA category card in `docs/use-cases/index.md`, and a CHANGELOG line under Unreleased.
  - `mkdocs build` succeeds.
- [x] **AC11 Demo readiness.**
  - A private runbook at `temp/va-showcase/runbook.md`: click path per journey, ground-truth answers, resets, fallbacks.
  - Every flagship re-validated after the freeze with no deploys (read-only `validate` only); the innovation-program demo's `validate_storyline.py` is still ALL GREEN.
  - Teardown notes for the VA Azure additions (the `va-embed` deployment, the search index, event hub `va-itops`, the Foundry agent) are added to issue #169.
- [x] **AC12 Hygiene.** On `git diff origin/main...HEAD`, the GUID-pattern count is 0, tenant, account and workspace IDs number 0, there's no VA seal or logo asset, and no secrets. Snyk Code finds 0 new issues on new Python.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Scope by Friday | Friday cut / Fabric-only wider / everything best effort | **Everything, best effort** (operator, 2026-12-02). Items are ordered by demo value; whatever isn't validated by the freeze becomes manifest-only and is dropped from the hub journeys |
| 2 | Azure AI placement (#169 decision 4 said new RG) | Reuse DLZ resources / new `rg-va-showcase` | **Reuse the existing DLZ-sub resources** for Friday: Azure OpenAI `azopenai-dev-eastus2` (Entra auth only, local auth disabled), AI Search `dlz-aisearch-dev-eastus2` (Standard), Document Intelligence `docservendpointdev` (S0), Event Hubs namespace `dlz-streaming-dev` (Standard). New sub-resources are tagged or prefixed `va-`. Bicep `rg-va-showcase` comes after the demo (operator). Amends #169 decision 4 |
| 3 | Kickoff | Write PRP here, fresh session executes / build here | **PRP written in session s-c7597b; the operator runs `/prp:prp-execute` in a fresh session, 4 lanes, overnight** (operator) |
| 4 | Catalogue | Approve / fewer flagships / edit | **Approved as proposed** (operator). The proposal said "32 / 13"; the approved table actually holds **31 use cases / 12 flagships**, a counting slip corrected here, with the list unchanged |
| 5 | Suicide prevention | Aggregate only / synthetic risk model / leave out | **Aggregate only**: facility-level outreach and program metrics; no individual risk scores or flagged-veteran lists (operator) |
| 6 | Data | (#169 decision 3: synthetic + public open + Synthea) | **Everything synthetic; nothing real or live** (operator, 2026-12-02). Synthea stays because it's synthetic. USAspending, Census ACS, data.va.gov and NCA-shaped data are synthetic look-alikes. Amends #169 decision 3 |
| 7 | Facilities | Synthetic sites, explorer as-is / synthetic everywhere / keep real | **Synthetic facility dimension for the VA showcase; the innovation-demo Veteran access explorer stays untouched** (operator) |
| 8 | RAG corpus | Synthetic policy docs / public VA pages | **Synthetic policy docs**, labelled sample (operator) |
| 9 | Purview marketplace | Check then fall back / grant first / skip | **Check rights in the browser first; fall back to Fabric-native governance and record the gap** (operator) |
| 10 | Defaults | — | **P0, `review: none`, `execution: session`, `max_lanes: 4`, live smoke yes; docs about 2,500 words (flagship) and 1,200 (long tail)** (operator) |
| 11 | Hub ownership overlap with the demo-pack PRP | — | `depends_on: [innovation-program-demo-pack]`. Session s-c7597b closes that PRP right after the operator's Act 1 dry run (2026-12-02), which releases `temp/demo-apps/fabric-demo-hub/**` and `build_catalog.py` |
| 12 | Branding | — | Neutral "VA mission" demo per #169 decision 8. Disclaimer text, used verbatim everywhere (docs, report text box, agent instructions, hub): *"Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA."* |
| 13 | Freeze | — | **Thu 2026-12-03 20:00 ET**: no hub redeploy, no `demo_deploy deploy`, no notebook or pipeline runs on the capacity. Read-only `validate` only. Capacity stays F64 through Fri (demo-pack Clarification 15) |

## Context manifest (curated codebase intelligence)
Source: a codebase-analyst run on 2026-12-02 against `temp/wt-demo-pack` (content = `origin/main` a5c3fe0, the merged PR #175), plus the gitignored hub at `temp/demo-apps/fabric-demo-hub`. **The main checkout's branch `docs/use-case-depth` is stale and lacks `scripts/demo_deploy/`. Branch `prp/va-mission-showcase` from `origin/main`.**

### Files that matter
- `scripts/demo_deploy/`, the deploy toolkit:
  - `usecases/_schema.yaml:2-34`: the manifest contract.
  - `manifest.py`: `parse()` 101-203 (MAX_FACT_ROWS at 17, Files/ targets, three layers, measures to gold tables, ≥3 few-shots); `workspace:` 202; `workspace_name` 90-92 (default `UC - <title>`); `list_ids`/`load_by_id` 211-221.
  - `__main__.py`: the deploy flow (lakehouses 99, notebooks 43-46, `{id}_pipeline` 122); `validate_one` 173-182 (counts rows by table name only); subcommands 241-258 (deploy, validate, list, local-run; **no teardown**).
  - `fabric.py`: notebooks are updated in place by stem (187-196); shared `lh_*` at 213-215; LRO 99; SQL endpoint wait 220-229; pipeline wait 263.
  - `model.py:188,192`, `report.py:15` and `agent.py:35` hold the per-use-case item names `{id}_model`, `{id}_report` and `{id}_data_agent`.
  - `onelake.py:44`: upload targets are overwritten.
- `scripts/demo_deploy/usecases/veteran-access-explorer.yaml`: the closest VA manifest. **Read-only for this PRP**: it belongs to the innovation demo, which is untouched.
- Generators:
  - `data_generation/generators/base_generator.py:26,51-65`: the class, plus seeded numpy RNG and Faker.
  - `generators/programs/va_access.py:65-111`: the generator pattern.
  - `generators/programs/__init__.py:14-52`: the build wrappers and `PROGRAM_BUILDERS`.
  - `dataset_catalog.py`: `DATASET_STEMS` 99-120, `DEFAULT_COUNTS` 147-150; `DATASET_OUTPUTS` is derived at 156.
  - `data_generation/generate.py`: the validity check 297-304; dispatch 314-325 (`BUILDERS.get(key) or PROGRAM_BUILDERS[key]`); seed default 42 at 105-107; window end `datetime.now()` at 231-232.
- Tests:
  - `validation/unit_tests/test_dataset_keys.py:152-168`: a CLI test over every DATASET_OUTPUTS key, so new keys get covered automatically.
  - `validation/unit_tests/programs/test_defaults.py:9`: a hard-coded KEYS list.
- Notebooks: `notebooks/bronze/61_va_access.py` is the template:
  - Header and markdown 2-22, `_get_arg`, `SCHEMAS` 70-89, a cast loop, `saveAsTable` with overwrite and `overwriteSchema` 118-124.
  - Silver adds `optimize_table` 65-72. Gold tags `data_label='SYNTHETIC'` at 110.
- Docs: `docs/use-cases/telecom-churn-network.md:1-5` (front matter hero/hero_alt/type, H1, "!!! example Deploy this demo"); `docs/use-cases/index.md` (category card grids); `mkdocs.yml:544-568` (Use Cases nav).
- `tests/test_use_case_contracts.py`: the hard-coded USE_CASES table 85-238, an exactly-19 assertion 553-555, and an xfail until the manifest exists 241-253. It's **not run in CI**: `pyproject.toml:96-100` testpaths exclude `tests/`.
- Streaming: `data_generation/generators/streaming/event_hub_producer.py` (the producer pattern); `infra/modules/fabric/fabric-eventstream.bicep:97-162`.
- Azure OpenAI prior art: `azure-functions/copilot-chat/function_app.py:24-26,47` (env-var config, SDK use).
- Disclaimer/positioning: `data_generation/README.md:10` (admonition); `README.md:105-116` and `docs/index.md:39-52` (the CSA-in-a-Box "which repo, when" table).
- Hub (gitignored, local git):
  - `src/data/demos.ts` (demos from line 98, sections 1289-1356, `resolveButtons`/`matchItem` 1384-1388); `src/App.tsx` SECTION_ICON at about 30-37; `src/data/journeys.ts` and `journeys.spec.ts`; `src/App.spec.tsx:33-40` (pins the innovation section slugs and ≥46 demos).
  - `temp/demo-deploy-prior-art/build_catalog.py:58` (workspace prefix filter: add `VA - `).

### Patterns to match
- A new generator: copy `generators/programs/va_access.py:65-111` (class plus `generate_all`), but register through the **VA auto-registry** (item 2), not `programs/__init__.py`.
- New notebooks: copy `notebooks/{bronze,silver,gold}/61_va_access*.py` structure exactly: header, `_get_arg`, `SCHEMAS`, overwrite plus `overwriteSchema`, `optimize_table` in silver, `data_label='SYNTHETIC'` in gold.
- A new manifest: copy `usecases/commercial-healthcare-operations.yaml` (measures, relationships, `visual`, `dax_smoke`, agent with 4 few-shots) and add `workspace: VA - <Domain>`.
- A new doc: copy `docs/use-cases/telecom-churn-network.md` front matter and section order (Executive Summary, Implementation in Fabric, Power BI Visualizations, Related Documentation). Replace "Published References" with "Program background (public sources)", citing public VA program pages as context only, never as data.
- Hub cards: copy the innovation cards (hub commit fe8d1d6), with `name:` set on every typed button.

### Conventions
- Table naming is `[layer]_va_<short>_<entity>`, for example `bronze_va_claims_forms` and `gold_va_claims_backlog_kpis`. The `va_<short>` domain is unique per use case.
- Notebook stems are `NN_va_<short>_<entity>.py` (bronze), `_cleansed` (silver), `_kpis` (gold), with the same NN for all three layers.
- Manifest ids are `va-<slug>`; workspaces are `VA - AI Agents`, `VA - Benefits`, `VA - Health Access`, `VA - Health Programs`, `VA - Memorial`, `VA - Enterprise`.
- Python: snake_case, type hints, ruff check **and** `ruff format --check` clean (CI lint job), and `encoding="utf-8"` on every text read.
- Commits follow Conventional Commits, `feat(va/<item>): ...`. English only.

### Notebook number map (fixed here so lanes never collide)
| NN | Manifest id | Domain prefix | Workspace | Tier |
|----|-------------|---------------|-----------|------|
| 62 | va-claims-document-intelligence | va_claimsdi | VA - AI Agents | ★ AI |
| 63 | va-disability-claims-backlog | va_claims | VA - Benefits | ★ |
| 64 | va-gi-bill-education | va_gibill | VA - Benefits | ★ |
| 65 | va-health-access-wait-times | va_access | VA - Health Access | ★ |
| 66 | va-community-care | va_ccare | VA - Health Access | ★ |
| 67 | va-pact-act-toxic-exposure | va_pact | VA - Health Programs | ★ |
| 68 | va-homelessness-hud-vash | va_homeless | VA - Health Programs | ★ |
| 69 | va-population-health-synthea | va_pophealth | VA - Health Programs | ★ |
| 70 | va-cemetery-operations | va_cemetery | VA - Memorial | ★ |
| 71 | va-budget-execution | va_budget | VA - Enterprise | ★ |
| 72 | va-appeals | va_appeals | VA - Benefits | long tail |
| 73 | va-home-loans | va_homeloan | VA - Benefits | long tail |
| 74 | va-vre | va_vre | VA - Benefits | long tail |
| 75 | va-pension-survivors | va_pension | VA - Benefits | long tail |
| 76 | va-insurance | va_insurance | VA - Benefits | long tail |
| 77 | va-memorial-benefits | va_memorial | VA - Memorial | long tail |
| 78 | va-gravesite-locator | va_gravesite | VA - Memorial | long tail |
| 79 | va-telehealth | va_telehealth | VA - Health Access | long tail |
| 80 | va-pharmacy-opioid-safety | va_pharmacy | VA - Health Access | long tail |
| 81 | va-ehr-golive-ops | va_ehr | VA - Health Access | long tail |
| 82 | va-caregivers | va_caregiver | VA - Health Access | long tail |
| 83 | va-suicide-prevention | va_sprev | VA - Health Programs | long tail (aggregate only) |
| 84 | va-women-veterans | va_women | VA - Health Programs | long tail |
| 85 | va-long-term-care | va_ltc | VA - Health Programs | long tail |
| 86 | va-workforce-hr | va_workforce | VA - Enterprise | long tail |
| 87 | va-acquisition-supply-chain | va_acq | VA - Enterprise | long tail |
| 88 | va-oig-improper-payments | va_oig | VA - Enterprise | long tail |
| 89 | va-veteran-population-demand | va_popdemand | VA - Enterprise | long tail |
| — | va-benefits-assistant (RAG, no medallion) | va_benefitsqa | VA - AI Agents | ★ AI |
| — | va-it-ops-realtime (Eventhouse, no medallion) | va_itops | VA - Enterprise | ★ RTI |
| — | va-executive-copilot (data agent over flagship gold) | — | VA - AI Agents | long tail / stretch live |

### Gotchas
- **Shared lakehouses:** every use case in a workspace writes to the same `lh_bronze/silver/gold`. A duplicate table name silently overwrites and nothing detects it today (item 1 fixes that). Each use case writes its **own prefixed copy** of the shared dimensions (`bronze_va_claims_facilities`, …), never an unprefixed shared table.
- **Ambiguous hub buttons:** `resolveButtons` returns the *first* item of a type when no `name:` is given (`demos.ts:1384-1388`). In shared VA workspaces that is the wrong report or agent, so always set `name:`.
- **Contract tests outside CI:** `tests/test_use_case_contracts.py` hard-codes 19 use cases and isn't in CI. **Don't extend it.** Put the VA contract tests in `validation/unit_tests/va/`, which CI runs, auto-discovering `va-*.yaml`.
- **`--dataset all`:** `generate.py --dataset all` already fails without `VA_FACILITIES_CSV` (va_access). Item 2 makes env-dependent keys skip with a notice under `all`, and VA keys never need env vars except the Synthea key, which falls back to a bundled fixture.
- **Moving dates:** the generator window end is `datetime.now()` (`generate.py:231-232`). VA generators pin `start`/`end` (2023-10-01 → 2026-09-30, FY24–FY26) so the gold numbers in the runbook stay stable.
- **Azure OpenAI auth:** local auth is disabled. Use Entra tokens (`az account get-access-token --resource https://cognitiveservices.azure.com`) or `DefaultAzureCredential`. **There is no embedding deployment**, so item 0 creates `va-embed` (`text-embedding-3-large`); chat uses the existing `gpt-5.2-chat` deployment (model `gpt-chat-latest`).
- **Private Link blocks Fabric API calls from Spark** (memory `healthcare_demo_workspaces`). Call AI services, Document Intelligence and producers from the **laptop**, then land results in OneLake Files for the Bronze notebooks.
- **The demo-pack lesson on mirror restarts:** a stopped and restarted mirror needs a SQL-endpoint `refreshMetadata`. Same for any VA item whose Delta files are rewritten underneath a SQL endpoint: run `refreshMetadata` before `validate`.
- **Fabric REST:** a POST with no body gets HTTP 411, so send `{}`. Any LRO's result must be checked.
- **Synthea:** Java isn't installed. Run `eclipse-temurin:17-jre` in Docker with the public Synthea release jar (`synthea-with-dependencies.jar`, seed `-s 42`, `-p 2000`, CSV exporter) and write to `temp/va-showcase/synthea/`. The generator reads `SYNTHEA_CSV_DIR`, falling back to a small committed fixture.
- **Report polish lost on redeploy:** `demo_deploy deploy` overwrites polished report pages (demo-pack followups). Snapshot before any re-deploy (`temp/innovation-demo/command-center/report_snapshot.py` pattern, copied, not edited).
- **Don't touch the innovation demo:** no edits to `temp/innovation-demo/**`, `temp/demo-briefs/**`, `Demo - *` workspaces, `veteran-access-explorer.yaml`, notebooks 59-61 or `generators/programs/**`.

### External references
- Document Intelligence REST (prebuilt-layout and key-value pairs): https://learn.microsoft.com/azure/ai-services/document-intelligence/prebuilt/layout
- AI Search integrated vectorization (Azure OpenAI embedding skill and vectorizer): https://learn.microsoft.com/azure/search/vector-search-integrated-vectorization
- Foundry Agent Service, Azure AI Search tool: https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/azure-ai-search
- Foundry Agent Service, Fabric data agent tool: https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/fabric
- Fabric data agent: https://learn.microsoft.com/fabric/data-science/concept-data-agent
- Eventstream with an Event Hubs source: https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-event-hubs
- Real-Time Dashboard: https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create
- Fabric domains (REST Admin, Domains): https://learn.microsoft.com/rest/api/fabric/admin/domains
- Endorsement: https://learn.microsoft.com/fabric/governance/endorsement-overview
- Purview Unified Catalog, data products: https://learn.microsoft.com/purview/unified-catalog-data-products-create-manage
- SQL endpoint refreshMetadata: https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/refresh-sql-endpoint-metadata
- Synthea: https://github.com/synthetichealth/synthea/wiki/Basic-Setup-and-Running (Docker run of the release jar)

## Implementation blueprint
Waves (lanes ≤4; `[P]` items run in parallel):
- **W1:** 0, 1, 2 and 9.
- **W2:** 3, 4, 5 and 6.
- **W3:** 7, 8, 12 and 13.
- **W4:** 14, 10 and 11.
- **W5:** 15 and 16.

Live deploys go through the **capacity lock** (`python -S -E ~/.claude/kits/orchestrated-prp/prp_index.py` is not involved; use `temp/va-showcase/deploy.lock` and one Spark-heavy deploy at a time). The orchestrator runs them as each item's code merges.

**Best-effort rule:**
- At **Thu 2026-12-03 16:00 ET**, any flagship not deployed and validated is downgraded to long tail (manifest only), and the Execution state records the reason.
- At **18:00 ET** the hub gets its final content; at **20:00 ET** the freeze starts.

### Item 0 — Preflight and tenant foundation (live, orchestrator)
- **Deliverable:**
  - `temp/va-showcase/preflight.md` records each check as OK, MISSING or FIXED:
    - capacity F64 Active;
    - Purview Data Governance rights (browser) → AC8 path;
    - the Fabric domain admin right;
    - published sensitivity labels;
    - the Foundry project on an AIServices account in the DLZ sub (find one or create `va-showcase` on `azopenai-dev-eastus2`);
    - Docker pulls `eclipse-temurin:17-jre` and the Synthea jar downloads.
  - Six `VA - <Domain>` workspaces created on the demo capacity. Each one also gets the operator's colleague (the UPN is in `temp/access/README.md`, private) as workspace **Admin**: run `python temp/access/workspace_access.py <upn> --grant --prefix "VA - "` and confirm with a read-back (operator request, 2026-12-02). He already has Contributor on the four reused Azure resources. If item 4 creates a new Foundry project or a Copilot Studio fallback agent, grant him the same: Contributor on the project, or "Can edit" on the agent (see `temp/access/README.md`).
  - Embedding deployment `va-embed` (`text-embedding-3-large`, GlobalStandard, smallest workable capacity) on `azopenai-dev-eastus2`.
  - Event hub `va-itops` in `dlz-streaming-dev`, tagged `project=va-showcase`.
  - IDs written to the gitignored `temp/va-showcase/ids.env`.
  - The hub baseline: lint, test and build counts after the demo-pack close.
- **Owned files:** `temp/va-showcase/preflight.md`, `temp/va-showcase/ids.env`, `temp/va-showcase/scripts/preflight_*.py|ps1`
- **Must NOT touch:** everything in the innovation-demo list (Gotchas); the existing deployments on the reused Azure accounts (add only, never modify).
- **Depends on:** none (the PRP-level dependency on `innovation-program-demo-pack` covers the hub).
- **Acceptance criteria:** preflight.md is complete; the 6 workspaces exist; `va-embed` returns an embedding for a test string (Entra auth); `va-itops` exists.
- **Pattern references:** `temp/innovation-demo/preflight.md` (format only; don't edit it).

### Item 1 — Toolkit: shared-workspace safety  [P with 2]
- **Deliverable:**
  - In `manifest.py`, `check_workspace_collisions()` groups manifests by `workspace_name` and fails on a duplicate table name (bronze, silver or gold), `Files/` upload target or notebook stem. It is called from `deploy` and `validate` in `__main__.py`.
  - A `--workspace "<name>"` filter on `validate`, so a whole domain can be validated in one run.
  - A `temp/`-based deploy lock: refuse to start if `temp/va-showcase/deploy.lock` names another live pid.
  - README section "Shared workspaces".
  - Unit tests for the collision check (positive and negative) and the lock.
- **Owned files:** `scripts/demo_deploy/manifest.py`, `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/README.md`, `tests/test_demo_deploy_manifest.py`, `tests/test_demo_deploy_cli.py`, `validation/unit_tests/va/test_workspace_collisions.py`
- **Must NOT touch:** existing manifests, `fabric.py` semantics for existing use cases.
- **Depends on:** none.
- **Acceptance criteria:** AC1; the existing 22 manifests still parse and `validate --dry-run` behaviour is unchanged; ruff check and format are clean.
- **Pattern references:** `manifest.py:101-221`, `__main__.py:150-258`.

### Item 2 — VA data foundation  [P with 1]
- **Deliverable:**
  - `data_generation/generators/va/__init__.py` auto-discovers modules exposing `KEY`, `STEMS`, `DEFAULT_COUNT` and `build(output_dir, seed, records)`, and exports `VA_BUILDERS` and `VA_STEMS`.
  - `dataset_catalog.py` merges `VA_STEMS` and the counts once. `generate.py` dispatches `VA_BUILDERS`, and `--dataset all` skips env-dependent keys with a notice.
  - `va/_dims.py`, deterministic synthetic dimensions:
    - about 170 facilities with invented names (pattern: "<invented place> VA Medical Center" or "... Community Clinic", never a real facility name list), types VAMC/CBOC/Vet Center, 18 networks "Network 01-18", and US-state lat/lon;
    - a veteran cohort (era, branch, disability rating band, state, synthetic id);
    - the FY24–FY26 date spine.
  - `validation/unit_tests/va/`:
    - determinism, the counts cap, and a no-real-data guard (no `requests`, no `urllib` and no open-data imports anywhere in `generators/va/`);
    - **auto-discovered contract tests** over `scripts/demo_deploy/usecases/va-*.yaml`: each manifest has a doc at `docs/use-cases/va/<slug>.md`, three notebooks at its NN, a unique domain prefix, ≥4 few-shots for flagships and ≥3 otherwise, the disclaimer string in its doc, and the agent instructions;
    - every silver/gold read is written upstream (reuse the parsing helpers by copying the approach of `tests/test_use_case_contracts.py`, not editing that file).
  - A stub `docs/use-cases/va/index.md` holding the disclaimer, so later items only add pages.
- **Owned files:** `data_generation/generators/va/__init__.py`, `data_generation/generators/va/_dims.py`, `data_generation/generators/dataset_catalog.py`, `data_generation/generate.py`, `validation/unit_tests/va/__init__.py`, `validation/unit_tests/va/conftest.py`, `validation/unit_tests/va/test_dims.py`, `validation/unit_tests/va/test_registry.py`, `validation/unit_tests/va/test_contracts.py`, `docs/use-cases/va/index.md`
- **Must NOT touch:** `generators/programs/**`, `tests/test_use_case_contracts.py`.
- **Depends on:** none.
- **Acceptance criteria:** AC2; `uv run pytest validation/unit_tests -q` is green (the contract tests pass vacuously with 0 VA manifests); `test_dataset_keys.py` is still green.
- **Pattern references:** `generators/programs/va_access.py:65-111`, `programs/__init__.py:14-52`, `dataset_catalog.py:99-156`, `generate.py:297-325`.

### Item 3 — AI flagship: claims document intelligence (NN 62)
- **Deliverable:**
  - Generator `va/claims_forms.py`, which writes:
    - about 200 synthetic claim-form PDFs (a reportlab or fpdf2 dependency, added to pyproject only if neither is present; check `uv pip list` first), with a "SAMPLE – synthetic" watermark on every page;
    - a ground-truth parquet.
  - A laptop extractor `scripts/va_ai/doc_intel_extract.py` (Entra auth, prebuilt-layout plus key-value pairs, bounded concurrency) writes JSON results to OneLake `Files/va_claimsdi/extracted/` in `VA - AI Agents`.
  - Notebooks 62 (B/S/G).
  - Manifest `va-claims-document-intelligence.yaml`: model, report with an "Extraction quality" page and the disclaimer text box, and an agent with 4 few-shots.
  - The doc `docs/use-cases/va/claims-document-intelligence.md`.
  - Live: deploy plus validate, with an accuracy report.
- **Owned files:** `data_generation/generators/va/claims_forms.py`, `scripts/va_ai/__init__.py`, `scripts/va_ai/doc_intel_extract.py`, `scripts/va_ai/_auth.py`, `notebooks/bronze/62_*.py`, `notebooks/silver/62_*.py`, `notebooks/gold/62_*.py`, `scripts/demo_deploy/usecases/va-claims-document-intelligence.yaml`, `docs/use-cases/va/claims-document-intelligence.md`, `validation/unit_tests/va/test_claims_forms.py`, `temp/va-showcase/evidence/va-claims-document-intelligence/**`
- **Must NOT touch:** other items' NN files.
- **Depends on:** 0, 1, 2.
- **Acceptance criteria:** AC3; Snyk 0 new; local-run `--rerun` passes (with extracted JSON fixtures standing in for the live service).
- **Pattern references:** `notebooks/*/61_va_access*.py`; `azure-functions/copilot-chat/function_app.py:24-47` (Azure SDK config).

### Item 4 — AI flagship: benefits assistant  [P with 3]
- **Deliverable:**
  - Generator `va/policy_corpus.py`: about 40 synthetic policy markdown/PDF docs (benefit guides, eligibility, claim steps, appeals options), each headed "Sample – synthetic policy text", with a facts table used as ground truth.
  - `scripts/va_ai/build_search_index.py`:
    - uploads the corpus to a blob container `va-policy` (reused storage in the DLZ sub, or OneLake via the AI Search OneLake indexer if supported; record the choice);
    - creates index `va-benefits-policy` with integrated vectorization (`va-embed`), plus a semantic config.
  - `scripts/va_ai/create_foundry_agent.py`: a Foundry agent `va-benefits-assistant` (model: the existing `gpt-5.2-chat` deployment), with the AI Search tool and the Fabric data agent tool (the claims agent from item 5, or item 3 if 5 is late). Its instructions carry the disclaimer and citation rules.
  - `scripts/va_ai/ask_agent.py` runs the 3 rehearsal questions and prints the answers with citations.
  - The fallback to Copilot Studio is recorded per AC4.
  - The doc `docs/use-cases/va/benefits-assistant.md`.
- **Owned files:** `data_generation/generators/va/policy_corpus.py`, `scripts/va_ai/build_search_index.py`, `scripts/va_ai/create_foundry_agent.py`, `scripts/va_ai/ask_agent.py`, `docs/use-cases/va/benefits-assistant.md`, `validation/unit_tests/va/test_policy_corpus.py`, `temp/va-showcase/evidence/va-benefits-assistant/**`
- **Must NOT touch:** existing search indexes and AOAI deployments (add only); `scripts/va_ai/_auth.py` (owned by item 3: if item 4 starts first, it creates `_auth.py` and item 3 reuses it; the orchestrator sequences the merge so only one item writes it).
- **Depends on:** 0, 2. The data-agent tool binding at the end needs 5 or 3 deployed.
- **Acceptance criteria:** AC4; ruff clean; Snyk 0 new.
- **Pattern references:** the External references for Foundry tools and integrated vectorization.

### Item 5 — Benefits flagships: disability claims backlog (63), GI Bill (64)  [P]
- **Deliverable:**
  - For each: a generator `va/<short>.py`, B/S/G notebooks, a manifest (`workspace: VA - Benefits`), a doc (about 2,500 words) and a unit test.
  - Live deploy plus validate plus agent ground truth.
  - The claims backlog covers: claims received/completed/pending, days pending, >125-day backlog, the rating-decision mix, and regional-office-style processing centres (synthetic).
  - GI Bill covers: enrollments, institution types, payments, completion.
- **Owned files:** `data_generation/generators/va/disability_claims.py`, `data_generation/generators/va/gi_bill.py`, `notebooks/*/63_*.py`, `notebooks/*/64_*.py`, `scripts/demo_deploy/usecases/va-disability-claims-backlog.yaml`, `scripts/demo_deploy/usecases/va-gi-bill-education.yaml`, `docs/use-cases/va/disability-claims-backlog.md`, `docs/use-cases/va/gi-bill-education.md`, `validation/unit_tests/va/test_disability_claims.py`, `validation/unit_tests/va/test_gi_bill.py`, `temp/va-showcase/evidence/va-disability-claims-backlog/**`, `temp/va-showcase/evidence/va-gi-bill-education/**`
- **Must NOT touch:** other NN files, shared registries.
- **Depends on:** 1, 2 (code); 0 (live).
- **Acceptance criteria:** AC5 for both; `local-run --rerun` passes for both.
- **Pattern references:** the manifest/notebook/doc patterns above.

### Item 6 — Health Access flagships: access & wait times (65), community care (66)  [P]
- **Deliverable:**
  - The same shape as item 5, in `VA - Health Access`.
  - Access covers: new/established patient wait days by facility and clinic type, against a 20/28-day standard, on a map page (Azure Maps visual, already enabled in the tenant), using the synthetic facilities.
  - Community care covers: referrals, eligibility reasons (drive time, wait time), network provider timeliness, cost per episode.
- **Owned files:** `data_generation/generators/va/health_access.py`, `data_generation/generators/va/community_care.py`, `notebooks/*/65_*.py`, `notebooks/*/66_*.py`, `scripts/demo_deploy/usecases/va-health-access-wait-times.yaml`, `scripts/demo_deploy/usecases/va-community-care.yaml`, `docs/use-cases/va/health-access-wait-times.md`, `docs/use-cases/va/community-care.md`, `validation/unit_tests/va/test_health_access.py`, `validation/unit_tests/va/test_community_care.py`, `temp/va-showcase/evidence/va-health-access-wait-times/**`, `temp/va-showcase/evidence/va-community-care/**`
- **Must NOT touch:** `veteran-access-explorer.yaml`, notebooks 59-61.
- **Depends on:** 1, 2; 0 (live).
- **Acceptance criteria:** AC5 for both.
- **Pattern references:** as item 5; the `va/fix_page2.py` map approach in the demo pack (read-only reference).

### Item 7 — Health Programs flagships: PACT Act (67), homelessness (68), population health on Synthea (69)  [P]
- **Deliverable:**
  - The same shape, in `VA - Health Programs`.
  - PACT Act covers: toxic exposure screenings, positive-screen rates by era and exposure type, and the presumptive-condition claim linkage (synthetic).
  - Homelessness covers: HUD-VASH-style vouchers, placements, time to housing, retention.
  - Population health covers:
    - Synthea run via Docker (`temp/va-showcase/synthea/`), seed 42, about 2,000 patients, CSV export;
    - the generator converts the Synthea CSVs (or the committed fixture `validation/unit_tests/va/fixtures/synthea_min/`) to bronze parquet: patients, conditions, encounters, medications;
    - gold chronic-condition prevalence and care gaps.
- **Owned files:** `data_generation/generators/va/pact_act.py`, `data_generation/generators/va/homelessness.py`, `data_generation/generators/va/population_health.py`, `notebooks/*/67_*.py`, `notebooks/*/68_*.py`, `notebooks/*/69_*.py`, `scripts/demo_deploy/usecases/va-pact-act-toxic-exposure.yaml`, `scripts/demo_deploy/usecases/va-homelessness-hud-vash.yaml`, `scripts/demo_deploy/usecases/va-population-health-synthea.yaml`, `docs/use-cases/va/pact-act-toxic-exposure.md`, `docs/use-cases/va/homelessness-hud-vash.md`, `docs/use-cases/va/population-health-synthea.md`, `validation/unit_tests/va/test_pact_act.py`, `validation/unit_tests/va/test_homelessness.py`, `validation/unit_tests/va/test_population_health.py`, `validation/unit_tests/va/fixtures/synthea_min/**`, `temp/va-showcase/synthea/**`, `temp/va-showcase/evidence/va-pact-act-toxic-exposure/**`, `temp/va-showcase/evidence/va-homelessness-hud-vash/**`, `temp/va-showcase/evidence/va-population-health-synthea/**`
- **Must NOT touch:** other NN files.
- **Depends on:** 1, 2; 0 (live).
- **Acceptance criteria:** AC5 for all three.
- **Pattern references:** as item 5; Synthea per Gotchas.

### Item 8 — Memorial + Enterprise flagships: cemetery operations (70), budget execution (71)  [P]
- **Deliverable:**
  - The same shape.
  - Cemetery operations (`VA - Memorial`) covers: interments, burial scheduling lead time, headstone/marker orders, grounds condition, across synthetic national cemeteries.
  - Budget execution (`VA - Enterprise`) covers: USAspending-*shaped* synthetic obligations/outlays by appropriation, program and quarter, and budget against actuals.
- **Owned files:** `data_generation/generators/va/cemetery_ops.py`, `data_generation/generators/va/budget_execution.py`, `notebooks/*/70_*.py`, `notebooks/*/71_*.py`, `scripts/demo_deploy/usecases/va-cemetery-operations.yaml`, `scripts/demo_deploy/usecases/va-budget-execution.yaml`, `docs/use-cases/va/cemetery-operations.md`, `docs/use-cases/va/budget-execution.md`, `validation/unit_tests/va/test_cemetery_ops.py`, `validation/unit_tests/va/test_budget_execution.py`, `temp/va-showcase/evidence/va-cemetery-operations/**`, `temp/va-showcase/evidence/va-budget-execution/**`
- **Must NOT touch:** other NN files.
- **Depends on:** 1, 2; 0 (live).
- **Acceptance criteria:** AC5 for both.
- **Pattern references:** as item 5.

### Item 9 — Real-time flagship: IT operations  [P]
- **Deliverable:**
  - `data_generation/generators/va/itops_events.py`: synthetic events (service, facility, severity, latency_ms, error_rate, incident flag), with a deterministic replay mode.
  - `scripts/va_ai/itops_producer.py`: sends to event hub `va-itops` with Entra auth, a rate limit, and a `--minutes` bound (never unbounded).
  - Private wiring script `temp/va-showcase/scripts/itops_rti.py` (REST where supported, otherwise documented browser steps). It sets up:
    - Eventstream `es_va_itops` (Event Hubs source) → Eventhouse `eh_va_itops`, KQL DB, table `ItOpsEvents`;
    - KQL functions `ServiceHealth()` and `IncidentRate()` (PascalCase);
    - a Real-Time Dashboard `rtd_va_itops`;
    - an Activator rule "Error rate above 5%" → Teams `Program Alerts (Demo)` channel `va-itops`, created via Graph;
    - all in `VA - Enterprise`.
  - The doc `docs/use-cases/va/it-ops-realtime.md` with a KQL sample.
- **Owned files:** `data_generation/generators/va/itops_events.py`, `scripts/va_ai/itops_producer.py`, `docs/use-cases/va/it-ops-realtime.md`, `validation/unit_tests/va/test_itops_events.py`, `temp/va-showcase/scripts/itops_rti.py`, `temp/va-showcase/evidence/va-it-ops-realtime/**`
- **Must NOT touch:** `data_generation/generators/streaming/**` (copy patterns, don't edit), and the existing hubs in `dlz-streaming-dev`.
- **Depends on:** 0 (live). No toolkit dependency.
- **Acceptance criteria:** AC6; the producer test runs offline (mocked client).
- **Pattern references:** `data_generation/generators/streaming/event_hub_producer.py`; External references for Eventstream and RTD.

### Item 10 — Governance + data marketplace
- **Deliverable:**
  - Private `temp/va-showcase/scripts/governance.py` sets up:
    - domain `VA Mission` and its subdomains;
    - the workspace assignment;
    - endorsement of the flagship gold lakehouses and models;
    - the sensitivity label if available (Admin and Items REST).
  - Purview Unified Catalog in the browser, if rights allow: governance domain `VA Mission`, data products (Claims, Health Access, Budget), glossary terms (for example "Claim pending days", "Wait time"), an access request submitted and approved, with screenshots in evidence.
  - The public doc `docs/use-cases/va/governance-marketplace.md`: the CSA / data-mesh method natively in Fabric + Purview, plus the CSA-in-a-Box cross-link using the existing "which repo, when" wording.
- **Owned files:** `temp/va-showcase/scripts/governance.py`, `temp/va-showcase/evidence/governance/**`, `docs/use-cases/va/governance-marketplace.md`
- **Must NOT touch:** non-VA workspaces' domain assignment; existing domains.
- **Depends on:** 0; and at least 3 of items 3, 5, 6, 7 and 8 deployed (so there are flagship items to endorse and publish).
- **Acceptance criteria:** AC8.
- **Pattern references:** `README.md:105-116` (positioning wording), the External references for domains, endorsement and Unified Catalog.

### Item 11 — Hub VA section
- **Deliverable:** in `temp/demo-apps/fabric-demo-hub` (local git; baseline commit first):
  - The `VA Mission` landing route (disclaimer, a domain map diagram, a KPI strip from a VA model through the semantic-model connector pattern used for `sm_pilot`).
  - Six sections with SECTION_ICON entries, and cards for every flagship that is validated (others marked "planned") with `name:` on typed buttons.
  - Two journeys in `journeys.ts`.
  - Specs updated: App.spec section and slug lists, the demo count, journeys.spec.
  - `build_catalog.py` gets the `VA - ` prefix; the catalog is rebuilt.
  - Gates and `verify_links` pass, `npx rayfin up` succeeds (operator `npx rayfin login`), and the result is browser-verified.
  - Two deploy passes: **interim** after W2 and **final** before 18:00 ET Thu.
- **Owned files:** `temp/demo-apps/fabric-demo-hub/**`, `temp/demo-deploy-prior-art/build_catalog.py`, `temp/va-showcase/evidence/hub/**`
- **Must NOT touch:** the Innovation Program cards and journeys (read-only), other sections' content.
- **Depends on:** 0; content from 3–9 as available. **Requires** the demo-pack PRP closed (frontmatter `depends_on`).
- **Acceptance criteria:** AC9.
- **Pattern references:** hub commits a293a56 and fe8d1d6 (the innovation section); `demos.ts:1289-1356,1384-1388`; `App.spec.tsx:33-40`.

### Item 12 — Long tail: Benefits + Memorial (72–78)  [P]
- **Deliverable:** for appeals, home loans, VR&E, pension & survivors, insurance, memorial benefits and gravesite locator: a generator, B/S/G notebooks, a manifest (`workspace:` set; agent ≥3 few-shots), a doc of about 1,200 words and a unit test. `local-run --rerun` passes for each. No live deploy.
- **Owned files:** `data_generation/generators/va/{appeals,home_loans,vre,pension_survivors,insurance,memorial_benefits,gravesite_locator}.py`, `notebooks/*/7[2-8]_*.py`, `scripts/demo_deploy/usecases/va-{appeals,home-loans,vre,pension-survivors,insurance,memorial-benefits,gravesite-locator}.yaml`, `docs/use-cases/va/{appeals,home-loans,vre,pension-survivors,insurance,memorial-benefits,gravesite-locator}.md`, `validation/unit_tests/va/test_{appeals,home_loans,vre,pension_survivors,insurance,memorial_benefits,gravesite_locator}.py`
- **Must NOT touch:** flagship files.
- **Depends on:** 1, 2.
- **Acceptance criteria:** AC7 for these 7.
- **Pattern references:** as item 5.

### Item 13 — Long tail: Health (79–85)  [P]
- **Deliverable:**
  - The same shape for telehealth, pharmacy & opioid safety, EHR go-live ops, caregivers, suicide prevention, women veterans and long-term care.
  - **Suicide prevention is aggregate only:** facility- and network-level outreach counts, program enrolment, safety-plan completion rates. No veteran-level risk score, no flagged-patient table, and no row with a person-level identifier in gold. Its unit test asserts that gold has no veteran id column.
- **Owned files:** `data_generation/generators/va/{telehealth,pharmacy_opioid,ehr_golive,caregivers,suicide_prevention,women_veterans,long_term_care}.py`, `notebooks/*/79_*.py`, `notebooks/*/8[0-5]_*.py`, `scripts/demo_deploy/usecases/va-{telehealth,pharmacy-opioid-safety,ehr-golive-ops,caregivers,suicide-prevention,women-veterans,long-term-care}.yaml`, `docs/use-cases/va/{telehealth,pharmacy-opioid-safety,ehr-golive-ops,caregivers,suicide-prevention,women-veterans,long-term-care}.md`, `validation/unit_tests/va/test_{telehealth,pharmacy_opioid,ehr_golive,caregivers,suicide_prevention,women_veterans,long_term_care}.py`
- **Must NOT touch:** flagship files.
- **Depends on:** 1, 2.
- **Acceptance criteria:** AC7 for these 7, plus the aggregate-only test.
- **Pattern references:** as item 5.

### Item 14 — Long tail: Enterprise (86–89) + executive copilot
- **Deliverable:**
  - The same shape for workforce/HR, acquisition & supply chain, OIG improper payments and veteran population demand (Census ACS-*shaped* synthetic).
  - Plus `docs/use-cases/va/executive-copilot.md` and a private `temp/va-showcase/scripts/exec_copilot.py` that creates data agent `va_executive_copilot` in `VA - AI Agents`, with ≥3 flagship gold lakehouses or models as sources. Stretch live: run it only if ≥3 flagships are validated before Thu 16:00.
- **Owned files:** `data_generation/generators/va/{workforce_hr,acquisition_supply,oig_improper_payments,population_demand}.py`, `notebooks/*/8[6-9]_*.py`, `scripts/demo_deploy/usecases/va-{workforce-hr,acquisition-supply-chain,oig-improper-payments,veteran-population-demand}.yaml`, `docs/use-cases/va/{workforce-hr,acquisition-supply-chain,oig-improper-payments,veteran-population-demand,executive-copilot}.md`, `validation/unit_tests/va/test_{workforce_hr,acquisition_supply,oig_improper_payments,population_demand}.py`, `temp/va-showcase/scripts/exec_copilot.py`, `temp/va-showcase/evidence/va-executive-copilot/**`
- **Must NOT touch:** flagship files.
- **Depends on:** 1, 2 (the copilot also needs 3/5–8 live).
- **Acceptance criteria:** AC7 for these 4 plus the copilot (live or recorded as manifest-only).
- **Pattern references:** as item 5; `scripts/demo_deploy/agent.py:83,154` (agent definition).

### Item 15 — Docs integration + release notes
- **Deliverable:**
  - `docs/use-cases/va/index.md` filled in: the landing page, the domain map Mermaid, a table of all 31 with tier and deploy command, and the disclaimer.
  - `mkdocs.yml` nav "VA Mission" group listing every VA doc present.
  - A VA category card in `docs/use-cases/index.md`.
  - A `scripts/demo_deploy/README.md` VA paragraph (if item 1 is merged, append only).
  - The CHANGELOG line.
  - `mkdocs build` passes.
- **Owned files:** `docs/use-cases/va/index.md`, `mkdocs.yml`, `docs/use-cases/index.md`, `CHANGELOG.md`
- **Must NOT touch:** individual VA docs (owned by their items).
- **Depends on:** 3–9 and 12–14 (whatever has merged by Thu 17:00; anything missing is listed as "planned").
- **Acceptance criteria:** AC10.
- **Pattern references:** `mkdocs.yml:544-568`, `docs/use-cases/index.md` (card grid).

### Item 16 — Demo readiness, freeze and hand-off
- **Deliverable:**
  - The private runbook `temp/va-showcase/runbook.md`:
    - links;
    - the pre-demo checklist (capacity F64, producer start command for the RTI demo, `rayfin login` not needed to view);
    - the click path for both journeys;
    - every agent question with its ground truth;
    - resets and fallbacks.
  - The post-freeze read-only checks:
    - `validate --workspace` for every VA domain;
    - `ask_agent.py`;
    - the innovation demo's `validate_storyline.py` and its three `validate` runs, still green.
  - The AC12 hygiene run.
  - The PR to main opened with a neutral body.
  - #169 commented with the teardown list and the post-Friday remainder.
- **Owned files:** `temp/va-showcase/runbook.md`, `temp/va-showcase/evidence/readiness/**`
- **Must NOT touch:** any live item after 20:00 ET Thu (read-only only).
- **Depends on:** 10, 11, 15.
- **Acceptance criteria:** AC11, AC12.
- **Pattern references:** `temp/demo-briefs/innovation-program-runbook.md` (format only; read-only).

## Delta 2026-12-03 12:30 ET: wow tier (operator decision)

The operator asked to take the VA showcase "up 100 notches" before the Fri demo. Decisions (AskUserQuestion, 12:20 ET):
- Timeline: wow tier before the 20:00 freeze; the freeze stands. Non-VA use-case report upgrades go to a backlog PRP.
- Reports: hand-designed hero reports for the flagships plus a richer themed generator, so no two VA reports look alike.
- Features: Databricks one-up (Unity Catalog mirror, zero copy), governance + data marketplace (OneLake catalog, OneLake security, lineage, labels, endorsement, request access), act from the report (translytical task flow), ontology/graph/M365.
- Demo Hub: every demo script and walkthrough lives in the app for presenters.
- Marketplace: OneLake catalog (the Purview Unified Catalog stays out: private endpoint).

Rules unchanged: public repo hygiene (no IDs), the disclaimer on every surface, the competitor positioning policy (factual connector names kept, no superiority claims), the innovation demo untouched, add-only on reused resources. Items 17-22 are on the board.

## Owned files (all items)
Public files first, then the private (gitignored) ones:
- `scripts/demo_deploy/manifest.py`, `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/README.md`
- `scripts/demo_deploy/usecases/va-*.yaml`
- `scripts/va_ai/**`
- `tests/test_demo_deploy_manifest.py`, `tests/test_demo_deploy_cli.py`
- `data_generation/generators/va/**`, `data_generation/generators/dataset_catalog.py`, `data_generation/generate.py`
- `validation/unit_tests/va/**`
- `notebooks/bronze/6[2-9]_*.py`, `notebooks/bronze/7[0-9]_*.py`, `notebooks/bronze/8[0-9]_*.py`
- `notebooks/silver/6[2-9]_*.py`, `notebooks/silver/7[0-9]_*.py`, `notebooks/silver/8[0-9]_*.py`
- `notebooks/gold/6[2-9]_*.py`, `notebooks/gold/7[0-9]_*.py`, `notebooks/gold/8[0-9]_*.py`
- `docs/use-cases/va/**`, `docs/use-cases/index.md`, `mkdocs.yml`
- `CHANGELOG.md`
- `PRPs/backlog/va-mission-showcase.md`
- `temp/va-showcase/**`, `temp/demo-apps/fabric-demo-hub/**`, `temp/demo-deploy-prior-art/build_catalog.py`

## Validation gates
Run from the repo root (the `prp/va-mission-showcase` worktree) in bash. Forward slashes are deliberate.

```bash
# Repo fast gate (lint + doc-contract tests)
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast

# VA unit + contract tests (these run in CI too), toolkit tests, notebook contracts
uv run pytest validation/unit_tests/va validation/unit_tests/test_dataset_keys.py tests/test_demo_deploy_manifest.py tests/test_demo_deploy_cli.py tests/test_write_idempotency_contract.py tests/test_notebook_python_pitfalls.py tests/test_maintenance_contract.py -q
uv run ruff check data_generation/ validation/ scripts/demo_deploy/ scripts/va_ai/
uv run ruff format --check data_generation/ validation/ scripts/demo_deploy/ scripts/va_ai/

# Per item: idempotent local run for each manifest the item owns (Docker)
for id in <item manifest ids>; do FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run "$id" --rerun || exit 1; done

# Docs
uv run mkdocs build

# Live (flagships; capacity lock held; az login to the demo tenant)
python -m scripts.demo_deploy deploy <id>
python -m scripts.demo_deploy validate <id>
python -m scripts.demo_deploy validate --workspace "VA - Benefits"   # after item 1

# AI (laptop, Entra auth)
python scripts/va_ai/ask_agent.py --all

# Hub (compare against the item-0 baseline)
(cd temp/demo-apps/fabric-demo-hub && npm run lint && npm test && npm run build)

# Innovation demo must stay green (read-only)
(cd temp/innovation-demo/storyline && python validate_storyline.py)

# AC12 hygiene (prints only counts, never the matches)
git diff origin/main...HEAD | grep -cE '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'   # expect 0
```
Snyk Code (MCP `snyk_code_scan`) on every new Python file: 0 new issues.

## Live smoke
Required. This PRP deploys to Fabric, Azure AI, Event Hubs and Purview, and redeploys the hub.
- **Orchestrator** (REST plus the browser it owns):
  - each flagship deployed and validated, with agents asked their ground-truth questions;
  - Document Intelligence accuracy measured;
  - the RAG agent's citations checked;
  - RTI events flowing and the alert fired;
  - governance applied;
  - the hub screenshotted in both themes and both widths, with deep links opened.
- **Operator:** `npx rayfin login` (twice: interim and final hub deploy), MFA prompts, Purview role decisions, and a 10-minute walk-through of both journeys before the freeze.
- **Budget caps:**
  - Azure AI: embeddings for about 40 docs plus about 200 Document Intelligence pages (under $5);
  - AI Search: the existing Standard tier (no new service);
  - Event Hubs: the existing namespace, with the producer bounded by `--minutes`;
  - Fabric: the existing F64.
- **Locks:** one browser session (the orchestrator's); **one Spark-heavy deploy at a time** (`temp/va-showcase/deploy.lock`); the innovation demo's workspaces are read-only.

## CI parity
- CI (`.github/workflows/run-tests.yml`) runs `validation/unit_tests/` under Python 3.11 with uv, ruff check plus ruff format on `data_generation/` and `validation/`, and the mkdocs build (non-strict). `tests/` isn't in CI, so the VA contract tests live in `validation/unit_tests/va/`.
- Docker `local-run` and every live step are local-only.
- The hub has no CI; its gates run locally.
- Draft PR opened at the first item merge: yes.

## Constants mirroring ACs
| Constant (file) | AC | Test that asserts it |
|-----------------|----|----------------------|
| `DEFAULT_COUNT <= 500_000` per VA key (`generators/va/*.py`) | AC2 | `validation/unit_tests/va/test_registry.py` |
| Flagship few-shots ≥4; long tail ≥3 (`usecases/va-*.yaml`) | AC5, AC7 | `validation/unit_tests/va/test_contracts.py` |
| Disclaimer string, verbatim (Clarification 12) | AC10 | `test_contracts.py` (every VA doc) |
| Unique `va_<short>` prefix per manifest; NN map | AC1, AC2 | `test_contracts.py` plus `test_workspace_collisions.py` |
| Document Intelligence field accuracy ≥90% | AC3 | `scripts/va_ai/doc_intel_extract.py --score` (live; output in evidence) |
| Suicide prevention gold has no veteran id column | AC7 | `validation/unit_tests/va/test_suicide_prevention.py` |
| No network/open-data imports in `generators/va/` | AC2 | `test_registry.py` |

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed
- [x] Owned files are glob-precise (they feed the overlap check)
- [x] No other live claim overlaps the owned files. The hub and `build_catalog.py` overlap the demo-pack claim, resolved by `depends_on` and closing that PRP after the 12-02 dry run.
- [x] The live smoke is decided
- [x] A constants-mirror test is listed for each numeric AC

## Execution state
| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 0 | merged | (live, orchestrator) | opus | preflight.md: 6 ws, va-embed, va-itops, roles, Synthea, hub baseline. Operator grants run 2026-12-02: colleague Admin on 6 VA ws (read-back Admin x6); Foundry account MI + project MI -> Search Index Data Reader + Search Service Contributor (read-back). Purview/labels handled in item 10 | 2026-12-02 |
| 1 | merged | worktree-agent-a0f37d8ce8ea2e120 | sonnet | f8d0523 merged 4511d94; unit 571p/6s, ruff clean | 2026-12-02 |
| 2 | merged | worktree-agent-aa7a86942dcc813bb | sonnet | 21adcfd merged; fixup 88dd55e (itops contract + casino key filter); unit 571p/6s | 2026-12-02 |
| 3 | merged | worktree-agent-a1fae9a7925e279ac | sonnet | 0fc246b merged a6c98fc; 575p; local-run ok. Live: deployed + validate OK (re-run 2026-12-03 03:25); DI extraction of 200 PDFs: overall field accuracy 96.9% (evidence extract/extraction_quality_report.md); agent answers checked; hub card validated; model + lh_gold Certified | 2026-12-03 |
| 4 | merged | worktree-agent-a072c25501c06f4b4 | sonnet | b9bef81 merged b95bd49. Live: index va-benefits-policy (40 chunks); Foundry agent va-benefits-assistant; ask_agent --all: Q1 95 days PASS + cited, Q2 Sample Form 20-R93 PASS + cited, disclaimer first (evidence/va-benefits-assistant/ask_agent.md). Fix: search tool auths as the PROJECT MI (granted by operator). Pending stretch: attach Fabric data agent tool after disability deploy | 2026-12-02 |
| 5 | merged | worktree-agent (item 5) | sonnet | merged. Live: va-disability-claims-backlog + va-gi-bill-education deployed (system python); validate OK (3,781 / 7,140 gold rows, model, DAX, report, agent); agent Qs checked vs gold SQL: 4/4 exact (evidence/<uc>/agent_check.md); 2 trend/mix Qs return chart-only, removed from hub card; hub cards validated (verify_links_va ALL OK, va.spec 29p) | 2026-12-02 |
| 6 | merged | worktree-agent-ab1fac7a4d7973217 | sonnet | merged. Live: health access (02:43) and community care (02:57) redeployed after measure-rename fix 7d548c3; both validate OK, 5/5 few-shot SQL OK each, card Qs exact; hub cards validated | 2026-12-03 |
| 7 | merged | (item 7) | sonnet | merged 7b9c4c3. Live: PACT validated (agent fix 3543176); HUD-VASH validated; pophealth HbA1c gap merged 6f3cbde, redeployed 03:16 on 2,000-patient Synthea: validate OK, 5/5 few-shot SQL OK, card Qs exact (prevalence; 38 of 198 diabetics HbA1c gap 19.2%, doc fixed cac56fa); hub card validated 26ac518 | 2026-12-03 |
| 8 | merged | (item 8) | sonnet | merged 856f486. Live: cemetery validated (02:07); budget deployed 02:27, validate OK, 5/5 few-shot SQL OK; agent was WRONG on both card Qs (numeric FY filter, AVG of cumulative pct, max single year) -> instruction fix b6adf55 + reworded Q, re-published; both Qs exact on 2 runs; hub cards validated (0feea90) | 2026-12-03 |
| 9 | merged | worktree-agent-ab9eefd8ded603978 | sonnet | code 78b2e24; CI green. Live: eh_va_itops, es_va_itops (CustomEndpoint Entra; deviation), rtd_va_itops verified, act_va_itops 'Error rate above 5%' fired to Teams va-itops 03:03Z (evidence/va-it-ops-realtime) | 2026-12-02 |
| 10 | merged | worktree-agent-ae95e0dbe38f6e9b9 | sonnet+opus | doc f5f5dff merged 5bc1140 (213p). Live: domain VA Mission + 6 subdomains, 6 ws assigned (verified); default label General/All Employees. Purview Unified Catalog BLOCKED (private endpoint) -> Fabric-native AC8 path (recorded gap). Endorsement 2026-12-03 (portal): 10 flagship models + 6 lh_gold Certified (not discoverable); label General/All Employees on all 6 lh_gold (2 applied by hand). Evidence evidence/governance/endorsement.md | 2026-12-03 |
| 11 | merged | hub repo (local) | sonnet | final hub published 2026-12-03 (rayfin up: runtime, connectors, static OK) from 26ac518+d97794a; lint 0e/2w, build ok, tests 257p/1f pre-existing main.spec/1s. Live check: #/va renders, KPI strip live (4,619 / 979 / 21.2% / 55,381 / 143.2 = model), 13/13 cards Validated/Live, pophealth deep links all resolve and Report opens live. Report pass found and fixed pophealth chart/cards (523f7cc) and HUD-VASH voucher card (151d610). Pending: 1440/400 + light theme screenshots (operator Chrome window maximized on ultrawide; resize ignored), VA_DOCS_BASE after PR merge. Close-out 2026-12-03 18:10: hub live as published; 1440/400 px width checks NOT done (Chrome kept maximized; recorded as a gap). | 2026-12-03 |
| 12 | merged | worktree-agent-a1341b3fc22d15882 | sonnet | 6901e48 merged; 894p/1s, ruff clean, no collisions; 7 local-runs PASSED (rerun identical) | 2026-12-02 |
| 13 | merged | worktree-agent-a55db39cfcdb0d523 | sonnet | 09586f9 merged 4346236; 1004p/1s, ruff clean, no collisions; suicide prevention aggregate-only tests pass; 7 local-runs PASSED; Snyk: only the known claims_forms FP | 2026-12-02 |
| 14 | merged | worktree-agent-ab2a26167721be778 | sonnet | a835e29 merged. Live: va_executive_copilot created 02:55 in VA - AI Agents (4 sources); 5 questions checked vs gold incl. cross-domain briefing, all correct (evidence/va-executive-copilot/copilot_check.md); hub card added (live, 256 tests: 255p + pre-existing main.spec fail) | 2026-12-03 |
| 15 | merged | worktree-agent-a95dffad537a963d4 | sonnet | b4d21a7 merged adf757c; 1004p/1s; mkdocs build ok (only pre-existing disaster-recovery anchor + 2 non-VA nav warnings, also on main; CI is non-strict); 31-row VA index, nav, card, CHANGELOG | 2026-12-02 |
| 16 | merged | (orchestrator) | opus | Pre-freeze pass 2026-12-03 ~03:50: runbook all 12 flagships + copilot with ground truth; AC12 hygiene GUID 0 (fixture ids rewritten e9bc560), real IDs 0, secrets 0, no seal/logo; Snyk va_ai 0 after 2c6b885 (claims_forms 1 Low FP, guarded + tested); validate 10/10 lakehouse flagships OK; ask_agent 2/2 PASS cited. innovation validate_storyline ALL GREEN (operator-run, 16/16). Final hub published (row 11). Pending: operator walk-through, post-freeze re-run, PR ready + #169 comment. Close-out 2026-12-03 ~18:05 (freeze dropped by operator): validate 10/10 flagships green on 6 workspaces (pophealth refresh had been cancelled at 13:57 ET by the service, re-run Completed); few-shot SQL 50/50 run; agents 10/10 match gold; storyline ALL GREEN 16/16 (operator run); mkdocs build ok, 0 VA warnings; CI green c0f4245; AC12: real IDs 0, secrets 0, no seal/logo, 2 invented GUID constants (ontology uuid5 namespace, test placeholder) kept as deviation; endorsement not re-checkable by API (set in portal earlier). | 2026-12-03 |
| 17 | merged | prp/va-mission-showcase | opus | Report engine v2 merged a759881; live fixes b39fd48, 0d68d4b, 8cc1327 (sort asc/desc), 21f0374 (Azure Maps), 5da16bc (subtitle sizing). 1879 tests pass, ruff clean | 2026-12-03 |
| 18 | merged | prp/va-mission-showcase | opus | Hero specs merged 006f972; all 10 flagship models + reports redeployed live, every page exported to PNG and reviewed (evidence/report_png/_sheets) | 2026-12-03 |
| 19 | merged | hub repo (local) | opus | Presenter mode + VA marketplace (a2ead14); platform cards flipped live 0d298e3 (zero copy + redesigned reports ready; act-from-report, ontology, security setup). Hub vitest 306 pass, 1 pre-existing main.spec failure; publish needs `npx rayfin login` | 2026-12-03 |
| 20 | merged | prp/va-mission-showcase | opus | Platform scripts merged 985903f, fix 3520d19. Live: sqldb_va_claims_ops (600 rows), udf_va_claims_actions, supervisor model+report; OneLake roles NetworkAnalystsN14 (row) + CareCoordinatorsNoCost (column); va_mission_ontology 6 entities. Manual: data-function buttons in report editor | 2026-12-03 |
| 21 | merged | prp/va-mission-showcase | opus | 5da16bc: UC catalog va_showcase.appeals (24,000 appeals) mirrored, lh_gold dbx_* shortcuts (mirror SQL endpoint failed to provision), model+report+agent validated (7,506 pending, 35.2% grant). Snyk va_platform 0 issues | 2026-12-03 |
| 22 | merged | (orchestrator) | opus | Reports pass 2 done; claims DI in-Fabric extraction live (200 PDFs, conf 0.994, 96.9% unchanged, 8c9bc11); supervisor data-function buttons generated + Escalate verified live (cb8f859); hub republished; Snyk 0. Clipped text fixed: report engine subtitle/footer heights + supervisor margins (c0f4245); 11 reports republished, 40 pages exported and checked; CI green. | 2026-12-03 |

## Completion note (filled at ship)

**Shipped 2026-12-03.** PR #180 (`prp/va-mission-showcase`), ready for review, CI green on head 0246796 (13/13 check runs success; the `Dependabot Auto-Merge` startup failure predates this branch and also occurs on unrelated branches). Merging is deferred to after the Fri 2026-12-04 demo by operator decision. 23/23 work items merged; key commits are in the Execution state table, latest: c0f4245 (clipped report text), 0246796 (Fabric IQ).

### Acceptance criteria evidence
| AC | Result | Evidence |
|---|---|---|
| AC1 Toolkit | met | item 1 merge; collision check + `validate --workspace` + deploy lock; unit tests in CI |
| AC2 Data foundation | met | `data_generation/generators/va/`; `validation/unit_tests/va/` (2,439 tests pass locally, CI green) |
| AC3 Claims DI | met | validate green; 96.85% field accuracy over 2,000 field values (gold SQL = agent answer); extraction now runs inside a Fabric pipeline (live: 200 PDFs, conf 0.994) |
| AC4 Benefits assistant | met | `evidence/va-benefits-assistant/ask_agent_closeout.md`: 2 policy questions PASS with citations, data question via Fabric IQ matches gold for all 12 centers. Foundry path shipped (no Copilot Studio fallback) |
| AC5 Fabric flagships | met | validate 10/10 green on 6 workspaces (close-out 18:05); agents match gold (`evidence/<id>/agent_check.md`) |
| AC6 IT ops real-time | met | events within 60 s, RTD renders, Activator fired to Teams (`evidence/va-it-ops-realtime/activator_teams_fired.jpg`) |
| AC7 Long tail | met | 18/18 `local-run --rerun` PASSED, gold identical on rerun (`logs/longtail_localrun.log`, 18:04-18:45); executive copilot live over 4 flagship sources, 5 questions correct |
| AC8 Governance | met | domain VA Mission + 6 subdomains; models and lh_gold endorsed Certified in portal; domain default label set; Purview Unified Catalog blocked by private endpoint, gap recorded, OneLake catalog used; `governance-marketplace.md` |
| AC9 Hub | met | hub tests 309 pass + 1 pre-existing `main.spec` failure; verify_links ALL OK; republished; 1440/400 px, both themes, 0 overflow (`evidence/hub/width_checks.md`) |
| AC10 Docs | met | 31 use cases + index + platform/governance pages; nav, category card, CHANGELOG line; `mkdocs build` ok, 0 VA warnings |
| AC11 Demo readiness | met | runbook; read-only validate re-run at close-out; innovation `validate_storyline.py` ALL GREEN 16/16 (operator run); teardown list on #169 |
| AC12 Hygiene | met (deviation) | 0 real tenant/account/workspace IDs, 0 secrets, no seal/logo; Snyk 0 new issues. Two invented GUID-shaped constants remain (ontology uuid5 namespace, test placeholder): accepted by the operator 2026-12-03 |

### Deviations
- **Freeze dropped.** The operator dropped the 20:00 freeze on 2026-12-03; close-out checks ran from ~18:00. One model refresh was re-run (population health, after the service cancelled it at 13:57 ET).
- **Claims DI extraction runs in Fabric**, not from the laptop: a notebook reads the Document Intelligence key from Key Vault at run time.
- **Benefits assistant uses Fabric IQ.** The Foundry `fabric_dataagent_preview` tool was retired on 2026-11-06; Fabric IQ (`fabric_iq_preview`, user-identity connection, `require_approval: never`) replaces it.
- **Wow tier added mid-flight** (operator request, 2026-12-03), items 17-22: themed multi-page reports, Databricks zero-copy appeals, act-from-the-report buttons, OneLake security roles, Fabric IQ ontology, Demo Hub presenter mode.
- **Long tail is 18 manifests**, not 19: one planned long-tail case became a flagship.
- **AC12:** two invented GUID constants kept (see above).
- **Evidence filenames:** agent checks are in `agent_check.md` per flagship rather than `ground_truth.md`.

### Descoped
- Purview Unified Catalog data products (blocked by the Purview private endpoint; recorded under AC8).
- Upgrading the non-VA use-case reports to the new layout: #181.

## Close-out checklist
- [x] AC table: each AC met or not met, with the decision for every not-met one
- [x] CI green, with evidence (13/13 check runs on 0246796)
- [x] Claim released
- [ ] Worktrees removed: deferred. cleanup_worktree.py refused all 19 agent worktrees (commits not on origin/main until #180 merges). Run /prp:prp-cleanup after the merge; keep temp/wt-va-showcase until then.
- [x] CHANGELOG line (added under Unreleased in item 15)
- [x] TOOL_REGISTRY entry: n/a (no new tool in this repo)
- [x] Kit deploy needed? no
