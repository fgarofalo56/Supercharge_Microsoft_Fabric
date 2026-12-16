---
name: capability-matrix-enumeration
status: shipped
shipped: 2026-12-15
pr: 234
started: 2026-12-15
branch: feat/capability-matrix-enumeration
priority: P2
order: 10
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-13
issues: [185]
execution: session
max_lanes: 4
---

# PRP: Finish enumerating the Fabric capability matrix's source universe

## Goal
Walk every in-scope Microsoft Learn section of the capability matrix to its leaf articles, so that `docs/validation/fabric-capability-coverage.yaml` reconciles every leaf capability with no silent omissions. Today `metadata.source_universe` records 38 sections:
- 15 are `enumerated`, and 2 are enumerated with a qualifier;
- 20 are `partial`, each with an `open:` note listing what was not walked;
- 1, the roadmap, is `not-enumerated`.

This is acceptance criterion 1 of the shipped `fabric-capability-refresh` PRP, which was left honestly partial. Issue #185.

## Acceptance criteria
- [x] **AC1.** Every `partial` section is either `enumerated`, or stays `partial` with a specific, sourced reason. A reason such as "Learn has no landing article that lists the children" must cite the URL checked and how its children were found. Nothing remains described as "not fetched" or "via search excerpts only".
  - Evidence: `metadata.source_universe` in the matrix at 6746eda. 18 of the 20 partial sections are `enumerated` with the `toc.json` URL in `read`; "Official monthly summaries" stays partial with the blog URLs tried and the HTTP 403 result; "Published GitHub Pages site" stays partial by clarification 2. Scope note: this holds for the 20 sections in scope. Seven sections that were already `enumerated` before this PRP still carry "not fetched" or excerpt wording in their `open` notes; they were not re-walked (follow-up #235).
- [x] **AC2.** Every newly found leaf capability is either a row (with official URL, status, owner and walkthrough, per the schema) or an entry in `metadata.exclusions` with a reason. Row counts in `metadata.counts` match the rows.
  - Evidence: 102 rows and 76 exclusions added; `metadata.counts` recomputed by script from the rows (561). The per-URL accounting is in `validation/capability-matrix-walk-2026-12-15/lane*-sources.md`. New rows carry a null walkthrough and an empty `owner_item`, as clarification 3 decided (gaps, not assignments); the schema test accepts that.
- [x] **AC3.** The six re-verification conflicts named in #185 are resolved from current Learn pages, each with a URL and read date: Terraform provider, Extensibility Toolkit, warehouse scalar UDFs, external data sharing, the BYOK half of Eventhouse CMK, and the Snowflake 1000-table cap. Each is either a corrected row or a recorded conflict in `docs/features/whats-new.md`.
  - Evidence: `docs/features/whats-new.md`, section "2026-12-15 — Capability matrix walk". Corrected rows: `ops-workspace-cmk-eventhouse-and-byok` (split, with new `ops-workspace-cmk-eventhouse`) and `dm-mirror-snowflake`. Recorded conflicts: the other four, rows kept `unconfirmed`.
- [x] **AC4.** `python -m pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q` passes, and so do the documentation contracts.
  - Evidence: 276 passed; `tests/test_documentation_contracts.py tests/test_maintenance_contract.py` 194 passed; `mkdocs build --strict` exit 0; all 15 check runs on PR #234 head f76071b succeeded.
- [x] **AC5.** `metadata.cutoff` and `verified_on` are moved to the walk date. `docs/validation/fabric-capability-audit.md` records the walk under its "Monthly recheck procedure" (line 464). Any new row with no owning doc is listed as a gap in `fabric-capability-ownership.md`, not silently assigned.
  - Evidence: both dates are `2026-12-15`; the audit has "Source-universe walk (2026-12-15)" and a "Recheck log" under the monthly recheck procedure; the ownership page has "Rows without an owning page (2026-12-15 walk)" listing 79 rows with no page and 23 with a page.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Roadmap section | enumerate / keep `not-enumerated` | **Keep `not-enumerated`**: roadmap entries aren't availability proof, as the matrix itself records. |
| 2 | Published-site comparison section | in scope / out | **Out of scope.** It is a site check, not a source of capabilities. Leave it `partial` with that reason. |
| 3 | New rows without docs | write docs now / record as gaps | **Record as gaps** in the ownership page. Writing feature docs is separate work. |
| 4 | Execution | session / orchestrated | **session**, `max_lanes: 4`. Research only: no capacity and no tenant changes. |
| 5 | Lane agents and scratch path (2026-12-15, at plan approval) | `implementer` in worktrees writing to `temp/matrix-walk/` / `general-purpose` agents writing to `temp/capability-matrix-enumeration/` | **`general-purpose` on Sonnet, no worktree isolation, scratch in `temp/capability-matrix-enumeration/`.** The kit's `implementer` agent has no web or Learn tools, and the kit's scratch rule is `temp/<prp-name>/`. Items 1-4 produce no commits. |
| 6 | Stage corrections on rows that sit in demo bundles (2026-12-15, mid-flight) | extend scope and fix the bundles / hold the corrections and open an issue | **Extend scope.** Item 5 also edits the walkthrough README and TEST_PLAN and the `local_validation.py` coverage map of three bundles (`intelligence/05-data-agents-operations-agent`, `intelligence/03-eventhouse-operations-security`, `data-movement/07-operational-databases-hub`), plus the group row lists on two use-case pages, because the bundles' own contract tests fail when a row's stage changes or a row is retired. |
| 7 | Monthly feature-summary blogs (2026-12-15) | read through a browser / leave partial | **Left partial.** Every blog host returned HTTP 403 to automated requests, and auto mode refused a browser-driven read. The section stays `partial` with that reason; a browser pass needs the owner's go-ahead. |

## Context manifest (curated codebase intelligence)

### Files that matter
- `docs/validation/fabric-capability-coverage.yaml` (about 11,200 lines):
  - `metadata.source_universe` is a list of `{section, lane, status, read, open}`.
  - `capabilities` holds 459 rows (457 when this PRP was written; re-measured 2026-12-14).
  - `metadata.enums`, `exclusions`, `dedup_rules` and `counts` must stay consistent with the rows.
- `tests/test_fabric_capability_coverage.py` (690 lines): schema, enum, completeness, destination and counts checks. Read it before adding rows.
- `docs/validation/fabric-capability-audit.md`: the audit narrative and the monthly recheck procedure.
- `docs/validation/fabric-capability-ownership.md`: owner per area.
- `docs/features/whats-new.md`: where release-tracker vs Learn conflicts are recorded.

### Patterns to match
- An existing `enumerated` section in `metadata.source_universe` shows the expected `read:` detail: which landing page, and which child pages were fetched.
- Existing rows in the same area show row shape: id key, `status` from `metadata.enums`, an official URL, the owner doc and the walkthrough path.

### Conventions
- Status comes from Learn's own label (GA, preview, deprecated). A tenant-settings "(preview)" label conflicting with a GA article is recorded as a conflict, not resolved by guessing.
- One row per leaf capability, following `metadata.dedup_rules`. Merged duplicates are recorded under `dedup_merges`.

### Gotchas
- Search excerpts are not reading the article. An `enumerated` claim requires fetching the full page, with `microsoft_docs_fetch` or equivalent.
- Power BI "what's new" landing URLs have returned 404 before. Record the working URL actually used.
- Keep the YAML stable. Append rows in the section's existing order, and don't reformat the file, which would make the diff unreadable.

### External references
- Fabric documentation root: https://learn.microsoft.com/fabric/
- Fabric release plan and tracker: https://learn.microsoft.com/fabric/release-plan/
- The `open:` notes on each partial section list the specific child articles to fetch.

## Implementation blueprint
The items are parallel [P] by section group. Each lane returns its rows and section updates as a patch file; the orchestrator applies them one at a time to the single YAML, because it is a shared file.

### Item 1: Data movement and databases [P]
- Sections: "Data Factory, connectors, migration"; "Databases and mirroring"; "Data Engineering"; "Data Warehouse and SQL analytics endpoint".
- Owned output: `temp/matrix-walk/item1.yaml` (proposed rows, exclusions and section status) plus `temp/matrix-walk/item1-sources.md`.

### Item 2: Real-Time Intelligence and AI [P]
- Sections: RTI Activator, Real-Time Dashboards, Maps, Eventhouse; Data agents; Fabric MCP; Fabric Apps.
- Owned output: `temp/matrix-walk/item2.*`.

### Item 3: OneLake, governance and security [P]
- Sections: OneLake (analytics-facing); OneLake security; Domains, endorsement, tags, metadata scanning, protection policies, DLP, Fabric policies; External data sharing; Networking and security.
- Owned output: `temp/matrix-walk/item3.*`.

### Item 4: Administration, DevOps, summaries and conflicts [P]
- Sections: Administration; DevOps; Official monthly summaries; plus the six AC3 conflicts.
- Owned output: `temp/matrix-walk/item4.*`.

For Items 1-4:
- Must NOT touch: the YAML itself (the orchestrator applies the patches) and any other repo file.
- Acceptance criteria: every child article listed in the sections' `open:` notes is fetched and accounted for. Each proposed row passes a dry validation against the test's schema helpers.

### Item 5: Apply, reconcile and document (sequential)
- Deliverable: apply the four patches to the YAML, update counts, the audit and ownership pages, `whats-new.md` conflicts and a CHANGELOG line.
- Owned files: `docs/validation/fabric-capability-coverage.yaml`, `fabric-capability-audit.md`, `fabric-capability-ownership.md`, `docs/features/whats-new.md`, `CHANGELOG.md`. Added by clarification 6: the README, TEST_PLAN and `local_validation.py` of the three named demo bundles, `docs/use-cases/commercial-healthcare-operations.md`, `docs/use-cases/manufacturing-predictive-maintenance.md`, and the row count in `README.md`.
- Depends on: Items 1-4.
- Acceptance criteria: AC1-AC5.

## Validation gates
- `python -m pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q`
- `python -m pytest tests/test_documentation_contracts.py --noconftest -q`
- `uv run --with-requirements requirements-docs.txt python -m mkdocs build --strict --site-dir temp/site`

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | (research, no branch) | sonnet | report in: all 4 sections enumerated from five toc.json files (about 1,320 leaf URLs; 249 per-source connector pages accounted for by connector-overview; 1 URL 404); 44 new rows, 1 correction, 21 exclusions, 9 conflicts; agent validation OK apart from cutoff date; patch applied and tested in 6746eda | 2026-12-15 |
| 2 | merged | (research, no branch) | sonnet | round 2 in: all 7 sections enumerated from RTI, apps and data-science toc.json (292 leaf pages downloaded and parsed for title and stage banner, not read line by line); 28 new rows, 9 corrections, 25 exclusions, 7 conflicts; agent validation OK; patch applied and tested in 6746eda | 2026-12-15 |
| 3 | merged | (research, no branch) | sonnet | round 2 in: all 5 sections enumerated from security and onelake toc.json; 11 new rows, 1 correction, 15 exclusions, 6 conflicts; agent validation OK at cutoff 2026-12-15; patch applied and tested in 6746eda | 2026-12-15 |
| 4 | merged | (research, no branch) | sonnet | round 3 in: Administration enumerated from admin and enterprise toc.json (43 more pages), DevOps enumerated, six AC3 verdicts; 20 new rows, 5 corrections, 15 exclusions, 4 conflicts; validator 0 problems. Monthly summaries: blogs HTTP 403 via fetch; browser attempt refused by auto mode, section stays partial with that reason; patch applied and tested in 6746eda | 2026-12-15 |
| 5 | merged | feat/capability-matrix-enumeration | opus (orchestrator) | 6746eda: coverage and demo contracts 276 passed; documentation and maintenance contracts 194 passed; mkdocs build --strict exit 0; ruff clean on the edited scripts. One lane-2 correction rejected on re-read, two kept unconfirmed, one duplicate row dropped. PR CI pending | 2026-12-15 |

## Completion note (filled at ship)

**Shipped 2026-12-15.** PR #234 (draft until the owner merges; merging publishes the docs site). Commits on `feat/capability-matrix-enumeration`: 9f80c7a (start), 6746eda (matrix, docs, bundles, evidence), f76071b (execution state). CI: all 15 check runs on f76071b succeeded. Nothing was executed in Fabric.

**Result.** 18 of the 20 partial sections enumerated; matrix 459 to 561 rows; 76 exclusions added; 5 stage corrections applied; 26 conflicts recorded; cutoff 2026-12-15.

**Deviations from the blueprint.**
- Items 1-4 ran as `general-purpose` agents without worktrees and wrote to `temp/capability-matrix-enumeration/` (clarification 5). They produced no commits, so their rows read `merged` when their patch was applied in Item 5.
- Lanes 2, 3 and 4 needed two or three rounds each, because the first round left linked pages unread. The table of contents (`toc.json`) turned out to be fetchable by plain HTTP and became the child list.
- Lanes 1 and 2 parsed leaf pages by script for title and stage wording; they did not read them line by line. The audit and the section `read` notes say so.
- Item 5 was done by the orchestrator, not a dispatched implementer, and its scope grew to three demo bundles, two use-case pages and the README row count (clarification 6).
- The lane evidence was committed under `validation/capability-matrix-walk-2026-12-15/`, which the blueprint did not plan.
- Lane proposals overridden at apply time: `ops-workspace-ip-firewall` and `ops-extensibility-toolkit` kept `unconfirmed` (the only basis was a missing label); `intel-data-agent-alm-git-deployment` kept `ga` (the quoted evidence is not on the live page); `ops-capacity-multi-geo` dropped as a duplicate of `ops-multi-geo`.
- `scripts/ci_parity.py` does not exist in this repo, so the CI parity step was skipped.

**Descoped.** Nothing was descoped. Left open by decision or by a block: the monthly feature-summary blogs (HTTP 403; clarification 7), the published-site section (clarification 2) and the roadmap (clarification 1).

**Follow-ups.** Issue #235: the blog read, feature pages that now contradict the matrix, pages or demos for the 102 new rows, the open conflicts, and the seven already-enumerated sections that still have unread sub-articles.
