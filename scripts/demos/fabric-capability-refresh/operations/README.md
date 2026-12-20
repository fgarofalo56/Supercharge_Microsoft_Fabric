# Operations demo scripts

Python helpers for the operations demo bundle of the Microsoft Fabric capability refresh. Walkthroughs live in `docs/tutorials/capability-refresh/operations/`. **Not executed in Fabric (as of 2026-12-04).**

| # | Directory | Walkthrough |
|---|---|---|
| 01 | `capacity-surge-cost/` | `docs/tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md` |
| 02 | `governance-catalog-policies/` | `docs/tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md` |
| 03 | `onelake-data-security/` | `docs/tutorials/capability-refresh/operations/03-onelake-data-security/README.md` |
| 04 | `network-isolation-and-keys/` | `docs/tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md` |
| 05-08 | `monitoring-and-audit/`, `devops-lifecycle/`, `extensibility-and-udf/`, `resilience-and-government-clouds/` | added by a parallel lane (see the bundle index) |
| 09 | `safe-public-sharing/` | `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/README.md` (also holds `exposure_scanner.py` and `exposure_sweep.py`) |
| 10 | `recovery-windows/` | `docs/tutorials/capability-refresh/operations/10-recovery-windows/README.md` (also holds `recovery_windows.py`) |

Each group directory contains `preflight.py`, `generate_sample_inputs.py`, `local_validation.py`, `cloud_smoke.py` and `sample_inputs/README.md`.

## Contract

- Python 3.11.5 or later, standard library plus existing project dependencies (`azure-identity` is imported lazily, only when `cloud_smoke.py` runs `--assess` or `--execute`). No new dependencies.
- No module makes a network call on import. `preflight.py`, `generate_sample_inputs.py` and `local_validation.py` never use the network at all and never change a tenant setting or grant a permission.
- `generate_sample_inputs.py` is seeded and deterministic, writes to `--out` (default `sample_inputs/generated/`, git-ignored), contains no PII, and requires `FABRIC_POC_HASH_SALT` (any non-secret demo value).
- `local_validation.py` is a **simulation** of expected results, clearly labelled (`PASS` simulated, `PORTAL` not simulated); it also checks that each walkthrough README mentions every row id of its group. A pass is not evidence of Fabric behavior.
- `cloud_smoke.py` is **read-only by default**:
  - no flags: prints the plan, no network;
  - `--assess`: read-only requests with the caller's own identity (add `--admin` for admin-only reads); a `403` is the expected role-negative result;
  - `--execute --scope-file <approved scope>`: the only mode that can change state, requires allowed actions and a recorded rollback file in the scope, and `--restore` replays the saved state. Groups 01 to 03 have no verified mutating REST operation, so `--execute` refuses and points to portal steps; group 04 can set the workspace network communication policy (both directions stated explicitly).
- Networking retry logic exists only in `network-isolation-and-keys/cloud_smoke.py` and the read-only helpers of groups 02 and 03 (bounded, 429/5xx only); the capacity group makes single attempts.
- Each REST endpoint is cited to its Microsoft Learn page in the script.

## Quick start (per group, from the repository root)

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/<group>/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/operations/<group>/local_validation.py --inputs <out-dir>
python scripts/demos/fabric-capability-refresh/operations/<group>/preflight.py          # fails cleanly without configuration
python scripts/demos/fabric-capability-refresh/operations/<group>/cloud_smoke.py        # read-only plan, no network
```

Use a scratch `<out-dir>` such as `temp/operations-<NN>` (git-ignored).

## Lint

```bash
uv run ruff check scripts/demos/fabric-capability-refresh/operations/ --config pyproject.toml
```
