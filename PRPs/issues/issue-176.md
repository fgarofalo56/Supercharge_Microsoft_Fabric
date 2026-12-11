# Issue #176: Tear down demo-pack cloud resources after 2026-12-04

**Severity**: Medium (ongoing cost, plus live read-only credentials to demo buckets; no customer data involved)
**Investigated**: 2026-12-11
**Reporter**: fgarofalo56
**Type**: Operational follow-up (not a code defect)

> This repo is public. Resource names, IDs, account details and billing details are kept in the operator's
> private files (`temp/innovation-demo/act1/resources.env`, `storyline/ids.txt`, `followups.md`) and are not repeated here.

## Summary

The demo session was a week ago, and every resource the demo pack created is still live. That covers the external
buckets and their read-only identities on AWS, GCP and Azure, the Databricks demo schema, the Snowflake demo
database with its service user, the SharePoint demo site, the storyline Fabric workspace with its mirrors and an
Activator, the Copilot Studio pay-as-you-go plan, and the shared F64. The private teardown script exists and its dry
run is clean, but running it as written would report success even where a cloud CLI is signed out. Two of the
issue's checklist items also have to be narrowed so they don't break the Demo Hub, which shipped after the issue was
written.

## Current state (measured 2026-12-11, read-only)

| Resource | State | Evidence |
|---|---|---|
| Integration worktree (issue comment) | **Already removed** | `git worktree list` no longer shows it. PR #175 merged 2026-12-02. |
| Remote branch `prp/innovation-program-demo-pack` | Still on origin, fully merged into `main` | `git merge-base --is-ancestor` |
| Azure demo RG (demo tenant, holds the PAYG billing plan) | Exists | `az group exists` returns true |
| Azure ADLS demo RG (secondary subscription) | Exists | `az group exists` returns true |
| GCP demo project | ACTIVE | `gcloud projects describe` |
| AWS demo bucket and IAM user | **Unknown**: the CLI session has expired | `aws sts get-caller-identity` fails with "session has expired" |
| Storyline workspace `Demo - Appointment Reminder Pilot` | Exists. 16 items, including 2 mirrors, 1 Activator (Reflex), 1 pipeline, a data agent and the staging LH/WH | Fabric REST `GET /workspaces/{id}/items` |
| Snowflake mirror in the storyline workspace | Paused | `getMirroringStatus` returns `Paused` |
| Orphan mirror/SQL endpoints listed in `storyline/leftovers.txt` | **Already gone** (404) | Fabric REST `GET /items/{id}` |
| Other three `Demo - *` workspaces (Command Center, PBI Usage, Veteran Access Explorer) | Exist and **are linked from the published Demo Hub** | `demo-hub/src/data/demos.ts` (slugs `program-command-center`, `pbi-usage-adoption`, `veteran-access-explorer`) |
| Shared demo F64 | **Active, F64**. It hosts 68 workspaces, the whole Demo Hub estate included | Fabric REST `GET /capacities`, `GET /workspaces` |
| Snowflake and Databricks demo objects; SharePoint group | Not probed. Both platforms need the operator's browser session (passkey / AADSTS500011) | Known gotchas in the innovation-program memory |

## Root Cause Analysis (5 Whys)

**Problem**: Paid, credential-bearing demo resources are still live seven days after the demo.

**Why 1**: The teardown script and the manual steps were never run.
**Why 2**: The teardown can't run unattended. It needs live operator sign-ins on five platforms (AWS, GCP, Azure in
two tenants, Snowflake by passkey, Databricks by browser) plus portal-only steps (PPAC billing plan, M365 recurring
billing, Fabric workspace).
**Why 3**: The script was written for a "dry run, then `--yes`" flow, and its `run()` helper swallows every failure
(`|| echo "(failed/absent, continuing)"`). A signed-out CLI therefore looks the same as an already-deleted resource.
With the AWS session expired today, `--yes` would print a clean-looking run and leave the bucket and user in place.
**Why 4**: Nothing verifies the result afterwards. The script is fire-and-forget (`az group delete --no-wait`), and
there is no post-check that each resource is gone.
**Why 5 (root cause)**: The teardown was designed as a single destructive script, not as
**preflight (auth on every cloud) → delete → verify absent**. It also predates the Demo Hub, so the issue's checklist
("delete `Demo - *` items", "scale the capacity down or pause it") no longer separates demo-pack-only resources from
resources the published hub depends on.

## Findings

| Finding | Evidence |
|---|---|
| Root cause | `temp/innovation-demo/teardown.sh` `run()` swallows errors, has no auth preflight and no post-verify (private, gitignored) |
| Contributing: scope drift | 3 of the 4 `Demo - *` workspaces are now Demo Hub entries (`demo-hub/src/data/demos.ts` near lines 1154, 1191 and 1227). Only `Demo - Appointment Reminder Pilot` belongs to the demo pack alone. |
| Contributing: shared capacity | The F64 is the Demo Hub's capacity (68 workspaces). The repo's own close-out is `scripts/demo_deploy/capacity.py::close_out()`, which scales to F16. `hub.py` never scales or suspends. |
| Contributing: manual-only steps | Fabric workspace and connections, PPAC billing plan, M365 recurring billing on two trials, Databricks `DROP SCHEMA` in the SQL editor, Snowflake SQL in Snowsight if the CLI login fails |
| Ordering hazard | The Snowflake `DROP DATABASE` / `DROP USER` before the Fabric mirror is deleted leaves a mirror erroring against a missing source. Delete the storyline workspace (which removes both mirrors and the Activator) first. |
| Billing deadline | The trial recurring-billing items in the private `followups.md` must be switched off **before 2026-12-31** |
| Impact scope | Cost (F64 Active, PAYG meter, idle warehouse), plus live read-only access keys (S3 IAM user, GCS HMAC, Azure SAS, Snowflake key-pair user). All data is synthetic or public. |
| Related | `temp/innovation-demo/teardown.sh`, `followups.md`, `act1/resources.env`, `storyline/ids.txt` (all private); `scripts/demo_deploy/capacity.py`; `demo-hub/src/data/demos.ts` |

## Solution Options

| Option | Approach | Pros | Cons |
|---|---|---|---|
| A | Run `teardown.sh --yes` as-is, then do the portal steps by hand | Fastest | Silent false success on signed-out CLIs; no proof that anything is gone; wrong order for Snowflake |
| B | **Phased runbook**: (1) operator signs in to each CLI; (2) a preflight script checks every identity; (3) delete the storyline workspace and its `fabric-demo-*` connections over Fabric REST; (4) run `teardown.sh --yes`; (5) Databricks, Snowflake, PPAC and M365 billing steps with the operator in the browser; (6) a verify script asserts each resource is absent; (7) capacity close-out | Proves every deletion; keeps the Demo Hub intact; correct ordering; each phase can be retried | More steps; needs the operator present for sign-ins |
| C | Rewrite the teardown as a tracked `scripts/demo_deploy` subcommand | Reusable for future demo packs | Puts demo-specific resource handling in a public repo; over-engineered for a one-off |

**Chosen**: Option B. It fixes the root cause (no preflight, no verification) without touching public code, and it
narrows the checklist so the published Demo Hub keeps its three workspaces and its capacity.

## Scope

**In scope**

- A private preflight script, `temp/innovation-demo/teardown_preflight.sh`, that fails loudly when a CLI is signed
  out (`aws sts get-caller-identity`, `gcloud auth list`, `az account show` for both subscriptions, the `snow`
  connection test).
- Patch `teardown.sh` (private) so it reports a failure as FAILED rather than "absent", and exits non-zero when any
  step fails.
- Delete the storyline workspace `Demo - Appointment Reminder Pilot` and the `fabric-demo-*` connections over Fabric
  REST, **before** the Snowflake and Databricks drops.
- `teardown.sh --yes`, then the manual Databricks, Snowflake and SharePoint fallbacks if needed.
- PPAC: delete the Copilot Studio PAYG billing plan (or confirm it went with the RG).
- M365 admin: turn off recurring billing on both trials before 2026-12-31 (the operator's own sign-in).
- A private verify script, `temp/innovation-demo/teardown_verify.sh`, that checks every resource is absent. Its
  output is kept in `temp/innovation-demo/evidence/teardown/`.
- Capacity: apply the operator's chosen action (see Open decisions).
- Delete the merged remote branch `prp/innovation-program-demo-pack`.
- Delete `%USERPROFILE%\fabric-demo-secrets` (the operator does this; Claude never reads it).
- Close #176 with a neutral comment that has no IDs, names or billing details.

**Out of scope**

- The three `Demo - *` workspaces the Demo Hub links to (Command Center, PBI Usage, Veteran Access Explorer). They stay.
- The Tutorial 57 Databricks workspace and its `better_together` catalog. Only `pilot_ref` is dropped; the `retail_*`
  schemas are never touched.
- The broken Tutorial 57 mirror refresh (a separate decision, already recorded).
- Pause or resume automation for the hub capacity (#197 territory).

## Decisions (operator, 2026-12-11)

1. **Capacity**: scale the F64 to F16 with `close_out()`, the repo's standing close-out. Don't suspend it; the Demo Hub stays reachable.
2. **Storyline workspace**: export the item definitions to private `temp/innovation-demo/storyline/export/` first, then delete the workspace.
3. **Teams trials**: turn off recurring billing on both trials, the demo tenant's and the secondary tenant's, before 2026-12-31.

## Execution (2026-12-11)

Everything was run the same day, and the private evidence is in `temp/innovation-demo/evidence/teardown/`.
`teardown_verify.sh` reports **0 problems**: every external resource is absent, and the three Demo Hub
workspaces are still there.

| Step | Result |
|---|---|
| Export the storyline workspace (8 item definitions) | Done (private `storyline/export/`) |
| Delete the storyline workspace and the 5 `fabric-demo-*` connections | Done; GET returns 404 |
| Delete the Azure demo RGs, both tenants (the PAYG billing plan included) | Done; `az group exists` returns false |
| GCP bucket, HMAC keys, service account, project | Done; project in its deletion grace period |
| Databricks `pilot_ref` schema | Dropped in the SQL editor; `retail_*` schemas untouched |
| Snowflake database, warehouse, service user and role | Dropped in Snowsight with the operator's passkey session; the SHOW queries return 0 rows |
| AWS bucket and read-only IAM user (key + inline policy) | Done after the operator's `aws login` |
| SharePoint demo M365 group | Deleted (soft-deleted for 30 days) |
| Demo-tenant trial recurring billing | Set to cancel at term end. The UI reported an error, but the product panel confirms the cancellation is scheduled. |
| Capacity | F64 → F16 with `capacity.close_out()`, still Active |
| Merged remote branch | Deleted |
| Local demo secrets folder | Deleted without being read |
| `teardown.sh` | Patched: failures are now reported as FAILED and the script exits non-zero |
| Secondary-tenant trial recurring billing | Already set to cancel at term end (an earlier attempt that reported an error had in fact succeeded); confirmed in the product panel |

**Miss found after execution:** the private Demo Hub app (gitignored, outside this repo's tracked `demo-hub/`)
had a `pilot` KPI connector and demo entry that pointed at the storyline workspace, so hub redeploys failed with
"Semantic model ... was not found". The investigation only checked the tracked `demo-hub/src/data/demos.ts`. The
pilot connector, demo, journey, KPI strip and catalog entry were removed from the private hub (tests, lint and build
green) and the hub was redeployed with `rayfin up` on operator approval (runtime and connectors steps: success). Next time, grep **every** hub source (including private
app copies and their `rayfin.yml`) for the workspace id before deleting a workspace.

Lessons: the admin center's "couldn't cancel" error can be false, so re-open the product panel to confirm.
Git Bash mangles ARM resource IDs (`/subscriptions/...`) passed to `az --ids`, so set `MSYS_NO_PATHCONV=1`
before calling `scripts/demo_deploy/capacity.py`.

## Affected Files

- `temp/innovation-demo/teardown.sh`: patched (private, gitignored)
- `temp/innovation-demo/teardown_preflight.sh`: new (private)
- `temp/innovation-demo/teardown_verify.sh`: new (private)
- `temp/innovation-demo/evidence/teardown/`: run evidence (private)
- No tracked source changes. This file is the only tracked artefact.

## Verification

- The preflight prints one OK identity per platform before any deletion.
- The verify script reports every resource ABSENT: S3 `head-bucket` 404, IAM `get-user` NoSuchEntity, both
  `az group exists` false, the GCP project in DELETE_REQUESTED, Fabric GET of the workspace 404, Snowflake
  `SHOW DATABASES LIKE` empty, Databricks `SHOW SCHEMAS LIKE 'pilot_ref'` empty, Graph GET of the group 404.
- The Demo Hub's three demo workspaces still resolve over Fabric REST after the teardown.
- Capacity GET shows the chosen SKU and state.

## Confidence

8/10. Every resource state above was measured except AWS (CLI signed out), Snowflake, Databricks and SharePoint,
which need the operator's sessions. The remaining risk is in the portal-only billing steps, which can't be verified
from the CLI.
