---
hero: assets/heroes/industries.svg
hero_alt: Microsoft Fabric platform features shown on a synthetic federal benefits and health demo
type: feature
---
# Platform Showcase: Act from the Report, OneLake Security, the VA Knowledge Graph and Zero-Copy Mirroring

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The claims, centers, facilities, accounts and people in this page are invented.

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

Four short demos that show Fabric platform features on top of the VA gold data, rather than another dashboard.

| Showcase | What the audience sees | Fabric features |
|---|---|---|
| **A. Act from the report** | A claims supervisor works a list of the oldest pending disability claims in a Power BI report and escalates, reassigns or annotates a claim with a button. The report shows the change. | Translytical task flows, Fabric user data functions, SQL database in Fabric, Direct Lake |
| **B. Governed by default** | Item descriptions read like marketplace product blurbs. One analyst role sees only `Network 14`; one role sees community care data with the cost columns missing. | OneLake catalog, OneLake security (row and column level), tags |
| **C. VA knowledge graph** | One ontology ties networks, facilities, processing centers, provider networks, budget accounts and cemeteries together over the gold tables. | Fabric IQ ontology |
| **D. Databricks and Fabric, zero copy** | Appeals data engineered in Azure Databricks shows up in a Fabric report, model and data agent without being copied. | Mirrored Azure Databricks catalog, OneLake shortcuts, Direct Lake, data agents |

All scripts live in `scripts/va_platform/`. Each one is a **dry run by default**: it prints the exact REST calls and payloads and sends nothing. Only `--apply` calls Fabric. Names are resolved at run time (workspaces `VA - Benefits`, `VA - Health Access`, `VA - AI Agents` and so on, each with a lakehouse `lh_gold`); no tenant, workspace or item id is stored in the repository.

## A. Act from the report

**Story.** Ravenhaven and Maplevale are the backlog-heavy centers in the synthetic claims data, so they dominate the claims older than 125 days. The supervisor sorts the worklist, selects a claim, types a reason and presses **Escalate**. The write goes to a Fabric SQL database through a user data function, and the report shows the new status.

```mermaid
flowchart LR
    R["Power BI report<br/>worklist + buttons"] -->|"data function button"| F["User data functions<br/>escalateClaim / reassignClaim / addNote"]
    F -->|"parameterized SQL"| S[("SQL database<br/>claim_worklist, claim_actions")]
    S -->|"mirrored to OneLake"| M["Direct Lake model<br/>va-claims-supervisor_model"]
    M --> R
```

Items created in `VA - Benefits`:

| Item | Name |
|---|---|
| SQL database | `sqldb_va_claims_ops` (tables `dbo.claim_worklist`, `dbo.claim_actions`, view `dbo.v_worklist`) |
| User data functions | `udf_va_claims_actions` (connection alias `vaclaimsops`) |
| Semantic model | `va-claims-supervisor_model` (Open Claims, Over 125 Days, Escalated Today, Actions Today, and `Selected Claim` for the buttons) |
| Report | `va-claims-supervisor_report` (worklist table, four cards, bar by center, and an action panel with two input slicers and the **Escalate**, **Add note** and **Reassign** buttons) |

The worklist is about 600 synthetic claims built by `scripts/va_platform/claims_actions/seed.py` from the same processing centers, states and networks as the disability claims generator. `veteran_ref` is a synthetic token, never a name. The three functions validate every input with `UserThrownError`, use parameterized SQL only, and return friendly text because data function buttons require a string result.

### What is automated and what is manual

| Step | How |
|---|---|
| SQL database, schema, seed | API plus pyodbc (Entra token) |
| User data functions item and its SQL connection | API: the definition carries the `vaclaimsops` connected data source |
| Publish the functions | Manual check: the create API has no publish call |
| Direct Lake model and report | API, when the SQL analytics endpoint host can be resolved; otherwise the script prints the portal steps (or pass `--endpoint-host`) |
| Data function **buttons** | API: generated in the report definition by `scripts/va_platform/claims_actions/bi.py` |

The button format is not in the published report schema docs, so `bi.py` uses the shape the report editor writes (PBIR `visualContainer` 2.15): an `actionButton` whose `visualLink` has type `DataFunction`, a `byReference` pointer to the user data functions item, and one parameter entry per function argument. `claimId` is a `ValueParameter` bound to the model's `Selected Claim` measure (`SELECTEDVALUE(claim_worklist[claim_id], "")`); the text arguments are `SlicerParameter` entries that name an input slicer (`textSlicer` visual). The label and fill switch is a selector-less entry, separate from the per-state values (`default`, `disabled`). The page turns off the worklist's filtering of the cards and the bar chart, so selecting a claim does not change the totals. A button stays disabled until a claim is selected and its required text is entered.

### Demo steps

1. Open `va-claims-supervisor_report`; the worklist is sorted oldest first and the bar chart shows Ravenhaven and Maplevale far ahead.
2. Click a row older than 125 days, type a reason in **Reason or note** and press Enter, then press **Escalate**. Fabric shows "Request submitted".
3. The SQL database syncs to OneLake within about 20 seconds. Select **Refresh visuals**: the claim status reads Escalated and **Escalated Today** goes up.
4. Type a center in **Target center** and press **Reassign**, or press **Add note**.

To reset between demo runs: `python -m scripts.va_platform.deploy_claims_actions --apply --reseed --data-only` (reseeds the SQL database only). A full rerun keeps an existing report; `--rebuild-report` regenerates it, buttons included.

## B. OneLake security and catalog metadata

`scripts/va_platform/governance.py` does three things.

1. **Catalog blurbs.** It sets the description of every VA gold lakehouse, semantic model, data agent and report from the use-case manifest titles and descriptions. No numbers are invented, and items that are not deployed are skipped.
2. **OneLake security roles on one lakehouse** (`lh_gold` in `VA - Health Access`):
    - `NetworkAnalystsN14`: Read on the wait-time and facility tables, rows limited to `network_id = 'Network 14'`.
    - `CareCoordinatorsNoCost`: Read on the three community care tables with `total_episode_cost` and `cost_per_episode` hidden (a column constraint is an allow-list, so the script lists every other column).

    The data access roles API **replaces the whole role set**. The script reads the existing roles first and sends them back unchanged (including `DefaultReader`), validates the change with `dryRun=true`, and only then applies it. Roles are created with no members unless you pass `--member <upn>` (repeatable); the user is resolved with `az ad user show`, so nothing identifying is stored.
3. **Tags (optional).** It creates the tenant tags `VA showcase`, `Synthetic` and `Certified data product` and applies them to the described items. This needs a Fabric admin; any failure is reported and skipped.

If OneLake security is not yet enabled on the lakehouse, the script prints the portal step (open `lh_gold`, **Manage OneLake security**, confirm the opt-in) and skips the roles.

**Demo steps.** Open `lh_gold` > **Manage OneLake security** to show the two roles, then use **View as role** (or query the SQL analytics endpoint as a member) to show the Network 14 rows only and the missing cost columns. Show a catalog entry in the OneLake catalog to see the blurb and tags.

## C. VA knowledge graph (Fabric IQ ontology)

`scripts/va_platform/deploy_ontology.py` creates the ontology `va_mission_ontology` in `VA - AI Agents` from the definition generated by `scripts/va_platform/ontology/definition.py`.

| Entity type | Bound to (gold table) | Workspace |
|---|---|---|
| Network | `gold_va_access_network_summary` | VA - Health Access |
| Facility | `gold_va_access_facility_map` | VA - Health Access |
| ProviderNetwork | `gold_va_ccare_provider_timeliness` | VA - Health Access |
| ProcessingCenter | `gold_va_claims_center_scorecard` | VA - Benefits |
| BudgetAccount | `gold_va_budget_execution_kpis` | VA - Enterprise |
| Cemetery | `gold_va_cemetery_capacity` | VA - Memorial |

Relationships: **Facility to Network** and **ProcessingCenter to Network**, both keyed by `network_id`. **Facility to ProviderNetwork (via referrals)** is not generated: no gold table carries both `facility_id` and `provider_network`.

Bindings point at the `lh_gold` lakehouse of each source workspace. If the service rejects cross-workspace bindings the script retries with only the `VA - Health Access` bindings (or run it with `--scope health-access`). The definition uses the JSON ("old experience") ontology format because it is the documented format that REST creation still accepts; that experience retires on 2027-01-31, after which the definition should be regenerated in the TMDL format.

**Demo steps.** Open the ontology, show the six entity types and the two relationships, preview a Facility and a ProcessingCenter, then show how both link to a Network.

## D. Databricks and Fabric, zero copy

Many agencies already engineer data in Azure Databricks. This segment keeps that work where it is and adds Fabric on top of it, without copying the data.

```mermaid
flowchart LR
    D["Azure Databricks<br/>Unity Catalog va_showcase.appeals"] -->|"mirrored catalog<br/>(metadata only)"| M["mir_va_appeals_databricks"]
    M -->|"OneLake shortcuts dbx_*"| L["VA - Benefits lh_gold"]
    L --> S["Direct Lake model<br/>va-appeals-databricks_model"]
    S --> R["Report: 3 pages,<br/>Azure Map, key influencers"]
    L --> A["Data agent"]
```

1. **Databricks.** `scripts/va_platform/databricks/va_appeals.sql` builds 24,000 synthetic appeals, 36 offices and two gold tables (office scorecard, monthly decisions by docket) in Unity Catalog catalog `va_showcase`, schema `appeals`. It ends with a `GRANT EXTERNAL USE SCHEMA` to the identity on the Fabric connection.
2. **Mirror.** In `VA - Benefits`, create a **Mirrored Azure Databricks catalog** item named `mir_va_appeals_databricks` over that schema (portal step). Fabric reads the Delta files in place; nothing is copied.
3. **Shortcuts, model, report, agent.** `python -m scripts.va_platform.deploy_dbx_appeals --apply` adds OneLake shortcuts `dbx_appeals`, `dbx_appeals_offices`, `dbx_appeals_office_scorecard` and `dbx_appeals_monthly` to `lh_gold`, syncs its SQL endpoint, then publishes the Direct Lake model, the report and the data agent from `scripts/va_platform/databricks/va-appeals-databricks.yaml`.

Why the shortcuts: in the demo tenant the mirror's own SQL analytics endpoint failed to provision, so the model reads the mirrored tables through `lh_gold` instead. The data is still read in place, and putting the tables next to the other Benefits gold tables is useful in itself. If the mirror's endpoint provisions in your tenant, a model can point at it directly.

**What the audience sees.** 7,506 appeals pending and a 35.2% grant rate overall. Ravenhaven (515.8 days) and Maplevale (508.6) are the slowest offices to decide, and the hearing docket grants 42.2% against 30.6% for direct review. The report has an Azure Map of pending appeals by state and a key influencers visual on what keeps an appeal open, and the data agent answers in plain English. None of it required moving the data out of Databricks.

**Demo steps.** Show the catalog in Databricks, then the mirrored item in Fabric, then open the report and ask the agent which offices take longest.

## How to run

```bash
# 1. Dry run: prints every call, sends nothing
python -m scripts.va_platform.deploy_claims_actions
python -m scripts.va_platform.governance
python -m scripts.va_platform.deploy_ontology
python -m scripts.va_platform.deploy_dbx_appeals

# 2. Apply (needs az login; the SQL step needs pyodbc and ODBC Driver 18)
python -m scripts.va_platform.deploy_claims_actions --apply
python -m scripts.va_platform.governance --apply [--member user@example.org]
python -m scripts.va_platform.deploy_ontology --apply
python -m scripts.va_platform.deploy_dbx_appeals --apply   # after the mirror exists (section D)
```

Prerequisites: the flagship gold lakehouses and models are deployed first (see the [governance page](governance-marketplace.md)). Check the Fabric admin portal for the tenant settings that cover SQL database, user data functions, the ontology item (`Users can create Fabric items` and `Users can create ontology (preview) items`), and the policy that lets you manage OneLake data access roles. Tags need Fabric admin rights.

Tests: `PYTHONPATH=. uv run pytest validation/unit_tests/va/ -q -p no:cacheprovider`.
