# Analytics capability-refresh demo scripts

Runnable material for the analytics bundle. Walkthroughs live in `docs/tutorials/capability-refresh/analytics/<NN>-<group>/`.

**Not executed in Fabric (as of 2026-12-04).** Local scripts are pandas simulations of documented rules; they are not Fabric execution.

## Layout (per group)

| File | Purpose |
|---|---|
| `preflight.py` | Offline check of env/config (`FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_SKU`, `FABRIC_REGION`, `FABRIC_DEMO_CONFIRMED`, group extras). Exit 1 with a message when anything is missing. No network. |
| `generate_sample_inputs.py` | Seeded, deterministic synthetic inputs; `--out` defaults to `sample_inputs/generated/` (self-ignoring). No PII. |
| `local_validation.py` | Local simulation assertions over the generated inputs. Exit non-zero on failure. |
| `cloud_smoke.py` | Dry run by default. `--execute` needs `--scope-file`; `--execute --cleanup` deletes only ids recorded in the ledger. |
| `notebook_source.py` | Fabric notebook source (import in the portal; not run locally; needs Spark). |
| `sample_inputs/README.md` | Generation recipe. |

Groups: `lakehouse-schemas-shortcuts-maintenance`, `spark-runtime-compute-performance`, `notebook-portability-authoring`, `materialized-lake-views` (01 to 04); `onelake-open-formats-interop`, `warehouse-development-recovery`, `warehouse-performance-sql-endpoint`, `semantic-models-direct-lake-reports` (05 to 08, written by the parallel lane); `warehouse-security-openrowset-search`, `table-health-mlv-files-hot-cache` (09 and 10; standard library only, `local_validation.py` needs no pandas).

## Quick start (repository root)

```bash
python scripts/demos/fabric-capability-refresh/analytics/<group>/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/analytics/<group>/local_validation.py --inputs <out-dir>
python scripts/demos/fabric-capability-refresh/analytics/<group>/preflight.py --config <config.json>
python scripts/demos/fabric-capability-refresh/analytics/<group>/cloud_smoke.py
```

## Rules

- No module makes a network call on import. `azure-identity` is imported lazily and only for `--execute`.
- REST endpoints in `cloud_smoke.py` are limited to ones verified in Microsoft Learn; each op prints its doc URL. Anything else is printed as a portal step.
- Never run `--execute` without an approved scope file naming workspace, capacity, budget, approver and expiry.
- Python 3.10/3.11 compatible; standard library plus project dependencies only.
