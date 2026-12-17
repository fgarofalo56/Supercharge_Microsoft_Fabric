---
name: fictional-demo-entities
status: shipped
priority: P2
order: 1
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-16
started: 2026-12-16
shipped: 2026-12-16
pr: 240
branch: feat/fictional-demo-entities
issues: [237]
execution: session
max_lanes: 4
---

# PRP: Fictional companies, carriers, airports, parks and tribal units in the demo data

## Goal
Five demos put invented numbers against real organizations: default rates per bank, on-time rates per airline, bird strikes per airport, slot hold per manufacturer, emergency department rates per Indian Health Service unit, and visitor trends per national park. A screenshot without its "Synthetic demo data" footer reads as a claim about them. This PRP replaces those names and codes with invented ones in the generators, notebooks, docs and Demo Hub, adds a test that keeps the real ones out, and redeploys the five live demos. Issue #237.

## Acceptance criteria
- [x] **AC1. No real identity in the generated data.** For the five demos, the generators and notebooks emit only the names and codes in the name table below. Every invented name and code has passed the Item 0 check. _Evidence: Every name and code passed the Item 0 check; `test_constants_hold_no_real_names_or_codes` passes._
- [x] **AC2. Only labels change.** With the same seed, count and dates, each affected generator produces the same rows as on `main` once the renamed columns are dropped. `tribal` `patient_id` values may differ, because the tribe name is part of the hash input; the count of distinct patients must not. _Evidence: Seed 42, 5,000 records, fixed dates, `main` against the branch: every difference is a 1:1 relabel or a load timestamp, plus the new `origin_airport_name` column. 5,000 distinct patients on both sides._
- [x] **AC3. The pipelines still run.** `local-run` passes for all five use cases. No park has a null `state` or `region`, there are eight distinct `park_code` values, and `area_office_std` has ten distinct values. _Evidence: `local-run` PASSED for all five (casino at `--count 3000`; the default count ran out of Docker memory). 10 area offices, 8 park codes, 0 parks without a state or region._
- [x] **AC4. A guard test runs in CI.** `tests/test_demo_deploy_fictional_names.py` fails, with file and line, when a listed real name comes back. Its pending list is empty at ship. _Evidence: The test runs in CI (`tests/test_demo_deploy_*.py`), caught all 251 old entries when tried one by one, and `PENDING` is empty._
- [x] **AC5. Docs, samples and the hub are clean.** The files in Items 4 and 6 show no listed real name, apart from the exceptions recorded in "Out of scope". _Evidence: No listed name in the changed docs, samples or hub files, including the short names the guard checks only in constants. One extra exception: Seattle-Tacoma in the hub's weather answer, which belongs to the NOAA follow-up (#242)._
- [x] **AC6. The live demos are clean.** All five are fully redeployed and `validate` is green. A `SELECT DISTINCT` over each renamed column in bronze, silver and gold returns only invented values. Every exported report page has been reviewed, and the four Data Agent questions in `demos.ts` return invented names. _Evidence: `validate` green for all five; a scan of every text column in the bronze, silver and gold tables found no real name; 19 report pages reviewed; the four agent answers name invented entities._
- [x] **AC7. Evidence is measured again.** The five `validation/report_titles/<id>.md` files and four `demos.ts` answers hold values from the new deployment, and every title that states a finding is still true. The capacity is paused at the end. _Evidence: 50 queries re-run on 2026-12-16, titles still true; capacity `Paused` at F8 confirmed at 21:36._

## Clarifications (decided)
Answered by the operator on 2026-12-16.

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Scope beyond the three demos in #237 | docs, samples and hub / tribal health units / national parks / nothing extra | **All three additions.** Five demos, plus docs, samples and the hub. |
| 2 | Airline and airport codes | replace names and codes / names only / fictional airlines with real airports | **Replace names and codes.** Keep the three-letter airport format and the FAA regions. |
| 3 | Name style | invented and realistic / Microsoft sample names / plain aliases | **Invented and realistic**, each one web-checked. |
| 4 | Live redeploy | session runs it / operator runs the capacity / code only | **The session runs it**: resume, redeploy, check, pause. Scaling needs a yes from the operator. |
| 5 | Tribal depth | everything / facilities and units only / all but area offices | **Everything**: facilities, service units, area offices and tribes. |
| 6 | Priority | P1 / P2 / P3 | **P2** |
| 7 | Execution | session with 4 lanes / with review / 1 lane | **Session, 4 lanes, no review pass.** |

Set while writing the PRP, not asked:
- Airports get readable names in the report. Today `airport_name` is the code plus " Airport" ("SAN Airport"), because the generator's airport name is never emitted. Item 2 emits it.
- Real states, FAA regions and National Park Service regions stay. They are geography, and the maps and slicers need them.
- The `IHS-` prefix on facility ids stays. It names the agency, not a facility, and `test_integration_pipeline.py:1069` requires it.

### Out of scope
- `data_generation/open_data/` and `validation/unit_tests/federal/test_open_data_schemas.py`. They handle real published data.
- `data_generation/generators/federal/noaa_generator.py:45-93`. It puts synthetic weather at real airport stations, which the operator was not asked about. Open a follow-up issue at ship.
- `docs/features/data-agents.md:882` ("Recent seismic events near Yellowstone?"). No metric is attached to the name.
- Old Delta versions in the demo lakehouses. They keep the previous names until `VACUUM`, and no report or agent reads them.
- `PRPs/` and git history.

## Name table (the contract for every item)
Item 0 confirms or changes these, then Items 1-4 copy them exactly. **List order is the contract**: entry N replaces entry N of the existing list, so weights and seeded draws still line up.

Status on 2026-12-16 (Item 0 done): all names and codes checked. These are final.
- Airports: no code or name match in 86,551 OurAirports rows.
- Airline codes: checked against OpenFlights, Wikipedia's list of airline codes and Wikidata (IATA designator). Six codes in the first draft had real owners, two of them current (D0 DHL Air UK, A0 BA EuroFlyer), and were replaced: A0→0F, D0→0L, F0→0U, J0→0W, Q0→0Z, 0K→1V. The official IATA code search was not used.
- Lenders: no match among 27,839 FDIC institutions (active and closed), and no web match.
- Tribal names: no match in the 2026 Federal Register list, and no web match for a tribe, band or tribal facility. Area office "Lake Country" was replaced with "Inland Lakes", because a CDC page spells the Lake County Tribal Health Consortium that way.
- Parks: none on the list of National Park System areas.
- Web searches covered every lender, airline, slot maker, park and tribal name, with a known real name as a control each time. Larkspur, Eastvale and Stonebow are also ordinary towns with no tribal or park link, and were kept.

**Lenders** (`LENDERS`, 20): Halvorne National Bank; Brightmere Bank, National Association; Castlewick Bank, National Association; Orrinvale National Bank; Pellbrook Bank, National Association; Tarrowgate Bank; Wexmoor Bank, National Association; Larkhollow Bank; Quillstone Bank, National Association; Ferrowick National Bank; Ardenholt National Bank; Ashcombe Vale Bank, National Association; Thornquay Savings Bank, FSB; Merrowfield Bank; First National Bank of Varrowton; Bramblegate Banking Company; Kestrelmoor Small Business Finance, LLC; Fennimarsh Small Business Finance, LLC; Osterlyn Bank; Rivenmoor Lending, LLC

**Airlines** (`CARRIERS`, 20, code and name): 0F Halcyra Airlines; 0L Norvane Air Lines; 0U Corvantis Airlines; H0 Altamere Airlines; I0 Zephyrine Airways; 0W Borealind Airlines; K0 Solvanta Airlines; L0 Pinevault Airlines; O0 Tidecrest Airlines; 0Z Larkwing Air; U0 Brightvane Airlines; W0 Cirravelle Airways; X0 Fernhollow Air; 0H Quillwing Airlines; 1V Stratovale Airlines; 0N Kestrelane Airways; 0Q Wrenfield Air; 0R Dovermere Air; 0S Mesquora Airlines; 0T Tallowick Airlines

**Airports** (`AIRPORTS`, 30, code and name; keep each entry's existing `region` and `category`): ALY Alderwyck Intl; BFB Brackfenby Intl; CDF Cedarfleet Intl; DUN Dunmarrow Intl; EKE Eskerdale Intl; FEL Fenwold Intl; GOW Garrowmoor Intl; HXB Hexbridge Intl; IVS Ivorstone Intl; JOV Jorvale Intl; KLT Kelsington Intl; LDF Lundfallow Intl; MCH Machurst Intl; NOF Norwick Falls Intl; OTE Ostermere Intl; PLI Pellinore Intl; QUA Quarrybrook Metropolitan; RVM Ravensmoor Intl; SEI Selwick Intl; TFC Tarnfield Cove; UML Umberfield Intl; VEF Vexford Intl; WRX Wraxmoor National; YRW Yarrowgate Intl; ZEP Zephyr Point Intl; OXE Oxenvale Intl; QUL Quillhaven Intl; JUP Juniper Reach Intl; WEX Wexcombe Intl; KST Kestrel Bay Intl

**Slot manufacturers** (order of `MANUFACTURERS` in `slot_machine_generator.py:26`, with a three-letter prefix for game ids): Spindleworth Gaming (SPW); Novareel Gaming (NVR); Tumblewick Games (TMW); Redquill Gaming (RDQ); Brassfern Gaming (BRF)
- Replaces, in order: IGT, Aristocrat, Konami, Scientific Games, Everi. The YAML config lists Scientific Games before Konami, so map by name there.
- Game ids: IGT→SPW, ARN→NVR, KNM→TMW, SGS→RDQ, EVR→BRF. `WMS` is a Scientific Games brand, so it also becomes RDQ. The four-letter part after the prefix points at real titles too. `_SLOT_GAME_IDS`, in order: RDQ-EMBR-01, SPW-MOON-02, NVR-PINE-03, TMW-KOIS-04, RDQ-STRM-05, BRF-GLOW-06, SPW-DUNE-07, NVR-VALE-08. `GAME_IDS`, in order: MOONLIT_PINES, COPPER_COMET, LANTERN_PARADE, EMBER_TRAIL, TUMBLING_TEACUPS, HARVEST_LEDGER, FIVE_KINGFISHERS, ORCHARD_QUEEN, TIDEWATER_TALE.

**Parks** (order of `parks` in `dataset_builders.py:347`; state and region unchanged): Emberfall; Redmantle; Gullhaven; Ochre Gorge; Mistwood Peaks; Frostmere; Stonebow; Heronmarsh
- Replaces: Yellowstone, Zion, Acadia, Grand Canyon, Olympic, Glacier, Arches, Everglades. The first four letters must stay unique. They are today: EMBE, REDM, GULL, OCHR, MIST, FROS, STON, HERO.

**Tribal area offices** (10): Navajo → Alder Basin (ALB); Phoenix → Copper Mesa (COM); Tucson → Southern Flats (SOF); Albuquerque → High Desert (HID); Oklahoma City → Central Prairie (CEP); Great Plains → Northern Prairie (NOP); Billings → Summit Range (SUR); Bemidji → Inland Lakes (INL); Nashville → Eastern Valleys (EAV); Portland → Coastal Range (COR)

**Tribal facilities** (`FACILITIES`, 20, town name in list order): Alderbrook; Stonewater; Highmeadow; Larkspur Flats; Windhollow; Copperfield Wash; Juniper Wells; Saltbrush; Dry Fork Crossing; Mesaview; Amberstone; Prairie Gate; Longgrass; Cottonfield; Northwind Plains; Rosehaven Plains; Summit Pass; Lakemere; Eastvale Hollow; Coastridge
- `name` is the town plus the generic part of the old name ("Medical Center", "Health Center", "Hospital", "Health Care Facility"), without "Indian".
- `service_unit` is the town plus " Service Unit".
- `id` is `IHS-<area prefix above>-<existing number>`.
- `initcap` runs on these in silver, so use no apostrophes and no mixed-case words.

**Tribal affiliations** (`TRIBAL_AFFILIATIONS`, 30): Alderbrook, Stonewater, Highmeadow, Larkspur, Windhollow, Copperfield, Juniper Wells, Saltbrush, Dry Fork, Mesaview, Amberstone, Prairie Gate, Longgrass, Cottonfield, Northwind, Rosehaven, Summit Pass, Lakemere, Eastvale, Coastridge, Maplecross, Birchwater, Fernbank, Quiet Harbor, Granite Bend, Silver Orchard, Willowmere, Thistledown, Oakhurst Bend, Harborstone. Add " Nation" to entries 1-15 and " Tribal Community" to entries 16-30.
- Use plain English place words only. Do not invent words that imitate a Native language, and do not use a real people's name or a near match.

## Context manifest (curated codebase intelligence)

### Files that matter
Generators:
- `data_generation/generators/federal/sba_generator.py:167` `LENDERS`, drawn at `:382`.
- `data_generation/generators/federal/dot_faa_generator.py:41` `CARRIERS`, `AIRPORTS` from about `:90`, `_pick_carrier` and `_pick_airports` at `:484-490`, `_build_common_fields` at `:515-545`. The schema dict starts at about `:390`.
- `data_generation/generators/federal/tribal_healthcare_generator.py:63` `TRIBAL_AFFILIATIONS`, `:132` `FACILITIES`, `:705` patient id hash.
- `data_generation/generators/dataset_builders.py:347` `parks`. This is the only source of park names; `doi_generator.py` has none.
- `data_generation/generators/slot_machine_generator.py:26` `MANUFACTURERS`, and `data_generation/config/generator_config.yaml:116`.
- `data_generation/generators/streaming/iot_device_simulator.py:110` `_SLOT_GAME_IDS` ("IGT-WOLF-02").

Notebooks that hold their own copy of a name, or derive a value from one:
- `notebooks/silver/08_silver_dot_faa.py:128` `CARRIER_MAPPING` maps 12 codes to real names and overrides the generator (`:274`). Membership also adds 5 points to the quality score (`:354`).
- `notebooks/bronze/08_bronze_dot_faa.py:267` builds `airport_name` from the code.
- `notebooks/silver/07_silver_tribal_health.py:438` `AREA_OFFICE_MAP`.
- `notebooks/silver/16_silver_doi.py:194` `PARK_INFO` (park to state and region), used at `:828-829`. `:714` derives `park_code` from the first four letters of the name.
- `notebooks/silver/13_silver_sba.py:270` and `:476` set `lender_id = lender_name`, and gold groups on it, so a duplicate name merges two lenders.
- `notebooks/streaming/08_slot_machine_iot_simulator.py:109` `GAME_IDS` lists real game titles. No manifest uses it.

Contracts:
- `data_generation/schemas/federal/tribal_health_schema.json:109` is an enum of the real area offices, and `:38` has an example id. The file sets `additionalProperties: false`.
- `data_generation/schemas/federal/dot_faa_schema.json` patterns: carrier `^[A-Z0-9]{2}$`, airport `^[A-Z]{3}$`. It does not forbid extra properties.
- `validation/unit_tests/test_integration_pipeline.py:1213` pins the 20 carrier codes, and `:1238` pins the airport codes.
- `validation/unit_tests/federal/test_dot_faa_generator.py` and `test_tribal_healthcare_generator.py` import the constants, so they follow the change.

Live tooling:
- `scripts/demo_deploy/__main__.py` (`deploy`, `validate`), `report_export.py`, and `local_run.py` for the Docker run.
- `scripts/demo_deploy/capacity.py` has `get`, `resume` and `scale`. It has no pause, and `close_out` scales to F16, so don't call it.

### Patterns to match
- `validation/unit_tests/demo_hub/test_hub_hygiene.py:28-56` and `:88-169`: term list, pure `scan_text` helper, git-aware file walk, and a failure message with file and line. Copy this shape for the guard.
- `tests/test_demo_deploy_manifest.py:78-97`: how the top-level tests load things without a `conftest.py`.
- `data_generation/generators/va/community_care.py:53` `PROVIDER_NETWORKS`: the existing style for invented names in this repo.

### Conventions
- Conventional Commits, ending with the attribution trailer. `CHANGELOG.md` has an Unreleased section; add one line.
- CI runs `tests/test_demo_deploy_*.py --noconftest` by glob (`.github/workflows/run-tests.yml:69`), so a new file with that prefix needs no workflow edit. `tests/test_use_case_contracts.py` is not run by CI.
- Public repo: no tenant, capacity, workspace or item ids in any committed file.

### Gotchas
- **Draws use the index, not the string.** Keep list order, list length and weights, and keep the `region` key on every airport. `_build_common_fields` draws a fallback region even when the key is present.
- **Keep `CARRIER_MAPPING` at 12 entries**, the first 12 airlines in the table. Adding the other eight raises their quality score, which is a metric change.
- **Map lookups.** With ANSI mode on, a missing map key can raise an error; with it off, it returns null. The tenant's setting is not known. Keep map keys and generator names identical.
- **Dates move.** The default window is the last 30 days from the run date (`base_generator.py:57-58`). A live redeploy shifts date-based figures even though the seed is fixed, so measure again and never relabel an old value.
- **Real data can load by accident.** `notebooks/bronze/13_bronze_sba.py:160-208` and `16_bronze_doi.py:213-225` fall back to `Files/open_data` CSVs when the parquet read fails. Real names in the live tables would point here first.
- **Demo Hub answers are static text** in `demos.ts`; no deploy updates them. The file is LF, and edit tools have turned it into CRLF before, so check with `file` before committing.
- **Great Expectations suites are not a gate** for these domains. CI skips them when there is no data, and several name columns that don't exist.
- Live deploys need bare `python`, because the `uv` environment has no `pyodbc`. `test_real_deploy_requires_salt` fails while a live deploy holds the lock; that is not a regression.
- The `implementer` agent works in its own worktree with no web access, and it cannot see `temp/`. Everything it needs has to be in this file.
- `az`'s default subscription can change mid-session. Address the capacity by its full ARM id.
- Merging docs changes to `main` publishes the Pages site.

### External references
- Airport codes: https://davidmegginson.github.io/ourairports-data/airports.csv (columns `iata_code`, `local_code`, `gps_code`, `ident`)
- Airline codes: https://raw.githubusercontent.com/jpatokal/openflights/master/data/airlines.dat (column 4), an old file, so also use the IATA code search at https://www.iata.org/en/publications/directories/code-search/
- Banks: FDIC BankFind, https://banks.data.fdic.gov/bankfind-suite/bankfind
- Tribes: Bureau of Indian Affairs list of federally recognized tribes, https://www.bia.gov/service/tribal-leaders-directory
- National Park Service units: https://www.nps.gov/findapark/index.htm
- Suspend a capacity: https://learn.microsoft.com/rest/api/microsoftfabric/fabric-capacities/suspend

## Implementation blueprint
Item 0 runs first, in the main session. Items 1-4 are parallel candidates [P] and share no files. Item 5 follows their merge, and Item 6 follows Item 5.

### Item 0: confirm the names (orchestrator)
- Deliverable: every name and code in the table checked, with replacements written into this file and a dated line under "Status".
- Check each lender, airline and manufacturer name with a web search plus the directories above. Check each tribal name against the BIA list, and parks and towns with a search. Reject a name that belongs to a real organization in the same field, or to any real tribe or tribal place.
- Owned files: this PRP.
- Must NOT touch: code.
- Depends on: none.
- Acceptance criteria: no unresolved match. Counts are 20, 20, 30, 5, 8, 10, 20 and 30. Names are unique within each list, and park prefixes are unique.
- Pattern references: the name table.

### Item 1: lenders and slot manufacturers [P]
- Deliverable: new values in `LENDERS`, `MANUFACTURERS`, the YAML config and `_SLOT_GAME_IDS`, plus invented titles in `GAME_IDS`. Rename the "Real lender names" comment.
- Owned files: `data_generation/generators/federal/sba_generator.py`, `data_generation/generators/slot_machine_generator.py`, `data_generation/config/generator_config.yaml`, `data_generation/generators/streaming/iot_device_simulator.py`, `notebooks/streaming/08_slot_machine_iot_simulator.py`.
- Must NOT touch: weights, list order, other generators, docs.
- Depends on: Item 0.
- Acceptance criteria: AC2 for `sba` and slots. `local-run` passes for `small-business-lending-analytics` and `casino`. Gold has 20 distinct lenders and 5 manufacturers.
- Pattern references: `community_care.py:53`.

### Item 2: airlines and airports [P]
- Deliverable:
  - New codes and names in `CARRIERS` and `AIRPORTS`.
  - A new `origin_airport_name` field in `_build_common_fields`, the generator's schema dict and the JSON schema.
  - `map_traffic` in bronze uses that field for `airport_name`, and keeps the code-based fallback when the column is missing.
  - The first 12 airlines in `CARRIER_MAPPING`.
  - The pinned code sets in the integration test.
- Owned files: `data_generation/generators/federal/dot_faa_generator.py`, `data_generation/schemas/federal/dot_faa_schema.json`, `notebooks/bronze/08_bronze_dot_faa.py`, `notebooks/silver/08_silver_dot_faa.py`, `validation/unit_tests/test_integration_pipeline.py`, `validation/unit_tests/federal/test_dot_faa_generator.py`, `validation/great_expectations/expectations/dot_faa_suite.json` (example codes in `notes` only).
- Must NOT touch: region and category values, weights, gold notebooks, the manifest.
- Depends on: Item 0.
- Acceptance criteria: AC2 for `dot_faa`, ignoring the new column. `local-run transportation-safety-analytics` passes. Gold has 20 carriers and 30 airports, and `airport_name` reads "Alderwyck Intl". The quality score distribution matches `main`.
- Pattern references: `08_bronze_dot_faa.py:263-280`.

### Item 3: tribal health and parks [P]
- Deliverable:
  - New `TRIBAL_AFFILIATIONS` and `FACILITIES`.
  - `AREA_OFFICE_MAP` rebuilt with the ten invented offices, with no real keys left.
  - The area enum and example id in the JSON schema.
  - New `parks` in the builder, and `PARK_INFO` keys to match, with state and region unchanged.
- Owned files: `data_generation/generators/federal/tribal_healthcare_generator.py`, `data_generation/generators/dataset_builders.py`, `data_generation/schemas/federal/tribal_health_schema.json`, `notebooks/silver/07_silver_tribal_health.py`, `notebooks/silver/16_silver_doi.py`, `validation/unit_tests/federal/test_tribal_healthcare_generator.py`.
- Must NOT touch: `test_integration_pipeline.py` (Item 2), the silver park code rule, manifests.
- Depends on: Item 0.
- Acceptance criteria: AC2 and AC3 for `tribal` and `doi`. `local-run` passes for `tribal-health-analytics` and `natural-resources-analytics`.
- Pattern references: `16_silver_doi.py:194-201`, `07_silver_tribal_health.py:438-465`.

### Item 4: docs and samples [P]
- Deliverable: invented names in place of real ones:
  - `docs/tutorials/31-federal-dot-faa/README.md:488-495` (a copy of `CARRIER_MAPPING`; match Item 2), `:774-785` and `:827`.
  - `docs/tutorials/33-sba-small-business/README.md:939-941`, `docs/tutorials/36-doi-interior/README.md:1043-1045` (includes "Great Smoky"), `docs/tutorials/30-tribal-healthcare/README.md:264` and `:1241-1243`, `docs/tutorials/05-direct-lake-powerbi/README.md:799-801`.
  - `docs/tutorials/18-data-sharing/README.md:917-1301`: the slot vendors in the narrative, diagram, variable names and SQL filter. Keep them consistent with each other.
  - `docs/tutorials/26-multi-source-streaming/README.md:1237`: link text becomes "SAS Protocol reference".
  - `docs/generator-api-reference.md:177`, `docs/sample-data/README.md:57`, `docs/reports/semantic-model/tables/dim_machine.tmdl:69`.
  - `docs/sample-data/bronze/slot_telemetry_sample.csv`: the `manufacturer` column only. A contract test pins the row count.
  - One line in `CHANGELOG.md`.
- Owned files: the files listed above.
- Must NOT touch: `validation/report_titles/`, `demo-hub/` (Item 6), and numbers in any mockup.
- Depends on: Item 0.
- Acceptance criteria: box-drawing mockups keep their column width. The documentation contract tests and `mkdocs build` pass. The CSV diff touches one column.
- Pattern references: the existing mockups.

### Item 5: guard test and "only labels changed" check
- Deliverable:
  - `tests/test_demo_deploy_fictional_names.py`, with two term tiers:
    1. Distinctive names ("JPMorgan", "Delta Air Lines", "Hartsfield", "Aristocrat", "Shiprock" and the rest of the old lists), scanned across tracked text files in `data_generation/`, `notebooks/`, `scripts/demo_deploy/`, `demo-hub/src/`, `docs/` and `validation/`.
    2. Common words and codes ("Zion", "Glacier", "Phoenix", "Navajo", "IGT", "DL", "SAN"), checked only against the imported constants and the three notebook maps.
  - An explicit allowlist with a reason per entry, covering the "Out of scope" files.
  - A `PENDING` tuple with the five `validation/report_titles` files and `demos.ts`, which Item 6 empties.
  - Tests that the list lengths are unchanged, that `PARK_INFO`, `AREA_OFFICE_MAP` and `CARRIER_MAPPING` keys match the generators, and that park prefixes are unique.
  - A one-off comparison script in `temp/` (not committed) that generates each dataset from `main` and from the branch with one seed and fixed dates, drops the renamed columns, and compares the rest. First compare `main` with itself, to find columns such as `load_time` that differ on every run.
- Owned files: `tests/test_demo_deploy_fictional_names.py` (new).
- Must NOT touch: generators and notebooks. A failure goes back to the owning item.
- Depends on: Items 1-4.
- Acceptance criteria: AC2 and AC3 shown with output. Putting a real name back in a scanned file makes the guard fail with that file and line. `git grep` for each tier 1 term returns only allowlisted and pending files.
- Pattern references: `test_hub_hygiene.py:28-169`.

### Item 6: live redeploy, evidence and hub (orchestrator)
- Deliverable: the runbook under "Live smoke" completed, the five evidence files and four hub answers measured again, `PENDING` emptied, and titles corrected where the new data contradicts them.
- Owned files: `validation/report_titles/{small-business-lending-analytics,transportation-safety-analytics,casino,tribal-health-analytics,natural-resources-analytics}.md`, `demo-hub/src/data/demos.ts`, title strings in the five manifests under `scripts/demo_deploy/usecases/`, `tests/test_demo_deploy_fictional_names.py` (`PENDING` only).
- Must NOT touch: generators, notebooks, measures.
- Depends on: Item 5, with CI green on the draft PR.
- Acceptance criteria: AC6 and AC7.
- Pattern references: `PRPs/shipped/use-case-report-upgrade.md`, Item 5 and its completion note.

## Owned files (all items)
- `data_generation/generators/federal/sba_generator.py`
- `data_generation/generators/federal/dot_faa_generator.py`
- `data_generation/generators/federal/tribal_healthcare_generator.py`
- `data_generation/generators/dataset_builders.py`
- `data_generation/generators/slot_machine_generator.py`
- `data_generation/generators/streaming/iot_device_simulator.py`
- `data_generation/config/generator_config.yaml`
- `data_generation/schemas/federal/dot_faa_schema.json`
- `data_generation/schemas/federal/tribal_health_schema.json`
- `notebooks/bronze/08_bronze_dot_faa.py`
- `notebooks/silver/07_silver_tribal_health.py`
- `notebooks/silver/08_silver_dot_faa.py`
- `notebooks/silver/16_silver_doi.py`
- `notebooks/streaming/08_slot_machine_iot_simulator.py`
- `validation/unit_tests/test_integration_pipeline.py`
- `validation/unit_tests/federal/test_dot_faa_generator.py`
- `validation/unit_tests/federal/test_tribal_healthcare_generator.py`
- `validation/great_expectations/expectations/dot_faa_suite.json`
- `validation/report_titles/small-business-lending-analytics.md`
- `validation/report_titles/transportation-safety-analytics.md`
- `validation/report_titles/casino.md`
- `validation/report_titles/tribal-health-analytics.md`
- `validation/report_titles/natural-resources-analytics.md`
- `scripts/demo_deploy/usecases/small-business-lending-analytics.yaml`
- `scripts/demo_deploy/usecases/transportation-safety-analytics.yaml`
- `scripts/demo_deploy/usecases/casino.yaml`
- `scripts/demo_deploy/usecases/tribal-health-analytics.yaml`
- `scripts/demo_deploy/usecases/natural-resources-analytics.yaml`
- `demo-hub/src/data/demos.ts`
- `docs/tutorials/05-direct-lake-powerbi/README.md`
- `docs/tutorials/18-data-sharing/README.md`
- `docs/tutorials/26-multi-source-streaming/README.md`
- `docs/tutorials/30-tribal-healthcare/README.md`
- `docs/tutorials/31-federal-dot-faa/README.md`
- `docs/tutorials/33-sba-small-business/README.md`
- `docs/tutorials/36-doi-interior/README.md`
- `docs/generator-api-reference.md`
- `docs/sample-data/README.md`
- `docs/sample-data/bronze/slot_telemetry_sample.csv`
- `docs/reports/semantic-model/tables/dim_machine.tmdl`
- `tests/test_demo_deploy_fictional_names.py`
- `CHANGELOG.md`

## Live smoke
Required, for Item 6. The operator has approved resume and pause for this window. Batch any question before resuming, because the capacity bills while it waits.

1. Read the capacity state and SKU with `capacity.get`, then resume it. Leave the SKU alone; if it is too small to run a pipeline, ask before scaling.
2. Check that `Files/open_data` is absent from the bronze lakehouses of the lending and natural resources workspaces.
3. Deploy one at a time: `python -m scripts.demo_deploy deploy <id>`, without `--report-only`, because that skips the data. Start with `transportation-safety-analytics`, which has the most changes. Leave `casino` for last, because it has the longest notebook chain.
4. After each deploy, run `python -m scripts.demo_deploy validate <id>`. Then run `SELECT DISTINCT` on the renamed columns in bronze, silver and gold, and compare the results with the name table.
5. Run each query in `validation/report_titles/<id>.md` again and replace its values. Correct a title the data no longer supports, then redeploy it with `--report-only`.
6. Run `python -m scripts.demo_deploy.report_export <id> --apply` and review every page for real names, empty visuals and clipped labels. The airport labels are longer than before.
7. Ask each Data Agent the hub question it has in `demos.ts` (top parks, top lenders, airports by bird strikes, service units by emergency department rate) and record the new answers.
8. Update the operator's private hub copy with the same four answers and publish it. Check the page in a browser.
9. Suspend the capacity through the ARM `suspend` action and confirm the state is `Paused`.

If a deploy fails partway, leave the capacity running only while the fix is in progress. To roll back, deploy the same use case from `main`.

## Validation gates
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`
- `python -m pytest tests/test_demo_deploy_*.py --noconftest -q`
- `uv run pytest validation/unit_tests -q` (set `FABRIC_POC_HASH_SALT` to any local value)
- `uv run ruff check data_generation/ validation/ --config pyproject.toml`
- `uv run ruff format --check data_generation/ validation/ scripts/demo_deploy/` (CI runs it; added during execution)
- `uv run mypy --python-version 3.11 data_generation/generators/ --ignore-missing-imports --namespace-packages --explicit-package-bases`
- `uv run mkdocs build`
- `FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run <id>` for each of the five ids. It needs Docker; the engine was running on this machine on 2026-12-16.
- Snyk code scan on the changed Python files.
- Live: `python -m scripts.demo_deploy validate <id>` for each id, plus the page review.

**CI parity.** `run-tests.yml` runs the `test_demo_deploy_*` glob, `validation/unit_tests`, ruff and mypy. It does not run `local-run`, so AC3 is proven locally and its output goes in the evidence column.

**Constants mirrored by hand.** The airline map exists in the generator, the silver notebook and tutorial 31. Parks exist in the builder and the silver notebook. Area offices exist in the generator, the silver notebook and the JSON schema. Notebooks cannot import the generator package in Fabric, so Item 5 tests that the generator and notebook copies match.

## Close-out checklist
- [x] `PENDING` in the guard test is empty
- [x] Capacity state `Paused` confirmed
- [x] PR links #237 and closes it on merge
- [x] Follow-up issue opened for the NOAA stations
- [x] Completion note lists any name changed after Item 0

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 0 | merged | feat/fictional-demo-entities | opus | All counts and uniqueness checks OK; 6 airline codes and 1 area office replaced | 2026-12-16 |
| 1 | merged | worktree-agent-a6f967e1 | sonnet | 385 tests pass; 1:1 relabel vs main; 20 lenders, 5 manufacturers; local-run PASSED (casino needs --count 3000, Docker memory); merge 9f2aa1d, format fix after | 2026-12-16 |
| 2 | merged | worktree-agent-a9a6c877 | sonnet | 45 tests pass; 1:1 relabel vs main plus one new column; silver quality identical; local-run and --rerun PASSED; merge c0f04a6 | 2026-12-16 |
| 3 | merged | worktree-agent-a17aa563 | sonnet | 157 tests pass; 1:1 relabel vs main; 5000 distinct patients unchanged; 10 area offices, 8 park codes, 0 null state or region; merge 3252747 | 2026-12-16 |
| 4 | merged | worktree-agent-af6c8280 | sonnet | 214 contract tests pass, mkdocs build OK, CSV diff is one column; merge 064fc39, fix 762fa6b | 2026-12-16 |
| 5 | merged | worktree-agent-acd9f8bb | sonnet | Guard catches all 251 old entries, 0 false hits; 475 deploy tests and 1528 unit tests pass; AC2 compare on merged branch: 1:1 relabels, timestamps, one new column; merge 4e67b16 | 2026-12-16 |
| 6 | merged | feat/fictional-demo-entities | opus | All five deployed; validate green; 0 real names in live tables; 50 evidence queries re-run; 19 report pages reviewed; 7 hub answers updated (4 planned, 3 found in the browser) and the private hub published and checked; airline influencer chart replaced with a bar chart (operator decision); capacity Paused at F8 | 2026-12-16 |

## Completion note (filled at ship)
Closed on 2026-12-16 in PR #240, which closes #237 when it merges. Merges into the branch: Item 4 `064fc39`, Item 2 `c0f04a6`, Item 3 `3252747`, Item 1 `9f2aa1d`, Item 5 `4e67b16`. CI was green on `e9995d8`.

**Names changed after the first draft (Item 0)**
- Airline codes: A0→0F, D0→0L, F0→0U, J0→0W, Q0→0Z, 0K→1V. All six had been assigned to a real airline.
- Area office "Lake Country" became "Inland Lakes".

**Deviations**
- The key influencers chart on the airline report found nothing in the new date window. It was replaced with a bar chart, "Flights by performance tier" (operator decision, 2026-12-16). The PRP allowed only title changes in the manifests.
- Seven hub answers changed, not four. Checking the published hub in a browser showed "1. Breeze..." (Breeze Airways, cut short) and "Nashville Area Office". The monthly incident answer was out of date.
- Tutorial 36's mockup used a park outside the list ("Great Smoky"); it became Frostmere.
- Fabric retired the Assistants API, so the agents were asked through their MCP endpoints.
- The guard has a per-file, per-term exception list (`ALLOWED_TERMS`) for the weather station name.
- The PRP's gates left out `ruff format --check`, which CI runs. It was added.

**Known limits**
- The guard cannot see a real name that has been cut short, and it checks common words and codes ("Zion", "DL") only in the data lists.
- The IATA code search was not used. Codes were checked against OpenFlights, Wikipedia and Wikidata.
- Performance tiers depend on the date of the deploy, so a later redeploy can change them.
- 41 hub unit tests fail locally, with and without this change. The hub's CI job passes.

**Follow-up:** #242, real airport stations in the weather demo.
