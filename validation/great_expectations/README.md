# Great Expectations Data Quality Validation

Comprehensive data quality validation framework for the Microsoft Fabric Casino/Gaming POC using Great Expectations 0.18+.

## Overview

This validation framework ensures data quality across all casino data domains throughout the medallion architecture (Bronze, Silver, Gold layers). It provides:

- **Domain-specific expectation suites** for each data type
- **Checkpoint configurations** for automated validation
- **Data Docs generation** for visual reporting
- **CI/CD integration** support

## Directory Structure

```
great_expectations/
├── great_expectations.yml      # Main configuration file
├── expectations/               # Expectation suite definitions
│   ├── slot_machine_suite.json
│   ├── player_suite.json
│   ├── compliance_suite.json
│   ├── financial_suite.json
│   ├── security_suite.json
│   ├── table_games_suite.json
│   ├── bronze_slot_telemetry_suite.json
│   ├── silver_slot_cleansed_suite.json
│   └── gold_slot_performance_suite.json
├── checkpoints/                # Validation checkpoint configs
│   ├── slot_machine_checkpoint.yml
│   ├── player_checkpoint.yml
│   ├── compliance_checkpoint.yml
│   ├── financial_checkpoint.yml
│   ├── security_checkpoint.yml
│   ├── table_games_checkpoint.yml
│   └── all_domains_checkpoint.yml
├── plugins/                    # Custom expectations (if any)
├── profilers/                  # Data profiler configs
├── uncommitted/                # Local artifacts (gitignored)
│   ├── validations/           # Validation results
│   └── data_docs/             # Generated documentation
└── README.md
```

## Expectation Suites

### 1. Slot Machine Suite (`slot_machine_suite.json`)

Validates slot machine telemetry data from SAS protocol events.

| Expectation | Description |
|-------------|-------------|
| `machine_id` format | Must match `SLOT-XXXX` pattern |
| `event_type` values | Must be in valid SAS event types |
| `coin_in` >= 0 | Non-negative wager amounts |
| `denomination` values | Valid slot denominations (0.01 to 100.00) |
| `jackpot_amount` >= 0 | Must be non-negative when present |
| Natural key uniqueness | `machine_id + event_timestamp + event_type` |

**Usage:**
```bash
great_expectations checkpoint run slot_machine_checkpoint
```

### 2. Player Suite (`player_suite.json`)

Validates player/loyalty member profile data with PII protections.

| Expectation | Description |
|-------------|-------------|
| `player_id` format | Must match `P[digits]` pattern |
| `loyalty_tier` values | Bronze, Silver, Gold, Platinum, Diamond |
| `ssn_hash` length | Must be 64 characters (SHA-256) |
| `email` format | Must contain @ and valid domain |
| Date validity | `date_of_birth` and `enrollment_date` must be parseable |
| Unique `player_id` | No duplicate player records |

**Usage:**
```bash
great_expectations checkpoint run player_checkpoint
```

### 3. Compliance Suite (`compliance_suite.json`)

Validates regulatory compliance filings (CTR, SAR, W-2G) for BSA compliance.

| Expectation | Description |
|-------------|-------------|
| `filing_type` values | CTR, SAR, or W2G only |
| Required fields | `filing_id`, `filing_type`, `amount`, `transaction_date`, `status` |
| `status` values | Draft, Pending Review, Filed, Rejected, Amended |
| Player ID format | `PLY-` followed by six digits when present |

**Usage:**
```bash
great_expectations checkpoint run compliance_checkpoint
```

### 4. Financial Suite (`financial_suite.json`)

Validates cage financial transaction data for reconciliation and CTR tracking.

| Expectation | Description |
|-------------|-------------|
| `transaction_id` format | `TXN-` followed by 8 hex digits, a hyphen, and 3 hex digits |
| `amount` > 0 | Transaction amounts must be positive |
| `ctr_required` flag | Boolean indicating $10,000+ threshold |
| `transaction_type` values | Valid cage transaction types |
| `currency` values | USD |
| `payment_method` values | Cash, Check, Wire, Chip, TITO, Marker |
| Unique `transaction_id` | No duplicate transactions |

**Usage:**
```bash
great_expectations checkpoint run financial_checkpoint
```

### 5. Security Suite (`security_suite.json`)

Validates security and surveillance event data for incident tracking.

| Expectation | Description |
|-------------|-------------|
| `event_type` values | 20 valid security event types |
| `severity_level` values | LOW, MEDIUM, HIGH, CRITICAL |
| `location_id` format | Must match `LOC-XXX` pattern |
| Timestamp | `event_timestamp` must be a datetime |
| `resolution_status` values | Open, Investigating, Resolved, Closed |
| Access result | `access_granted` is boolean when present |

**Usage:**
```bash
great_expectations checkpoint run security_checkpoint
```

### 6. Table Games Suite (`table_games_suite.json`)

Validates table games event data for all game types.

| Expectation | Description |
|-------------|-------------|
| `table_id` format | Must match `TBL-XX-XXX` pattern |
| `game_type` values | Blackjack, Craps, Roulette, Baccarat, Poker, Pai Gow |
| `event_type` values | 10 event types emitted by the table-games generator |
| `amount` >= 0 | Non-negative transaction amounts when present |
| `table_number` | Must be positive |
| Player IDs | `PLY-` followed by six digits when present |

**Usage:**
```bash
great_expectations checkpoint run table_games_checkpoint
```

## Quick Start

### Prerequisites

These runners and the configuration use **legacy GX 0.18.x APIs**, not GX 1.x.
The project's open-ended dependency does not guarantee API compatibility. Use
an isolated environment rather than downgrading the main project environment.
GX 0.18.22 was tested locally; its
[upstream requirements](https://github.com/great-expectations/great_expectations/blob/0.18.22/requirements.txt)
constrain NumPy below 2. Parquet loading requires PyArrow. Spark sources also
require compatible PySpark and Java; the Delta source needs Delta dependencies.

### Local integration verification

On 2026-11-17, an isolated Windows/Python 3.12.13 environment executed
`tests/test_gx_local_integration.py`: **4 passed**, with three GX warnings about
Validator-level `result_format` not being persisted. Tested versions: GX
**0.18.22**, NumPy **1.26.4**, Pandas **2.3.3**, and PyArrow **25.0.1**.

The tests copy the actual Pandas datasource definitions into ephemeral contexts
with in-memory stores and usage reporting disabled. Coverage includes:

- `casino_pandas`: shipped CSV discovery, loading, and row-count validation.
- `federal_bronze`: temporary Parquet discovery, loading, and validation, with
  the filesystem destination overridden to a temporary directory.
- `federal_open_data`: a runtime DataFrame and a newly constructed checkpoint.

This does **not** verify the full YAML context, Spark/Delta sources, generated
production datasets, live downloads, or checked-in checkpoints. Separate
connector-contract tests check the configured Parquet destination. The local
integration test also runs the six domain suites against generated records.

Reproduce from the repository root on Windows without changing the main project
environment or dependency manifests:

```bash
uv venv .venv-gx-audit --python 3.12
uv pip install --python .venv-gx-audit/Scripts/python.exe "great-expectations==0.18.22" "numpy==1.26.4" "pandas==2.3.3" "pyarrow==25.0.1" pytest pyyaml
.venv-gx-audit/Scripts/python.exe -m pytest tests/test_gx_local_integration.py --noconftest -o addopts= -q
```

On Linux/macOS, use `.venv-gx-audit/bin/python` instead. Integration tests skip
when GX is absent or not version 0.18.x; skips are not integration verification.

### Input contracts

Filesystem connector paths resolve relative to `validation/great_expectations`.

| Datasource | Input | Prerequisite |
|------------|-------|--------------|
| `casino_bronze` | Optional Parquet in `../../data_generation/output/`, or runtime Spark DataFrame | Generate Bronze Parquet; shipped samples are CSV |
| `casino_silver` | Runtime Spark DataFrame | Supply cleansed data; no local Silver dataset is shipped |
| `casino_gold` | Runtime Spark DataFrame | Supply curated data; no local Gold dataset is shipped |
| `federal_bronze` | Optional Parquet in `../../data_generation/output/`, or runtime Pandas DataFrame | Generate synthetic federal data; runtime identifiers include `agency` |
| `federal_open_data` | Runtime Pandas DataFrame | Load a selected downloaded file; identifiers include `agency` and `dataset` |
| `casino_pandas` | Shipped CSV in `../../docs/sample-data/bronze/`, or runtime Pandas DataFrame | No generation required for shipped samples |

`data_generation/generate.py` defaults to Parquet and working-directory-relative
`./output`. From the repository root, select `--output data_generation/output`;
from `data_generation`, the default selects that directory. Generated filenames
include `bronze_slot_telemetry.parquet` and, with `--federal usda,sba`,
`bronze_usda_crop_production.parquet`. These optional files need not exist in a
clean checkout. Copying CSV samples does not satisfy a Parquet connector. This
producer does not generate local Silver or Gold directories.

Downloader defaults are working-directory-relative: USDA uses
`output/usda_open_data`; SBA, NOAA, EPA, DOI, DOJ, DOT/FAA, and tribal health use
`data/sba`, `data/noaa`, `data/epa`, `data/doi`, `data/doj`, `data/dot_faa`, and
`data/tribal`, respectively. There is no shared `output/open_data` producer
contract. Load the selected file using its actual format and provide a runtime
DataFrame. Live downloads are not required for shipped-sample checks.

### Checkpoint execution limits

Checked-in checkpoint validations request runtime batches without supplying
actual data. Filesystem discovery does not populate those requests. Standalone
checkpoint commands below are templates, **not a fresh-checkout quick start**;
each validation needs runtime data and the required identifiers. The analytics
checkpoint also references undefined datasource `analytics_bronze`.

`run_all_suites.py` uses an ephemeral Pandas context, not the full YAML context
or checked-in checkpoint wiring. It generates 100 deterministic records for
each domain with the corresponding data generator and applies that domain's
JSON suite. It does not read or modify the documentation sample CSVs and does
not persist generated records. The player and compliance generators require
`FABRIC_POC_HASH_SALT`; the runner fails explicitly if it is missing. Use a
test-only value for local validation and a secret store for production data.
`validate_data.py` also uses legacy APIs; match its datasource selection and
file mapping to the supplied data.

Run the generated-domain gate from the repository root after setting
`FABRIC_POC_HASH_SALT` in the process environment:

```powershell
.venv-gx-audit\Scripts\python.exe validation\great_expectations\run_all_suites.py
```

On 2026-11-17, the isolated GX 0.18.22 runner reported **6/6 generated domain
suites passing** (100 records per suite). This validates the suites against
their canonical generator outputs; it does not validate the documentation CSVs,
production datasets, or checked-in checkpoint wiring.


### Running Validations

#### Single Domain Validation

```bash
# Navigate to the great_expectations directory
cd validation/great_expectations

# Run specific checkpoint
great_expectations checkpoint run slot_machine_checkpoint
great_expectations checkpoint run player_checkpoint
great_expectations checkpoint run compliance_checkpoint
great_expectations checkpoint run financial_checkpoint
great_expectations checkpoint run security_checkpoint
great_expectations checkpoint run table_games_checkpoint
```

#### All Domains Validation

```bash
# Run comprehensive validation across all domains
great_expectations checkpoint run all_domains_checkpoint
```

### Viewing Data Docs

After running validations, view the generated reports:

```bash
great_expectations docs build
great_expectations docs open
```

Data Docs will be available at: `uncommitted/data_docs/local_site/index.html`

## Programmatic Usage

### Python Integration

Run this example from the repository root.

```python
import great_expectations as gx
from great_expectations.core.batch import RuntimeBatchRequest
import pandas as pd

# Get GX context
context = gx.get_context(context_root_dir="validation/great_expectations")

# Load data
df = pd.read_csv("docs/sample-data/bronze/slot_telemetry_sample.csv")

# Create batch request
batch_request = RuntimeBatchRequest(
    datasource_name="casino_pandas",
    data_connector_name="runtime_data_connector",
    data_asset_name="slot_data",
    runtime_parameters={"batch_data": df},
    batch_identifiers={"default_identifier_name": "validation_run"},
)

# Run checkpoint with runtime batch
results = context.run_checkpoint(
    checkpoint_name="slot_machine_checkpoint",
    validations=[
        {"batch_request": batch_request, "expectation_suite_name": "slot_machine_suite"}
    ],
)

# Check results
if not results.success:
    print("Validation failed!")
    for result in results.run_results.values():
        print(result)
```

### Microsoft Fabric Notebook Integration

```python
# In Fabric Notebook
import great_expectations as gx
from pyspark.sql import SparkSession

# Get Spark session (already available in Fabric)
spark = SparkSession.builder.getOrCreate()

# Read from Lakehouse
df = spark.read.format("delta").table("bronze.slot_telemetry")

# Get GX context
context = gx.get_context()

# Create validator
validator = context.get_validator(
    datasource_name="casino_delta",
    data_connector_name="runtime_data_connector",
    data_asset_name="slot_telemetry",
    expectation_suite_name="slot_machine_suite",
    batch_identifiers={"table_name": "slot_telemetry", "layer": "bronze"},
    batch_data=df,
)

# Run validation
results = validator.validate()
print(f"Validation passed: {results.success}")
```

## CI/CD Integration

### GitHub Actions Example

```yaml
# .github/workflows/data-quality.yml
name: Data Quality Validation

on:
  push:
    paths:
      - 'data_generation/**'
      - 'validation/**'
  schedule:
    - cron: '0 6 * * *'  # Daily at 6 AM

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install great_expectations pandas pyarrow

      - name: Run validations
        working-directory: validation/great_expectations
        run: |
          great_expectations checkpoint run all_domains_checkpoint

      - name: Upload Data Docs
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: data-docs
          path: validation/great_expectations/uncommitted/data_docs/
```

## Compliance Thresholds Reference

| Filing Type | Threshold | Regulation |
|-------------|-----------|------------|
| CTR (Currency Transaction Report) | >= $10,000 | Bank Secrecy Act |
| SAR (Suspicious Activity Report) | Varies | Bank Secrecy Act |
| W-2G (Gambling Winnings) | >= $600 | IRS |
| W-2G Slots | >= $1,200 | IRS |

## Custom Expectations

To add custom expectations, create a Python file in the `plugins/` directory:

```python
# plugins/custom_expectations.py
from great_expectations.expectations.expectation import ColumnMapExpectation


class ExpectColumnValuesToBeValidMachineId(ColumnMapExpectation):
    """Expect column values to be valid casino machine IDs."""

    map_metric = "column_values.match_regex"
    success_keys = ("regex",)
    default_kwarg_values = {"regex": r"^(SLOT|TBL)-[A-Z0-9]{2,4}-[0-9]{3,4}$"}

    library_metadata = {
        "maturity": "experimental",
        "tags": ["casino", "machine_id"],
    }
```

## Troubleshooting

### Common Issues

1. **Spark not available**: Ensure PySpark is installed or use the Pandas execution engine for local testing.

2. **Missing data files**: See [Input contracts](#input-contracts). Shipped CSVs live in `docs/sample-data/bronze/`; optional generated Parquet belongs in `data_generation/output/`. Checkpoints need explicit runtime batches; filesystem discovery does not supply them.

3. **Checkpoint not found**: Ensure you're running from the `great_expectations/` directory.

4. **Validation always fails**: Check the `mostly` parameter on expectations - it allows for a percentage of failing rows.

### Debug Mode

```bash
# Run with verbose output
great_expectations checkpoint run slot_machine_checkpoint --verbosity DEBUG
```

## Additional Resources

- [Great Expectations Documentation](https://docs.greatexpectations.io/)
- [Expectation Gallery](https://greatexpectations.io/expectations/)
- [Microsoft Fabric Documentation](https://learn.microsoft.com/fabric/)
- [Project Architecture](../../architecture.md)

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01 | Initial validation framework |
| 1.1.0 | 2024-01 | Added all domain suites |
| 1.2.0 | 2024-01 | Added comprehensive checkpoints |
