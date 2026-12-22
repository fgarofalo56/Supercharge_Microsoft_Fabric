---
hero: assets/heroes/features.svg
hero_alt: "Fabric feature — Notebook Resources & Environments - Dependency Management in Fabric"
type: feature
---
# 📦 Notebook Resources & Environments - Dependency Management in Fabric

<div align="center" markdown>

**Manage Libraries, Resource Files, and Shared Environments Across Workspaces**

![Category](https://img.shields.io/badge/Category-Data_Engineering-teal?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.2.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| Fabric environments (libraries, Spark compute, resources) | **GA** (no stage banner) | Library publish modes: Full (3-6 min snapshot) and Quick (about 5 s, notebooks only). Maven `pom.xml` import is **preview** (Spark 4.0+, Full mode, not with outbound access protection). The "Allow Code-First Artifacts like Notebooks to access this connection" connection option is labelled **(Preview)** | [Manage libraries in environments](https://learn.microsoft.com/fabric/data-engineering/environment-manage-library) |
| Environment Git integration and deployment pipelines | **GA** for libraries and Spark compute (including runtime) | Other environment parts are not versioned; the attached custom pool ID is preserved as-is across workspaces and the custom pool is not carried by deployment pipelines; 150 MB commit limit | [Git and deployment pipelines for environments](https://learn.microsoft.com/fabric/data-engineering/environment-git-and-deployment-pipeline) |
| **Notebook Resources folder in Git** | **GA** (the article gives no stage label and no preview banner) | Optional and **off by default**; enable in Notebook settings, Git section; commits are limited to **50 MB**, so use a `.gitignore` in the built-in resource root (only that file takes effect); **the Environment Resources folder and deployment pipelines / public APIs are not supported** | [Notebook source control and deployment](https://learn.microsoft.com/fabric/data-engineering/notebook-source-control-deployment) |
| Per-notebook `%pip` and Resources folder installs | Supported | Session- or notebook-scoped; not affected by environment publishing | [Manage libraries in environments](https://learn.microsoft.com/fabric/data-engineering/environment-manage-library) |

**Verified 2026-12-04.** The `environment.yml` example and the Spark runtime wording on this page were corrected: Microsoft documents `environment.yml` only for the public library list, and runtimes are Runtime 1.3 (Spark 3.5) and Runtime 2.0 (Spark 4.1), not "Spark 3.4/3.5". For compute features that build on environments (custom live pools, resource profiles, release channels) see [Spark compute and drivers](spark-compute-and-drivers.md). Commercial documentation does not establish GCC or FedRAMP availability; the GCC High article lists the environment item as available.

**Walkthroughs:** [Spark runtime, compute and performance](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md) and [notebook portability and authoring](../tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md) (created by later lanes).

## ✅ Availability and Verification (2026-12-17)

> Rows below were read on Microsoft Learn on 2026-12-17. The table above (verified 2026-12-04) was not re-read in this pass and keeps its dates.

| Capability | Stage | Date read | Official source | Restrictions |
|---|---|---|---|---|
| Notebook version history (manual and system checkpoints, diff view, restore) | **Public preview** ("This feature is in preview", in the Version history section) | 2026-12-17 | [How to use Microsoft Fabric notebooks](https://learn.microsoft.com/fabric/data-engineering/how-to-use-notebook) | System checkpoints are created every 5 minutes of editing and expire after 1 year. Matrix row `analytics-spark-notebook-version-history` |
| Notebook data export controls | **Public preview** (title and first note) | 2026-12-17 | [Notebook data export controls](https://learn.microsoft.com/fabric/data-engineering/notebook-data-export-controls) | Fabric administrator role for the tenant setting. Matrix row `analytics-spark-notebook-data-export-controls` |

The February 2026 feature summary lists "Enhanced notebook version history with multiple sources" and the March 2026 summary lists "Data export settings for notebooks", both without a stage in the heading. Learn says preview for both, and this page uses Learn.

### Notebook version history

Version history is opened from the notebook toolbar. A manual checkpoint records a milestone; system checkpoints are created automatically every 5 minutes of editing and list every contributor's changes. Each version is labeled with its source: a direct edit, a Git sync, a deployment pipeline run or a publish from VS Code. Selecting a checkpoint opens a diff against the live notebook that covers cell content, cell output and metadata. From the checkpoint menu you can restore it over the current notebook or save it as a copy. During co-editing, a restore by one person does not apply at once to the others: the message bar asks them to choose View changes and keep the saved version.

The same article recommends opening version history before you run a notebook someone else changed, because a notebook run by a pipeline or schedule uses the identity of the last editor of that pipeline or schedule.

### Notebook data export controls

A Fabric administrator turns the control on or off in the OneLake catalog, under Govern, Configurations, Tenant settings (search for the data export control for notebooks). The administrator can also delegate the setting to groups or users who are allowed to export. When the control is off, the notebook download option and the data download from the DataFrame preview are disabled for everyone. Creating notebooks needs the Admin or Member workspace role. The article is short and does not list further limits.

### Resource limits stated by Learn on 2026-12-17

The how-to article now gives limits for the resources folders: 500 MB for each of the built-in and environment folders, 100 MB per file and 100 files or folders in total. An earlier version of this page could not confirm the 100-file limit; the current article states it. The file editor opens files up to 1 MB and does not open `.xlsx` or `.parquet` files.

## Overview

Microsoft Fabric notebooks support two complementary mechanisms for managing dependencies and shared code:

1. **Notebook Resource Files** -- data files, configuration files, images, and small Python modules attached directly to a notebook
2. **Fabric Environments** -- workspace-level or shared compute configurations that define Python/R libraries, Spark properties, and runtime settings

Together, these enable reproducible, maintainable notebook workflows where dependencies are explicit, versioned, and consistent across team members.

### Key Concepts

| Concept | Scope | Purpose |
|---------|-------|---------|
| **Resource files** | Per-notebook | Attach data, configs, utility scripts to a notebook |
| **%run magic** | Cross-notebook | Chain notebooks, share functions and variables |
| **Environment** | Workspace or shared | Define libraries, Spark config, runtime version |
| **Inline %pip** | Per-session | Install packages ad hoc (not recommended for production) |

---

## Architecture

```mermaid
graph TB
    subgraph "Fabric Environment"
        ENV[Environment Definition]
        ENV --> PY[PyPI Libraries]
        ENV --> CONDA[Conda Packages]
        ENV --> WHL[Custom Wheels]
        ENV --> SPARK[Spark Properties]
        ENV --> RT[Runtime Version]
    end

    subgraph "Notebook A"
        NBA[Notebook Code]
        RES_A[Resource Files]
        RES_A --> CFG[config.json]
        RES_A --> UTIL[utils.py]
        RES_A --> CSV[lookup.csv]
    end

    subgraph "Notebook B"
        NBB[Notebook Code]
        NBB -->|"%run Notebook_A"| NBA
    end

    ENV --> NBA
    ENV --> NBB

    subgraph "Workspace"
        WS[Workspace Settings]
        WS --> ENV
    end
```

---

## Notebook Resource Files

### What Are Resource Files?

Resource files are files attached to a notebook that become available on the Spark driver during execution. They support any file type: Python scripts, JSON configs, CSV lookups, images, certificates, and more.

### Adding Resource Files

**Via the Fabric Portal:**

1. Open a notebook
2. Click the **Explorer** panel (left sidebar)
3. Select **Resources**
4. Click **+ Add** to upload files
5. Files appear under `builtin/` in the resource tree

**Via the Notebook File System:**

```python
# Resource files are accessible at a well-known path
import os

# List all resource files
resource_path = "/lakehouse/default/Files/notebook-resources/"
for f in os.listdir(resource_path):
    print(f)
```

### Reading Resource Files

```python
# Read a JSON configuration file
import json

with open("builtin/config.json") as f:
    config = json.load(f)

print(f"Environment: {config['env']}")
print(f"CTR Threshold: {config['ctr_threshold']}")
```

```python
# Read a CSV lookup table
import pandas as pd

zones_df = pd.read_csv("builtin/casino_zones.csv")
# Convert to Spark DataFrame for joins
zones_spark = spark.createDataFrame(zones_df)
```

```python
# Import a Python utility module
import importlib.util

spec = importlib.util.spec_from_file_location("utils", "builtin/utils.py")
utils = importlib.util.module_from_spec(spec)
spec.loader.exec_module(utils)

# Now use functions from the module
result = utils.hash_pii("123-45-6789", salt=config["hash_salt"])
```

### Resource File Types and Use Cases

| File Type | Use Case | Size Guidance |
|-----------|----------|---------------|
| `.py` | Shared utility functions | < 1 MB |
| `.json` | Configuration, schemas | < 1 MB |
| `.yaml` | Environment config, DAG definitions | < 1 MB |
| `.csv` | Small lookup/reference tables | < 50 MB |
| `.parquet` | Compact reference data | < 100 MB |
| `.pem` / `.cer` | TLS certificates for external connections | < 1 MB |
| `.png` / `.jpg` | Documentation images, logos | < 10 MB |
| `.whl` | Custom Python packages | < 100 MB |

### Size Limits

| Limit | Value |
|-------|-------|
| Single file max | 500 MB |
| Total resources per notebook | 1 GB |
| Recommended max for performance | < 200 MB total |

---

## Notebook Chaining with %run

### Basic %run Usage

The `%run` magic command executes another notebook inline, making all its defined functions, variables, and imports available in the calling notebook.

```python
# In Notebook: 01_bronze_slot_telemetry
# =====================================

# Run the shared utilities notebook first
%run bronze_utils

# Now functions from bronze_utils are available
df = read_source_data(spark, "slot_telemetry", processing_date)
df = add_metadata_columns(df)
validate_bronze(df)
write_bronze(df, "slot_telemetry")
```

### The Shared Utilities Pattern

```python
# Notebook: bronze_utils
# =======================
# This notebook is %run'd by all bronze layer notebooks.
# It defines shared functions and constants.

from pyspark.sql import functions as F
from datetime import datetime

# ---- CONSTANTS ----
BRONZE_PATH = "abfss://bronze@onelake.dfs.fabric.microsoft.com/lh_bronze.Lakehouse/Tables"
CHECKPOINT_BASE = "abfss://bronze@onelake.dfs.fabric.microsoft.com/lh_bronze.Lakehouse/Files/_checkpoints"

# ---- SHARED FUNCTIONS ----

def read_source_data(spark, table_name, date=None):
    """Read source data from the landing zone."""
    path = f"{BRONZE_PATH}/_landing/{table_name}"
    df = spark.read.format("parquet").load(path)
    if date:
        df = df.filter(F.col("date") == date)
    return df

def add_metadata_columns(df):
    """Add standard metadata columns to bronze DataFrames."""
    return df.withColumns({
        "_ingestion_timestamp": F.current_timestamp(),
        "_source_file": F.input_file_name(),
        "_record_hash": F.sha2(F.concat_ws("|", *df.columns), 256),
    })

def validate_bronze(df, min_rows=1, max_null_rate=0.05):
    """Run standard bronze validations."""
    total = df.count()
    if total < min_rows:
        raise ValueError(f"Expected >= {min_rows} rows, got {total}")
    
    for col_name in df.columns:
        if not col_name.startswith("_"):
            null_count = df.filter(F.col(col_name).isNull()).count()
            if null_count / total > max_null_rate:
                print(f"WARNING: {col_name} has {null_count/total:.1%} nulls")

def write_bronze(df, table_name, mode="append"):
    """Write DataFrame to bronze Delta table."""
    path = f"{BRONZE_PATH}/{table_name}"
    df.write.format("delta").mode(mode).save(path)
    print(f"Wrote {df.count()} records to {table_name}")
```

### %run with Parameters

```python
# Pass parameters to the called notebook
%run shared_config {"env": "prod", "agency": "USDA"}

# In shared_config notebook, access via:
env = spark.conf.get("spark.notebook.param.env", "dev")
agency = spark.conf.get("spark.notebook.param.agency", "")
```

### %run Dependency Graph

```mermaid
graph TD
    UTILS[bronze_utils] --> SLOT[01_bronze_slot_telemetry]
    UTILS --> TABLE[02_bronze_table_games]
    UTILS --> PLAYER[03_bronze_player_tracking]
    
    SILVER_UTILS[silver_utils] --> S_SLOT[01_silver_slot_cleansed]
    SILVER_UTILS --> S_TABLE[02_silver_table_games_cleansed]
    
    GOLD_UTILS[gold_utils] --> G_PERF[01_gold_slot_performance]
    GOLD_UTILS --> G_COMP[05_gold_compliance_monitoring]
    
    CONFIG[shared_config] --> UTILS
    CONFIG --> SILVER_UTILS
    CONFIG --> GOLD_UTILS
```

### %run Best Practices

| Do | Do Not |
|----|--------|
| Use %run for shared utility functions | Use %run for orchestration (use Pipelines/Airflow instead) |
| Keep %run targets small and focused | Create chains > 3 levels deep |
| Document what %run provides | Rely on side effects from %run notebooks |
| Place %run at the top of the notebook | Mix %run and data processing in the same cell |

---

## Fabric Environments

### What Is a Fabric Environment?

A Fabric Environment is a workspace-level item that defines the compute configuration for notebooks and Spark Job Definitions:

- Python and R library versions
- Custom packages (wheels, tarballs)
- Spark configuration properties
- Spark runtime version (for example Runtime 1.3 with Spark 3.5, or Runtime 2.0 with Spark 4.1) and, in preview, the runtime release channel (see [Spark compute and drivers](spark-compute-and-drivers.md))

### Creating an Environment

**Via the Portal:**

1. Navigate to workspace > **+ New** > **Environment**
2. Name it (e.g., `casino-poc-env`)
3. Configure libraries, Spark properties, and runtime

**Via the Fabric portal (library management):** open the environment, then **Libraries**. The documented sources are public repositories (PyPI and Conda), private repositories (pip or conda), Azure Artifact Feed, JFrog Artifactory and custom `.whl`, `.py`, `.jar` and `.tar.gz` files. Source: [Manage libraries in Fabric environments](https://learn.microsoft.com/fabric/data-engineering/environment-manage-library).

**Via a YAML file for public libraries:** the environment accepts a library list in a file named `environment.yml` (UI upload, YML editor view, or the Git representation). The documented shape lists pip packages under `dependencies`:

```yaml
dependencies:
  - pip:
    - great-expectations==0.18.0
    - pydantic==2.5.0
    - requests==2.31.0
```

!!! warning "Corrected 2026-12-04"
    Earlier versions of this page showed a `runtime:`, `spark_properties:` and `custom_wheels:` YAML schema for an `environment.yml`. **That schema is not documented by Microsoft.** The Git representation of an environment keeps libraries (`environment.yml` for public libraries, custom library files) and a separate Spark compute YAML (pool, compute settings, Spark properties, runtime); its schema is not reproduced here. Set the Spark runtime, pool and Spark properties in the **Spark compute** section of the portal and export or commit the generated file instead of hand-writing one. Source: [Git integration and deployment pipelines for environments](https://learn.microsoft.com/fabric/data-engineering/environment-git-and-deployment-pipeline).

### Publish modes (verified 2026-12-04)

| Mode | Behaviour | Limits |
|------|-----------|--------|
| **Full** | Resolves dependencies, validates compatibility, creates a stable snapshot; publish typically 3 to 6 minutes, plus 1 to 3 minutes of session start for deployment | Required for private repositories, Azure Artifact Feed, JFrog Artifactory, custom `.jar` and Maven `pom.xml` import |
| **Quick** | Publish takes about 5 seconds; packages install at notebook session start | Notebooks only (not Spark job definitions); public repositories and `.whl`, `.py`, `.tar.gz` only |

Pair Full mode with a custom live pool for stable snapshots and fast session starts. Source: [Select publish mode for libraries](https://learn.microsoft.com/fabric/data-engineering/environment-manage-library#select-publish-mode-for-libraries). Maven `pom.xml` import is preview, Spark 4.0 and later only, Full mode only, and unsupported with outbound access protection.

### Attaching an Environment to a Notebook

```python
# In notebook settings (gear icon):
# Environment: casino-poc-env

# Or programmatically via metadata:
# The notebook JSON includes:
{
    "environment": {
        "environmentId": "env-id-here",
        "workspaceId": "workspace-id"
    }
}
```

---

## Library Management

### Installation Methods Comparison

| Method | Scope | Persistence | Best For |
|--------|-------|-------------|----------|
| **Environment (PyPI)** | All notebooks using env | Permanent | Production dependencies |
| **Environment (conda)** | All notebooks using env | Permanent | Scientific packages |
| **Environment (wheel)** | All notebooks using env | Permanent | Internal packages |
| **%pip install** | Current session only | Ephemeral | Quick testing |
| **Resource file (.whl)** | Single notebook | Per-notebook | Notebook-specific libs |

### %pip install (Development Only)

```python
# Only use for quick testing -- NOT for production
%pip install great-expectations==0.18.0

# For production, add to the Fabric Environment instead
```

### Custom Wheel Deployment

```bash
# Build your custom library
cd casino_utils/
python -m build --wheel
# Produces: dist/casino_utils-1.0.0-py3-none-any.whl

# Upload to Fabric Environment:
# 1. Open Environment > Libraries > Custom Libraries
# 2. Upload casino_utils-1.0.0-py3-none-any.whl
# 3. Publish the environment
```

### Dependency Conflict Resolution

```yaml
# If two packages conflict, pin explicitly in environment.yml
libraries:
  pypi:
    - package-a==1.0.0
    - package-b==2.0.0
    # Pin shared dependency to compatible version
    - shared-dep==3.5.2
```

---

## Environment Pinning and Versioning

### Version Strategy

| Strategy | Example | When to Use |
|----------|---------|-------------|
| **Exact pin** | `great-expectations==0.18.0` | Production environments |
| **Compatible release** | `great-expectations~=0.18.0` | Staging (allow patches) |
| **Range** | `great-expectations>=0.17,<0.19` | Development (more flexibility) |
| **Unpinned** | `great-expectations` | Never in production |

### Environment Promotion

```mermaid
graph LR
    DEV[Dev Environment] -->|Test| STG[Staging Environment]
    STG -->|Approve| PROD[Production Environment]
    
    DEV --> |"~= pins"| DEV
    STG --> |"== pins"| STG
    PROD --> |"== pins + hash"| PROD
```

### Locking Dependencies

```python
# Generate a lock file from your environment
# (Run in your dev environment)
pip freeze > requirements-lock.txt

# Use the lock file for production environment
# This ensures exact reproducibility
```

---

## Shared Environments Across Workspaces

### Cross-Workspace Sharing

1. Create an Environment in a central "Platform" workspace
2. Share the Environment with target workspaces via RBAC
3. Notebooks in target workspaces reference the shared Environment

### When to Share vs Duplicate

| Scenario | Approach |
|----------|----------|
| All workspaces need same libraries | Share from central workspace |
| Different teams need different versions | Duplicate and customize |
| Dev/staging/prod isolation | Separate environments per workspace |
| Central governance required | Share from governed workspace |

---

## Casino Implementation

### Casino Environment Configuration

Library list (public libraries) for the casino environment, uploaded as `environment.yml` or entered in the portal:

```yaml
dependencies:
  - pip:
    - great-expectations==0.18.0
    - pydantic==2.5.0
    - cryptography==41.0.0  # For PII hashing
```

Spark properties (for example `spark.sql.shuffle.partitions`) and the runtime are set in the environment's **Spark compute** section. Default lakehouse is attached to the notebook, not to the environment.

### Casino %run Hierarchy

```python
# All casino bronze notebooks start with:
%run bronze_utils

# bronze_utils provides:
# - read_source_data(spark, table, date)
# - add_metadata_columns(df)
# - validate_bronze(df)
# - write_bronze(df, table)
# - hash_pii(value, salt)  # For SSN, card numbers

# Casino-specific resource files:
# - builtin/compliance_thresholds.json
# - builtin/casino_zones.csv
# - builtin/game_type_mappings.json
```

---

## Federal Agency Implementation

### Federal Environment Configuration

```yaml
# federal-poc-env.yml
name: federal-poc-env
runtime:
  spark_version: "3.5"
  python_version: "3.11"

libraries:
  pypi:
    - great-expectations==0.18.0
    - delta-spark==3.1.0
    - requests==2.31.0    # For API calls to federal data sources
    - sodapy==2.2.0       # For Socrata API (open data portals)
    - geopandas==0.14.0   # For DOI geospatial data

spark_properties:
  spark.sql.adaptive.enabled: "true"
  spark.fabric.lakehouse.default: "lh_bronze"
```

### Per-Agency Resource Files

```python
# Each federal agency notebook includes agency-specific config:

# USDA notebook resources:
# - builtin/usda_api_config.json
# - builtin/crop_categories.csv
# - builtin/state_fips_codes.csv

# NOAA notebook resources:
# - builtin/noaa_station_list.csv
# - builtin/weather_variable_codes.json

# EPA notebook resources:
# - builtin/aqi_breakpoints.json
# - builtin/pollutant_standards.csv
```

---

## Best Practices

### Resource Files

| Practice | Reason |
|----------|--------|
| Keep resources < 50 MB each | Large files slow notebook startup |
| Use `.json` or `.yaml` for config | Human-readable, Git-friendly |
| Never store secrets in resource files | Use Key Vault or Variable Libraries |
| Version config files alongside notebooks | Ensures reproducibility |
| Prefer Delta tables over CSV resources for large lookups | Better performance at scale |

### Environments

| Practice | Reason |
|----------|--------|
| Pin all versions in production | Avoid surprise breakages |
| Test environment changes in dev first | Catch conflicts early |
| Use separate environments per domain | Avoid dependency bloat |
| Document environment purpose in description | Team discoverability |
| Publish environment changes during low-traffic windows | Avoid disrupting running notebooks |

### %run

| Practice | Reason |
|----------|--------|
| Limit %run depth to 2 levels | Deeper chains are hard to debug |
| Use %run only for shared functions | Not for orchestration |
| Test %run targets independently | Ensure they work standalone |
| Document what each %run notebook provides | Help new team members |

---

## Limitations

| Limitation | Details | Workaround |
|------------|---------|------------|
| **Resource folders** | 500 MB for each of the built-in and environment folders, 100 MB per file, and 100 files or folders in total (Learn how-to article, read 2026-12-17) | Keep larger data in the lakehouse Files area |
| **%run cross-workspace** | Cannot %run notebooks in other workspaces | Copy shared notebooks or use Environments |
| **Environment publish time** | Full mode typically 3 to 6 minutes, Quick mode about 5 seconds (official) | Plan changes in advance; use Full mode for production |
| **No conda + pip mixing** | Some packages only available in one channel | Prefer pip; use conda only when needed |
| **Environment rollback** | Environments support Git integration (libraries and Spark compute, including runtime) and deployment pipelines; each commit is limited to 150 MB, custom pools are not carried by deployment pipelines | Connect the workspace to Git |
| **Session restart required** | Library changes need session restart | Restart session after environment publish |

---

## References

- [Notebook resource files](https://learn.microsoft.com/en-us/fabric/data-engineering/how-to-use-notebook)
- [%run magic command](https://learn.microsoft.com/en-us/fabric/data-engineering/author-execute-notebook)
- [Fabric Environments overview](https://learn.microsoft.com/en-us/fabric/data-engineering/environment-manage-library)
- [Library management best practices](https://learn.microsoft.com/en-us/fabric/data-engineering/environment-manage-library)
- [Spark configuration in Fabric](https://learn.microsoft.com/en-us/fabric/data-engineering/environment-manage-compute)
