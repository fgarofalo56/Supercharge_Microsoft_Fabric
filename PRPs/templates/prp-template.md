---
name:                  # must equal this file's name without .md
status: backlog        # backlog | active | blocked | shipped | abandoned  (the folder under PRPs/ must match: blocked lives in backlog/ or active/)
priority: P2           # P0 | P1 | P2 | P3
order: 1               # integer; lower runs first within a priority
depends_on: []         # inline list of PRP names that must be shipped first, e.g. [acc-09, ci-honesty]
review: none           # required | none | auto  (required = one reviewer pass, approve unless blocking; auto = ask `python -m acc_route decide --kind needs_review`, fail-safe to required)
orchestrator_model: opus
implementer_model: sonnet
created:               # YYYY-MM-DD
# Optional keys, add when they apply: blocked_by: <text> (REQUIRED when status is blocked; quote values containing #),
# issues: [123, 124], started: YYYY-MM-DD, shipped: YYYY-MM-DD (REQUIRED when status is shipped),
# pr: 123 (or a URL), branch: <name>, allow_parallel: true
---

# PRP: <feature name>

## Goal
<one paragraph: what ships, for whom, why now>

## Acceptance criteria
<measurable, testable outcomes — Given/When/Then where useful>
- [ ]

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
|   |          |                 |          |

## Context manifest (curated codebase intelligence)

### Files that matter
<path — why it matters>

### Patterns to match
<path:lines — what it demonstrates; the implementer copies THIS style>

### Conventions
<naming, error handling, test structure — as practiced, verified by reading>

### Gotchas
<footguns, load-bearing hacks, version constraints, deprecated patterns present in the code that must NOT be copied>

### External references
<specific doc URLs and sections, never "see the docs">

## Implementation blueprint
<ordered work items, each self-contained. Items sharing no files and no dependency edge are parallel candidates — mark them [P].>

### Item 1 — <name>  [P?]
- Deliverable:
- Owned files (may edit):
- Must NOT touch:
- Depends on: <none | item #>
- Acceptance criteria:
- Pattern references: <from manifest>

## Validation gates
<the exact commands that define done — default `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`, plus feature-specific checks (manual QA steps, migration dry-runs). Forward slashes are deliberate: implementer and verifier run this through bash, which eats backslashes and exits `127`. The full suite runs in CI.>

## Definition of Ready check
- [ ] Every item has owned files declared
- [ ] Every item has acceptance criteria and pattern references
- [ ] Gates are executable commands, not intentions
- [ ] All clarification questions are decided, not guessed

## Execution state
<one row per blueprint item; the orchestrator updates it at every transition and runs `prp_index.py build`. Status: todo | in-progress | verifying | review | merged | blocked | descoped>

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | todo | | | | |

## Completion note (filled at ship)
<date, merged commits, deviations from blueprint + why, descoped items, follow-ups>
