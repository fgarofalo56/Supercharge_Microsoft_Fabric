# Test plan: Operations 09: Safe public sharing

!!! warning "Not executed in Fabric (as of 2026-12-14), apart from the read-only assessment"
    The portal steps were not executed in Fabric. The local steps run a **simulation** in plain Python. The read-only assessment ran on 2026-12-14; see [Live evidence (2026-12-14)](../../../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14). No result from it is recorded in this plan.

> **Bundle:** [Operations](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 2

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/generate_sample_inputs.py --out temp/operations-09
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/local_validation.py --inputs temp/operations-09
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_scanner.py scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/fixtures/over_wide
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_scanner.py scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/fixtures/governed
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/preflight.py
python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py
python -m pytest tests/test_demo_deploy_exposure_scanner.py --noconftest -q
```

Expected output and exit codes:

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/operations-09` | `wrote 3 files (... bytes) to temp/operations-09`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/operations-09` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-14)`; 2 lines starting `PASS`; `PASS  README mentions all 2 row ids`; last line `2/2 simulated rows checked, 0 portal-only rows, 0 failure(s)`; exit 0 |
| `exposure_scanner.py` on `fixtures/over_wide` | one `BLOCK` line per planted column and kind; last line `FAIL: 18 blocking finding(s)`; exit 1 |
| `exposure_scanner.py` on `fixtures/governed` | only `note` lines for structural hidden columns; `PASS: no blocking findings`; exit 0 |
| `exposure_sweep.py` | `SUMMARY: 5 embed code(s): 1 exposed, 1 clean, 3 schema unavailable`; exit 1 |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` followed by one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |
| `pytest tests/test_demo_deploy_exposure_scanner.py` | all tests pass, including the repo-wide scan of every committed TMDL model |

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1. A scan input that is empty, has no tables or cannot be parsed prints `ERROR: cannot scan (this is NOT a clean result)` and exits 2.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result; record `observed differently` or `not offered in this tenant` rather than skipping. Detailed steps are in the [README](README.md).

- [ ] **P-01** `ops-publish-to-web-embed-code-governance`: the Publish to web setting state (enabled or not, scoped to a group or not) and the embed-code list can be read without changing anything; when tenant-level Private Link blocks public access the setting is unavailable. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `ops-pre-publish-model-review`: a model exported to TMDL and scanned lists its sensitive column names and person-level keys; a hidden column is reported. Outcome: ____ (observed / observed differently / not offered)

**Denied-access check (required).** Repeat the read in P-01 as a user who is not a Fabric administrator and confirm the denial:

- [ ] A user without the required role is denied or does not see the setting or the embed codes (expected: the portal hides the page or returns access denied; the API returns HTTP 401 or 403, which `cloud_smoke.py --assess` prints as `needs admin`).
- [ ] The denied user did NOT gain access by any workaround (no permission was granted to make the test pass).

**Rollback check.**

- [ ] No setting was changed and no embed code was deleted during this plan.

## 3. Cloud smoke test

**Not executed in Fabric (as of 2026-12-14), apart from the read-only assessment, which ran** (see [Live evidence](../../../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14)). No result table is filled in for this section.

Prerequisites before anyone runs it:

- Written approval (who, when, ticket). The assessment is read-only, but it reads tenant administration data.
- `python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/preflight.py` exits 0.
- A signed-in identity; a Fabric administrator for the admin reads.

Procedure: `python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py --assess`, then optionally `exposure_sweep.py --assess --admin`. There is no mutating step; `--execute` refuses. Manual checks after the run: confirm the outputs contain no secret before sharing, and record which steps printed `needs admin` or `unavailable`.

Result table (fill in when someone with approval executes it):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
