# Data-movement demo scripts

Python helpers for the data-movement demo bundle of the Microsoft Fabric capability refresh. Walkthroughs live in `docs/tutorials/capability-refresh/data-movement/`. **Not executed in Fabric (as of 2026-12-04).**

| # | Directory | Walkthrough |
|---|---|---|
| 01 | `copy-job-incremental-cdc/` | `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md` |
| 02 | `mirroring-database-sources/` | `docs/tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md` |
| 03 | `mirroring-catalog-and-open/` | `docs/tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md` |
| 04 | `dataflow-gen2-authoring/` | `docs/tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md` |
| 05-08 | `migration-assessment/`, `pipelines-orchestration-gateways/`, `operational-databases-hub/`, `apps-writeback/` | added by a parallel lane (see the bundle index) |
| 09 | `event-triggers-schema-checks/` | `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/README.md` (also holds `event_rules.py`) |

Each group directory contains `preflight.py`, `generate_sample_inputs.py`, `local_validation.py`, `cloud_smoke.py` and `sample_inputs/README.md`.

## Contract

- Python 3.11.5 or later, standard library plus existing project dependencies (`azure-identity` is imported lazily, only by `cloud_smoke.py --execute`). No new dependencies.
- No module makes a network call on import. `preflight.py`, `generate_sample_inputs.py` and `local_validation.py` never use the network at all.
- `generate_sample_inputs.py` is seeded and deterministic, writes to `--out` (default `sample_inputs/generated/`, git-ignored), contains no PII, and requires `FABRIC_POC_HASH_SALT` (any non-secret demo value).
- `local_validation.py` is a **simulation** of expected results, clearly labelled; a pass is not evidence of Fabric behavior.
- `cloud_smoke.py` is a dry-run unless `--execute` is given together with `--scope-file` naming the approved workspace, capacity and budget. Polling and retries are bounded, state changes need explicit scope flags, and deletion needs `--confirm-delete` plus exact ids (never wildcards). Each REST endpoint is cited to its Microsoft Learn page in the script.

## Quick start (per group, from the repository root)

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/<group>/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/data-movement/<group>/local_validation.py --inputs <out-dir>
python scripts/demos/fabric-capability-refresh/data-movement/<group>/preflight.py          # fails cleanly without configuration
python scripts/demos/fabric-capability-refresh/data-movement/<group>/cloud_smoke.py        # dry-run, no network
```

Use a scratch `<out-dir>` such as `temp/data-movement-<NN>` (git-ignored).

## Lint

```bash
uv run ruff check scripts/demos/fabric-capability-refresh/data-movement/ --config pyproject.toml
```
