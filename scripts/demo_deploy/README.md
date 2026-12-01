# demo_deploy

Deploys a use case as a working Fabric demo from the operator machine, entirely
through REST (never from inside a notebook; the tenant's Private Link blocks
Spark-to-Fabric-API calls). It creates workspace `UC - <Title>`, three
lakehouses, notebooks, a bronze -> silver -> gold pipeline, a Direct Lake (on
SQL) semantic model, a PBIR report and a published lakehouse Data Agent. Re-runs
update definitions in place.

## Setup

```bash
export DEMO_TENANT_ID=<tenant guid>
export DEMO_CAPACITY_ID=<Fabric capacity guid>            # workspace assignment
export DEMO_CAPACITY_RESOURCE_ID=<ARM resource id>        # scale / resume only
export FABRIC_POC_HASH_SALT=<any non-empty local value>   # required for generation
az login --tenant "$DEMO_TENANT_ID"
```

No secrets are used; auth is the interactive `az` login. Validation and model
column discovery need `pyodbc` plus ODBC Driver 18 (imported lazily; CI does not
need them). No IDs are stored in the repo.

## Usage

```bash
python -m scripts.demo_deploy list
python -m scripts.demo_deploy deploy casino --dry-run   # plan only, no Azure calls
python -m scripts.demo_deploy deploy casino
python -m scripts.demo_deploy validate casino           # or: validate --all
```

`validate` prints: use case | pipeline | gold rows | model refresh | DAX | report | agent.

## Manifests

One YAML per use case in `usecases/`, documented in `usecases/_schema.yaml` and
validated by `manifest.py` (record counts are capped at `MAX_FACT_ROWS`, at least
`MIN_FEWSHOTS` agent few-shots are required).

Capacity: build at `F64`; close out with `capacity.close_out()` which scales to
`TARGET_SKU_AT_CLOSE` (`F16`).
