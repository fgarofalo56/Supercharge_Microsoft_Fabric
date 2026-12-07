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

## Demo Hub (push-button)

`hub` deploys a profile of demo workspaces, writes a catalog from the deployed-state file and publishes the Demo Hub Fabric App. Full walkthrough: [Demo Hub on the docs site](https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/demo-hub/).

```bash
python -m scripts.demo_deploy hub up --capacity-id <capacity-id> --prefix "Demo - " --profile smoke --dry-run
python -m scripts.demo_deploy hub up --capacity-id <capacity-id> --prefix "Demo - " --profile smoke
python -m scripts.demo_deploy hub status --prefix "Demo - "
python -m scripts.demo_deploy hub down --prefix "Demo - " --yes   # deletes only recorded workspaces
python -m scripts.demo_deploy catalog --prefix "Demo - "          # regenerate the catalog JSON
```

Profiles are in `hub_profiles.yaml`; openFDA needs `--with openfda` (hours, about 400 GB). Exit code 3 means the publish needs a user identity (known limitation for service principals). State lives in `temp/demo_deploy/state/<prefix-slug>.json`. The capacity is never scaled or paused.

## Local notebook run (no Fabric)

```bash
FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run financial-fraud-detection
python -m scripts.demo_deploy local-run <id> [--count 2000] [--keep] [--only bronze|silver|gold]
```

Generates a small dataset on the host (`--count` records per generator key, into
`temp/demo-deploy-local/<id>/output`), then runs the manifest's bronze -> silver ->
gold notebooks inside a pinned container (Spark 3.5.3 + Delta 3.2.1 + Python 3.11,
the Fabric runtime 1.3 equivalent; `local/Dockerfile`) and checks every
`gold_tables` entry is non-empty. It stops at the first failing cell and prints the
notebook, cell index, the first 15 lines of the cell and the traceback. This catches
Spark-only bugs (unresolved or duplicate columns, shadowed builtins, Delta ZORDER
rules) in about 30-60 seconds instead of a 15-25 minute F64 cycle.

- Prerequisite: Docker. No Java or pyspark on the host. The first run builds the
  image (~1-2 GB download, a few minutes); it is tagged
  `demo-deploy-local:<hash of Dockerfile>` and rebuilt only when the Dockerfile
  changes. Delta jars are baked in and the container runs with `--network none`.
- The repo is mounted read-only; lakehouses live in `temp/demo-deploy-local/<id>/lakehouses`
  and are deleted after the run unless `--keep`. `--only <layer>` re-runs one layer on
  top of a previous `--keep` run (Delta tables on disk are re-registered).
- `--rerun` checks redeploy idempotency (AC1): after the first full run it rewrites every
  bronze/silver/gold table as an unpartitioned Delta table with one extra column (the
  layout a stale earlier deploy would leave), runs the chain again, and asserts the gold
  row counts equal the first run's. Every overwrite write in a manifest notebook needs
  `.option("overwriteSchema", "true")`; `tests/test_write_idempotency_contract.py` guards it.
  Not combinable with `--only`.
- Fidelity: each notebook runs with its layer lakehouse as default database, cwd and
  Hadoop working dir (so `Files/...`/`Tables/...` resolve), default table format Delta.
  `notebookutils`/`mssparkutils` are stubs (`fs`, `notebook.exit`/`getArgument` returning
  defaults, `runtime.context`; `credentials` raises "not available locally"). `%pip` and
  other magics are skipped with a warning. Not modelled: V-Order, Fabric-only Spark
  configs, OneLake/ABFS paths, Fabric AI functions.

## Manifests

One YAML per use case in `usecases/`, documented in `usecases/_schema.yaml` and
validated by `manifest.py` (record counts are capped at `MAX_FACT_ROWS`, at least
`MIN_FEWSHOTS` agent few-shots are required).

### Report spec (`report:`)

Optional top-level block; `report.py` turns it into a themed multi-page PBIR report
(dark navy `va` theme for ids starting `va-`, neutral `default` otherwise; each page
gets a title, subtitle, footer disclaimer and, with 2+ pages, a page navigator).
Without it, a 3-page default (Overview / Explore / Details) is derived from
`measures` and the `visual:` hints. Unknown types/keys, unknown measures, columns
whose table is not in `gold_tables`, missing roles or grid boxes outside the 12x12
grid raise `ManifestError`.

```yaml
report:
  theme: va                      # va | default
  pages:                         # 1-5, name matches [a-z0-9_]+
    - name: overview
      title: "Claims backlog command center"
      subtitle: "Pending and backlog across centers (synthetic)"
      visuals:                   # grid: [col, row, width, height] on 12x12
        - {type: kpi_row, measures: [Pending Claims, Backlog %], grid: [0, 0, 12, 2]}
        - {type: line, title: "Trend", x: tbl.month_start, y: [Pending Claims], grid: [0, 2, 8, 5]}
```

Measures are referenced by name, columns as `table.column`. Keys per type:
`kpi_row` measures; `card` measure; `line|area|column|bar|stacked_column|ribbon|waterfall|funnel|donut|treemap`
x, y, [legend, small_multiples, top_n]; `combo` x, columns, lines; `scatter` details, x, y,
[size, legend]; `gauge` value, [target, min, max]; `filled_map|map` (Azure Maps bubbles) location, value, [tooltips];
`decomposition_tree` analyze, explain_by; `key_influencers` target, explain_by; `table` columns,
[data_bars, color_scale]; `matrix` rows, values, [columns, color_scale]; `slicer` field,
[style]; `text` text, [size]. Every visual takes `grid` and optional `title`.
Accepted but currently ignored with a log warning: `small_multiples`, `data_bars`, slicer
`style: tile` (PBIR shapes not verified). Columns named `state`, `primary_state` or `*_state`
are tagged `StateOrProvince` in the model so maps geocode.

Capacity: build at `F64`; close out with `capacity.close_out()` which scales to
`TARGET_SKU_AT_CLOSE` (`F16`).

## Shared workspaces

Several use cases can deploy into one workspace (set the same `workspace:` key, e.g.
`VA - Benefits`). They then share `lh_bronze`/`lh_silver`/`lh_gold`, so names must not
overlap.

- **`va_<short>` prefix rule** - every table of a VA manifest is
  `[layer]_va_<short>_<entity>`, including its own prefixed copies of shared dimensions.
- **Collision check** - `deploy` and `validate` load ALL manifests in `usecases/` and fail
  (exit 2) if two manifests in the same workspace claim the same table name (bronze,
  silver or gold; silver/bronze names are read from `lh_<layer>.<name>` references in the
  layer notebooks), `Files/` upload target or notebook stem. The message names both
  manifest ids and the colliding name. Manifests in different workspaces never collide.
- **`validate --workspace "<name>"`** - validates every manifest whose workspace name
  equals `<name>`, so a whole domain validates in one run.
- **One deploy at a time** - a real `deploy` (not `--dry-run`) writes
  `temp/va-showcase/deploy.lock` (pid, id, start time) and removes it on exit. A second
  deploy refuses to start while the lock names a live pid; a stale lock (dead pid) is
  replaced with a notice. Override the path with `DEMO_DEPLOY_LOCK` (used by tests).

The 28 `va-*` manifests (VA mission showcase, see `docs/use-cases/va/index.md`) share six
`VA - <Domain>` workspaces (AI Agents, Benefits, Health Access, Health Programs, Memorial,
Enterprise), so the collision check above applies to them; for example
`python -m scripts.demo_deploy validate --workspace "VA - Benefits"` validates the whole
Benefits domain.

## Demo pack (non-use-case demos)

Three synthetic demos deploy with the same CLI but are not docs-site use cases (no
`docs/use-cases` page): `program-command-center`, `pbi-usage-adoption` and
`veteran-access-explorer`. Their notebooks are `59_*` (program portfolio), `60_*`
(Power BI activity) and `61_*` (facility access) under `notebooks/{bronze,silver,gold}/`.

- **`workspace:` key** - optional manifest field. When set it is used as the workspace
  name instead of the default `UC - <title>`; the demo pack uses `Demo - Program Command
  Center`, `Demo - Power BI Usage & Adoption` and `Demo - Veteran Access Explorer`.
- **`VA_FACILITIES_CSV`** - `veteran-access-explorer` generates from a facility list you
  supply: set the `VA_FACILITIES_CSV` environment variable to a CSV path (the generator
  raises without it). A fixture is at
  `validation/unit_tests/programs/fixtures/va_facilities_fixture.csv`. The access metrics
  are always synthetic and labelled `SYNTHETIC` in the gold tables.

```bash
FABRIC_POC_HASH_SALT=local VA_FACILITIES_CSV=<path> python -m scripts.demo_deploy local-run veteran-access-explorer --rerun
```
