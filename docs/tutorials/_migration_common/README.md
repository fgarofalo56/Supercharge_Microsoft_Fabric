# Shared code for the migration companion scripts

The scripts in Tutorials 41 to 45 import this package:

```python
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs  # noqa: E402
```

It needs Python 3.11 and PyYAML. `azure-identity` and `pyodbc` are imported only
when a live path uses them. The live paths have not been run against a real
source or a real Fabric tenant.

## Exit codes

| Code | Constant | Meaning |
|------|----------|---------|
| 0 | `EXIT_OK` | Done, including when items need manual review |
| 1 | `EXIT_ERROR` | Bad input, missing SDK or failed connection |
| 2 | `EXIT_USAGE` | Usage error, raised by argparse |
| 3 | `EXIT_VALIDATION_FAILED` | Validation ran and failed |

## cli

`CliError`, `ensure_utf8_stdout`, `setup_logging`, `add_common_options`,
`build_parser`, `require_args`, `read_secret`, `missing_sdk`, `require_module`,
`run_main`, `LIVE_PATH_NOTE`.

```python
def _build_parser():
    parser = cli.build_parser("Inventory a workspace.")
    parser.add_argument("--host")
    parser.add_argument("--token-env", default="DATABRICKS_TOKEN")
    return parser


def _run(args):
    cli.require_args(args, "host")  # skipped with --mock-mode
    if not args.mock_mode:
        token = cli.read_secret(args.token_env)
    return cli.EXIT_OK


def main(argv=None) -> int:
    return cli.run_main(_build_parser(), _run, argv)
```

Options carry the name of an environment variable, never a secret. `build_parser`
puts the "not run against a real source" note in `--help`; pass `live_path=False`
for a script that only reads local files.

## outputs

`write_text`, `write_csv`, `read_csv`, `write_json`, `markdown_table`,
`write_markdown`, `HtmlTable`, `html_table`, `write_html`, `generated_line`.
Writers create parent folders. CSV fields are all quoted. HTML is always escaped.

```python
outputs.write_csv(out / "inventory.csv", rows, fieldnames=["name", "size_gb"])
table = outputs.HtmlTable(["Name"], [["sales"]])
outputs.write_html(out / "report.html", "Report", [("Tables", table)])
```

## scoring

`COMPLEXITY_BANDS`, `EFFORT_DAYS_PER_BAND`, `band_for_score`, `effort_days`. The
values match `41-synapse-to-fabric/01_assessment.py`, and a test compares them.

```python
band = scoring.band_for_score(42)  # "Hard"
days = scoring.effort_days(band)  # 3.5
```

## waves

`WaveItem`, `Wave`, `plan_waves`, `write_waves_md`.

```python
items = [
    waves.WaveItem("dbo.dim", 0.5, stage=0, load=0.1),
    waves.WaveItem("dbo.fact", 3.5, depends_on=("dbo.dim",), stage=1, load=4.0),
]
plan = waves.plan_waves(
    items,
    max_effort_days=10,
    labels=["Reference", "Facts"],
    max_load=5,
    load_name="egress TB",
)
waves.write_waves_md(
    out / "migration-waves.md",
    plan,
    script="01_assessment.py",
    load_label="Egress (TB)",
)
```

`stage` indexes `labels`. A label can span several waves, and a label with no
items gets one empty wave. A dependency cycle stays in one wave with a note. A
group over a limit gets its own wave with a note. A dependency outside the
inventory is noted. If a dependency sits in a later stage, the dependent item
moves to that stage and the wave says so.

## capacity

`F_SKUS`, `SIZING_NOTE`, `lookup_sku`, `larger_sku`, `step_sku`. Each script
keeps its own table.

```python
sku = capacity.lookup_sku(400, [(100, "F8"), (500, "F32")])  # "F32"
```

`lookup_sku` also prints `SIZING_NOTE`. Put the note in the report file too.

## validation

`TableSpec`, `Aggregate`, `load_tables`, `quote_identifier`, `TableReader`,
`QueryResult`, `DbApiReader`, `FabricWarehouseReader`, `MockReader`,
`mock_tables`, `mock_readers`, `normalise_value`, `column_kinds`, `row_hash`,
`check_row_count`, `check_sample_hash`, `check_aggregate`, `run_validation`,
`CheckResult`, `TableResult`, `ValidationReport`, `meets_pass_rule`,
`write_html_report`, `add_validation_options`.

### tables.yaml

```yaml
tables:
  - source: dbo.fact_sales          # one to three part name
    target: dbo.fact_sales
    key: [sale_id]                  # required list; orders and matches the sample
    columns: [sale_id, amount]      # optional; default is every column
    aggregates:                     # optional
      - name: total amount
        source_sql: SELECT SUM(amount) FROM dbo.fact_sales
        target_sql: SELECT SUM(amount) FROM dbo.fact_sales
```

Each name part starts with a letter or `_` and may contain letters, digits, `_`,
`$` and `-`. Aggregate SQL must be one `SELECT` or `WITH` statement. It runs as
written, so use read-only credentials.

A table passes when its row count, sampled hash, aggregates (within 0.001%) and
latency (target p95 no more than 2 times source p95) all pass. The run passes at
95% of tables. If the two engines sort string keys differently, the samples can
hold different rows, which shows as a mismatch.

```python
if args.mock_mode:
    specs = validation.mock_tables()
    source, target = validation.mock_readers(specs)
else:
    specs = validation.load_tables(args.tables_yaml)
    source = validation.DbApiReader(my_connection, style="ansi")  # or "backtick"
    target = validation.FabricWarehouseReader.from_ids(
        args.target_workspace, args.target_warehouse
    )
report = validation.run_validation(specs, source, target, sample_size=args.sample_size)
validation.write_html_report(args.output_report, report)
return report.exit_code
```

An engine without a DB-API connection implements the three `TableReader` methods.

## fabric

`FabricClient` (`get`, `post`, `request`, `get_all`, `warehouse_endpoint`),
`connect_warehouse`, `get_token`, `require_guid`, `add_apply_option`,
`definition_part`, `submit_create`, `CreateResult`.

```python
fabric.add_apply_option(parser)
part = fabric.definition_part("pipeline-content.json", content)
fabric.submit_create(
    f"workspaces/{args.workspace_id}/dataPipelines",
    {"displayName": "pl_copy", "definition": {"parts": [part]}},
    out / "pl_copy.request.json",
    apply=args.apply,
)
```

The request is always written to the file. It is sent only with `apply=True`.
The client retries on 429 using `Retry-After` and waits at most 600 seconds for a
long-running operation.
