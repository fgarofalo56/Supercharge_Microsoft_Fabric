---
hero: assets/heroes/industries.svg
hero_alt: Microsoft Fabric platform features shown on a synthetic federal benefits and health demo
type: feature
---
# Platform Showcase: Act from the Report, OneLake Security and the VA Knowledge Graph

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The claims, centers, facilities, accounts and people in this page are invented.

Three short demos that show Fabric platform features on top of the VA gold data, rather than another dashboard.

| Showcase | What the audience sees | Fabric features |
|---|---|---|
| **A. Act from the report** | A claims supervisor works a list of the oldest pending disability claims in a Power BI report and escalates, reassigns or annotates a claim with a button. The report shows the change. | Translytical task flows, Fabric user data functions, SQL database in Fabric, Direct Lake |
| **B. Governed by default** | Item descriptions read like marketplace product blurbs. One analyst role sees only `Network 14`; one role sees community care data with the cost columns missing. | OneLake catalog, OneLake security (row and column level), tags |
| **C. VA knowledge graph** | One ontology ties networks, facilities, processing centers, provider networks, budget accounts and cemeteries together over the gold tables. | Fabric IQ ontology |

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
| Semantic model | `va-claims-supervisor_model` (Open Claims, Over 125 Days, Escalated Today, Actions Today) |
| Report | `va-claims-supervisor_report` (worklist table, four cards, bar by center) |

The worklist is about 600 synthetic claims built by `scripts/va_platform/claims_actions/seed.py` from the same processing centers, states and networks as the disability claims generator. `veteran_ref` is a synthetic token, never a name. The three functions validate every input with `UserThrownError`, use parameterized SQL only, and return friendly text because data function buttons require a string result.

### What is automated and what is manual

| Step | How |
|---|---|
| SQL database, schema, seed | API plus pyodbc (Entra token) |
| User data functions item and its SQL connection | API: the definition carries the `vaclaimsops` connected data source |
| Publish the functions | Manual check: the create API has no publish call |
| Direct Lake model and report | API, when the SQL analytics endpoint host can be resolved; otherwise the script prints the portal steps (or pass `--endpoint-host`) |
| Data function **buttons** | Manual: the report file format for the button action is not documented, so the script prints the steps |

Button steps (also printed by the script): open the report and choose **Edit**; add Input slicers for the reason, target center and note, with their interactions with other visuals turned off; insert a Button, set **Action** to **On** and **Type** to **Data function**; with the fx button pick workspace `VA - Benefits`, item `udf_va_claims_actions` and the function; map `claimId` to a measure `SELECTEDVALUE(claim_worklist[claim_id])` and the text parameters to the slicers. In Power BI Desktop actions only run after the report is published.

### Demo steps

1. Open `va-claims-supervisor_report`; the worklist is sorted oldest first and the bar chart shows Ravenhaven and Maplevale far ahead.
2. Click a row older than 125 days, type a reason, press **Escalate**. The confirmation text from the function appears.
3. Refresh the report: **Escalated Today** goes up and the claim status reads Escalated.
4. Press **Reassign** with another center to show the second function, or **Add note**.

To reset between demo runs: `python -m scripts.va_platform.deploy_claims_actions --apply --reseed`.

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

## How to run

```bash
# 1. Dry run: prints every call, sends nothing
python -m scripts.va_platform.deploy_claims_actions
python -m scripts.va_platform.governance
python -m scripts.va_platform.deploy_ontology

# 2. Apply (needs az login; the SQL step needs pyodbc and ODBC Driver 18)
python -m scripts.va_platform.deploy_claims_actions --apply
python -m scripts.va_platform.governance --apply [--member user@example.org]
python -m scripts.va_platform.deploy_ontology --apply
```

Prerequisites: the flagship gold lakehouses and models are deployed first (see the [governance page](governance-marketplace.md)). Check the Fabric admin portal for the tenant settings that cover SQL database, user data functions, the ontology item (`Users can create Fabric items` and `Users can create ontology (preview) items`), and the policy that lets you manage OneLake data access roles. Tags need Fabric admin rights.

Tests: `PYTHONPATH=. uv run pytest validation/unit_tests/va/ -q -p no:cacheprovider`.
