---
hero: assets/heroes/healthcare.svg
hero_alt: Public health safe sharing, governed aggregate model versus over-wide model
type: feature
---
# Public Health Safe Sharing

> A fictional federal health reporting program, built twice from the same synthetic data: once as a governed, aggregate-only model that is a candidate for public sharing, and once as a deliberately over-wide model that exists to be found by scanners and policies.

!!! warning "Synthetic data. Partly executed in Fabric."
    Every person, identifier and number here is generated. The program, regions and condition groups are fictional. The dry-run commands below run **locally**. The governance commands, the two workspaces and one DLP policy were also run live on 2026-12-14 and 2026-12-15; what ran, and what it does not prove, is in [Live evidence (2026-12-14)](#live-evidence-2026-12-14). **Not executed in Fabric:** publishing anything to web, any Fabric tenant setting change, protection policies, endorsement, the portal walkthrough steps, and object-level security in a live model. Statements about what a Fabric control does come from the linked Microsoft Learn pages unless the live evidence table says otherwise.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy public-health-safe-sharing --dry-run
    python -m scripts.demo_deploy governance plan public-health-safe-sharing
    python -m scripts.demo_deploy governance scan public-health-overwide-antipattern
    ```
    **Prerequisites:** the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md) (any non-empty salt works for the dry-run and the scan), `az login` for a real deploy, and Docker for `local-run`.

    **Creates (governed):** workspace `UC - Public Health Safe Sharing`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a pipeline, a Direct Lake model over `gold_public_health_program_summary` only, a report and a Data Agent.

    **Creates (anti-pattern):** a separate workspace `UC - Public Health Over-Wide Anti-Pattern (Isolated)` with a model that also holds `gold_public_health_person`. It carries `hub: false`, so a Demo Hub profile never deploys it.

## Why two models

Microsoft Learn is explicit about the mechanism behind a public report link: a report shared with Publish to web needs no sign-in, and anyone who can open it can reach the data in the underlying model, **including columns the report does not display**. A hidden column is not a protected column. The safe design is a model that physically contains only data cleared for the audience, plus tenant controls so nothing else can be published. The pages linked under [Related](#related) explain each control; this demo gives them something concrete to look at.

| | Governed model | Over-wide anti-pattern |
|---|---|---|
| Use case id | `public-health-safe-sharing` | `public-health-overwide-antipattern` |
| Model tables | `gold_public_health_program_summary` | `gold_public_health_program_summary` and `gold_public_health_person` |
| Person-level data in the model | None | Name, SSN, birth date, email, address, payment card number |
| Person-level data in the lakehouse | Yes, restricted (see below) | Yes |
| Small cells | Counts below 11 withheld (NULL) | Same aggregate table, plus the person table that makes suppression meaningless |
| `public_shareable` | `true`: the pre-share gate runs | `false` |
| Hub profile | Eligible | `hub: false`: never deployed by `hub up` |
| Intended use | Candidate for a reviewed public release | Scanner and DLP detection practice, in an isolated workspace, owned by a person |
| Publish to web | Not done by this repo | **Never.** Not done by this repo, and must not be done by anyone |

Both models run the same generator (`public_health_reporting.py`) and the same three notebooks (`90_public_health_person`, `90_public_health_person_cleansed`, `90_public_health_program_summary`). The only difference is which gold tables the manifest binds into the semantic model, report and agent.

### The governed model

* `gold_tables` lists only `gold_public_health_program_summary`, so the semantic model physically contains no person data. There is nothing to hide, so nothing relies on hiding.
* The manifest's `governance:` block sets `public_shareable: true`, lists `silver_public_health_person` and `gold_public_health_person` as restricted tables (they exist only in the lakehouse), and names tags and a sensitivity label by display name. The label's tenant id is never committed; it comes from an untracked local file or an environment variable.
* The label and the `aggregate-only` tags describe the model, report and agent only. `lh_gold` also holds the restricted person tables, so the manifest gives it its own `lakehouse_label` (`Confidential \ Anyone (unrestricted)`, the default label for confidential data that needs no encryption) and only the central default tags.
* The generated OneLake role (`Reader`) is an allow-list over the model tables, so the restricted person tables are not readable through it. A preserved `DefaultReader` role can still grant read on them; review it in the lakehouse's OneLake security settings.
* The aggregate table is a single non-overlapping table of cells (region, program, condition group). It publishes **no totals**, so there is nothing to subtract from. The population size counts as a total too: this demo's record count is public in its manifest, which is safe only because many cells are suppressed. If a real program publishes its population and suppresses just one or two cells, those cells can be worked out by subtraction.
* Because the model uses no row-level security, the Publish to web limitation for models with row-level security does not apply to it; the model is public-shaped by content, not by a role.

### The anti-pattern

The anti-pattern model adds `gold_public_health_person`. The manifest and report text say so in plain words: it is a deliberate anti-pattern built with synthetic data, it must never be published to web, and the reason is that anyone who can reach such a model can query every column in it, shown or not. Its Data Agent instructions only allow aggregate questions and refuse person-level lookups, but those instructions are not a security control: the model still contains the rows.

## What each control does

Each control is one of **blocks**, **alerts** or **describes**. Identification is not blocking. The matrix and licensing detail live in [Preventing public data exposure](../../best-practices/security/preventing-public-data-exposure.md); this table covers what this demo touches.

| Control | Type | What it does here | Where it runs |
|---|---|---|---|
| Aggregate-only model, `gold_tables` limited to the summary | Blocks (by construction) | The model cannot return a column it does not contain | Built by `demo_deploy` |
| Small-cell suppression in the gold notebook | Blocks disclosure of small counts | Counts below 11 are NULL, with `is_suppressed` set | Gold notebook, unit-tested |
| Pre-share gate (`governance plan` and `governance scan`) | Blocks the local deploy path; alerts the operator | Runs the exposure scanner over the model the deployer would build and fails if it finds sensitive-name columns, person-level keys or hidden columns | Local, offline |
| Exposure scanner | Alerts | Reports sensitive-name matches, hidden columns and detail-grain tables per table and column | Local, offline |
| Tags, sensitivity label, description | Describes | Make the data's intended audience visible in the catalog and to other controls | `governance apply` after operator approval (run live; see [Live evidence](#live-evidence-2026-12-14)) |
| OneLake security role | Blocks lakehouse access to the restricted tables for readers of that role | Allow-list over the aggregate table | `governance apply` (run live; see [Live evidence](#live-evidence-2026-12-14)) |
| Object-level security | Blocks a column from workspace **Viewers** only | Admin, Member and Contributor bypass it; it is an internal control and **not** a Publish to web control | Model definition (see the governance tests; not used in this public model; not executed in a live model) |
| Purview DLP for Fabric and Power BI | Alerts (policy tip, alert) or restricts access, depending on the rule | Can evaluate a semantic model for sensitive info types on publish, republish and refresh | Needs Purview licensing. Not evaluated when the publish or refresh is started by a service principal, or when the model owner is one. See [Live evidence](#live-evidence-2026-12-14) for the one policy created |
| Publish to web tenant setting, embed-code review | Blocks / describes | Tenant-level; this repo reads it and never changes it | Admin only; out of scope for this demo |

## Run it

All three commands are local and make no network call. `FABRIC_POC_HASH_SALT` must be set to any non-empty value because the generator hashes with it.

```bash
# 1. What would a deploy do? (exit 0)
python -m scripts.demo_deploy deploy public-health-safe-sharing --dry-run

# 2. What governance would be applied, and does the model pass the pre-share gate? (exit 0)
python -m scripts.demo_deploy governance plan public-health-safe-sharing

# 3. Does the over-wide model get caught? (exit 1, names the planted columns)
python -m scripts.demo_deploy governance scan public-health-overwide-antipattern
```

* The governed plan lists the workspace, tags, label, restricted tables, the service-principal calls, the administrator-only label step and the portal-only steps, and the gate reads **PASS (partial: declared columns only)**. Partial means the offline gate sees only the columns the manifest names; `apply` and `deploy` re-scan the live definition before their first write.
* The anti-pattern scan fails and names `person_id` (person-level key) and the planted columns: `first_name`, `last_name`, `ssn`, `birth_date`, `email`, `street_address`, `diagnosis_group` and `payment_card_number`.
* `governance apply` and `governance restore` are the only paths that change a tenant, and need an operator-approved plan. Both were run live on 2026-12-14; see [Live evidence](#live-evidence-2026-12-14).

## Small-cell suppression

The gold notebook withholds every count below 11, zero included: the count and every value derived from it (here, the average months enrolled) become NULL and `is_suppressed` is true. The same function guards any rate, average or complement that would reveal a suppressed count.

The threshold follows two CMS documents. The CMS Limited Data Set Data Use Agreement says no beneficiary-related data cell (for example admittances, discharges, patients) "with a size of 1-10" will be used in publication ([LDS DUA terms](https://www.cms.gov/files/document/lds-dua-terms-and-conditions.pdf)). Form CMS-R-0235L, section 8a, says no cell "less than 11 may be displayed" and that no percentages or other formulas may be used "if they result in the display of a cell less than 11" ([CMS-R-0235L](https://www.cms.gov/Medicare/CMS-Forms/CMS-Forms/downloads/cms-r-0235l.pdf)). This demo takes the stricter reading: suppress everything below 11, zero included.

**Complementary suppression.** If a group of cells has a published total and exactly one cell is suppressed, that cell can be recovered by subtraction. The function therefore hides further cells in any group that publishes a total until at least two are hidden and their sum is itself at least 11, repeats across every grouping, and lists any group whose total has to be withheld. The shipped table publishes no totals, and the measures that sum the table add published cells only, so none of them equals a true total that includes a suppressed cell. The unit tests cover both cases: a table with no totals, and tables with published totals where an attacker tries to solve each suppressed cell by subtraction, by the zero-sum case and by linear algebra over overlapping totals.

**What suppression does not do.** It lowers re-identification risk; it does not remove it. Small counts in other cells, other releases of the same data, and outside information can still single people out. Disclosure avoidance is a statistical review by people who know the data, not a product feature, and a model passing the scanner is not a release approval.

## Why the SSNs are invalid and the card numbers are test numbers

Nothing in this data can belong to a real person, by construction rather than by luck.

* **SSNs** use a 900-series area and a middle group of 10-49. The 900 series is never assigned as an ordinary SSN, and the middle groups are kept out of the 70-99 range that the repo's older helper produces, which falls in the range used for real taxpayer identification numbers. Purview validates SSN ranges, so these values may not match the U.S. SSN sensitive info type; that is why the over-wide data also carries card numbers.
* **Payment card numbers** are chosen only from a short constant list of the card industry's published test numbers. They pass the Luhn checksum, so a pattern-and-checksum detector treats them as real-looking, and they are issued to nobody. A card type and an expiry column sit beside them because Purview uses nearby keywords as supporting evidence. A test checks every number is in the list and passes Luhn.
* **Emails** are at `example.com`, a domain reserved for documentation. **Names** come from a constant list of obviously fictional words; no Faker. **Regions** are `Region 01` to `Region 08`, never a state or county.
* **Hashing** uses an HMAC keyed with `FABRIC_POC_HASH_SALT`, declared through the generator's `REQUIRES_ENV`, so the generator refuses to run without it.

## Data model

| Table | Layer | Grain | Notes |
|---|---|---|---|
| `bronze_public_health_person` | Bronze | One row per person | Raw synthetic person records |
| `silver_public_health_person` | Silver | One row per `person_id` | Typed and deduplicated; restricted, lakehouse only |
| `gold_public_health_person` | Gold | One row per `person_id` | Restricted; only the anti-pattern model binds it |
| `gold_public_health_program_summary` | Gold | Region x program x condition group (192 cells) | The only table in the governed model; small cells NULL |

## Live evidence (2026-12-14)

This is the one place that records what ran in Fabric. Other pages link here. The run was in a demo tenant, by a signed-in user with Fabric administrator rights, with synthetic data only.

| Step | Result | What it does not prove |
|---|---|---|
| Deploy two workspaces: the governed `public-health-safe-sharing` and the isolated `public-health-overwide-antipattern` | Both deployed. Pipelines, model refresh and the DAX smoke query completed | That either model is safe to publish, or that any report was shared |
| `governance apply` on the governed workspace | The scanner ran over the live model (1 table, 9 columns: pass) and a snapshot was written. Descriptions, tags, one OneLake reader role and a sensitivity label were then applied and read back by API. The pre-existing `DefaultReader` role was kept throughout | That a scan pass is a release approval |
| `governance restore`, then a second `apply` | Restore returned descriptions, tags and roles to the earlier state; labels stayed, as documented. The second apply gave the same state as the first | That a label can be undone by restore |
| Two defects found by that run, both fixed | The default label was a parent label, which cannot be applied. The model's `Public` label and `aggregate-only` tags had also been put on the lakehouse, which holds the person-level table too. The lakehouse now gets its own label (`Confidential \ Anyone (unrestricted)`) and only the neutral tags, and the live item was corrected | That no other defect exists |
| Rollout of descriptions and tags to 22 existing single-demo workspaces | 4 items each, read back, one snapshot per workspace. Labels were left out. Workspaces where several demos share one lakehouse were left out | Anything about labels on those workspaces, or about the workspaces that were left out |
| Estate sweep (`exposure_sweep.py`), read-only against the tenant | There were no Publish to web embed codes, so no published model was scored | That nothing is shared in any other way |
| Read-only what-if: the live models behind 37 demo reports scored as if each were published | 2 flagged (the over-wide model, with 9 blocking findings, and one demo with a synthetic `patient_id`), 9 clean (including the governed model), 26 "schema unavailable" because the API returned no column metadata. A scratch script on top of the sweep's functions did this; it is not a shipped command | Anything about the 26 models with no column metadata. No model was published |
| One DLP policy in Microsoft Purview, scoped to the isolated workspace only, for the Credit Card Number (medium confidence) and U.S. Social Security Number types, with policy tip and alert and no restriction | **Detected on the lakehouses (2026-12-15).** Once the policy finished syncing, all three lakehouses in the workspace showed "Sensitive info detected". The details opened on `lh_gold` named Credit Card Number and showed the policy's custom tip. The pipeline was then run a second time. About 15 minutes after that run and a user-started refresh, the semantic model still showed no tip and Purview showed no alert, although the rule is set to alert on every match. Purview auditing was requested from the portal that day and reads as on, but the audit log held no records yet | That the policy flags the semantic model itself or raises an alert: neither was observed that day (the recheck in the next row found alerts, still on the lakehouses only). The SSN type was not reported on `lh_gold`, as expected for the 900-series values. The details for `lh_bronze` and `lh_silver` were not opened |
| DLP recheck (2026-12-17), with the policy read and applied by `python -m scripts.demo_deploy.dlp` | The tool's `apply` found the policy already in the wanted state and changed nothing. The rule lists the two types above plus a tenant custom type, `Demo synthetic person ID`, which the tool leaves in place. The isolated pipeline ran again (21:41 to 21:54Z), and an import-mode copy of the over-wide model (1,000 synthetic rows, owned by a person, no data source credential) was created and refreshed at 21:45Z. `dlp status --audit` the next morning found 4 `DLPRuleMatch` audit records for this policy and 3 `AlertTriggered` records (22:12, 22:16 and 22:22Z). A second run at 02:20Z, after the tool learned to print the item, named all four: `lh_bronze` (21:45:53Z), `lh_silver` (21:49:52Z) and `lh_gold` (21:53:26 and 21:53:39Z), each as the pipeline wrote that layer. Neither semantic model has a match: not the Direct Lake model, and not the import-mode copy, although it was owned and refreshed by a person. The import copy was then deleted | Why the import copy was not evaluated: Microsoft Learn says DLP evaluates a semantic model on publish, republish and refresh, and does not say why one created and refreshed through the REST API would be skipped. The alerts and any policy tip were not opened in the portal ([#232](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues/232)) |
| Import-mode copy refreshed from the portal (2026-12-21, [#255](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues/255)) | The same import-mode copy (1,000 synthetic rows, owned by a person) was created again through the REST API, this time without an API refresh. It was then refreshed once with Refresh now in the workspace list of the Fabric portal: refresh type `OnDemand`, 17:00:12 to 17:01:04Z, completed. `dlp status --audit` at 18:33Z found a `DLPRuleMatch` for this policy on `public-health-overwide-import-copy_model` at 17:01:15Z, 11 seconds after the refresh ended. The 2026-12-17 copy, refreshed through `POST /refreshes`, had none. The copy was deleted afterwards | That an API-started refresh is never evaluated: the only difference known between the two runs is how the refresh was started, and each was tried once. Why the Direct Lake model has never matched is still unknown. The alert and the policy tip on the copy were not opened in the portal |
| Direct Lake model refreshed from the portal (2026-12-21, [#269](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues/269)) | Every earlier refresh of `public-health-overwide-antipattern_model` had been started through the API. It is owned by a person. It was refreshed once with Refresh now in the workspace list: `OnDemand`, 19:52:53 to 19:53:05Z, completed. `dlp status --audit` at 20:02, 20:50 and 22:04Z (up to 2 hours 11 minutes later) found no `DLPRuleMatch` for it, only the five earlier matches. At about 21:45Z the workspace list showed "This item contains sensitive info." on all three lakehouses and nothing on the model. The import copy refreshed the same way matched 11 seconds after its refresh. Microsoft Learn lists the semantic models DLP skips (service principal, DirectQuery, live connection, mixed storage) and does not mention Direct Lake | That Direct Lake models are never evaluated: this is one model in one tenant, and Learn does not say so. The model's details page and policy tip were not opened. Treat a Direct Lake model as outside DLP detection until Microsoft documents otherwise |

**Not executed:** publishing anything to web, any Fabric tenant setting change, protection policies, endorsement, the portal walkthrough steps, object-level security in a live model, and opening the DLP alerts or the policy tip on either semantic model in the Purview or Fabric portal.

## Related

* [Public sharing exposure controls](../../features/public-sharing-exposure-controls.md): the mechanism, the tenant setting, embed-code review and the pre-publish checklist.
* [Preventing public data exposure](../../best-practices/security/preventing-public-data-exposure.md): the control matrix (blocks, alerts, describes), licensing tiers and internal paths.
* [Operations 09: Safe public sharing walkthrough](../../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md): the scanner, fixtures and the read-only assessment, with their own execution status.
