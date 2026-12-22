---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Apache Airflow Job - Managed Orchestration in Fabric
type: feature
---
# 🌬️ Apache Airflow Job - Managed Orchestration in Fabric

<div align="center" markdown>

**Enterprise-Grade DAG Orchestration Without Infrastructure Management**

![Category](https://img.shields.io/badge/Category-Orchestration-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

## Availability (as of 2026-12-04)

The **Status** badge above is this page's authoring status, not product availability.

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Apache Airflow job | **GA** (stage inferred) | [Apache Airflow job concepts](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-concepts) | 2026-12-04 | No stage banner on the article, so GA is inferred. Airflow 2.10.5 and Python 3.12; Airflow version fixed per job; private networks and virtual networks are not supported; not available on Free or PPU workspaces; region list in the article |
| Running Fabric items from DAGs (`MSFabricRunJobOperator`) | **GA** (stage inferred) | [Tutorial: Run a Fabric item using Apache Airflow DAGs](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-run-fabric-item-job) | 2026-12-04 | Runs notebooks, dbt jobs, Copy jobs, Spark job definitions, pipelines, semantic model refresh and user data functions. Service principal authentication is documented; the tenant setting **Service principals can call Fabric public APIs** must be enabled. Workspace identity authentication is **not** documented in this article, so earlier claims on this page were removed |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability.

> 🧪 **Hands-on walkthrough:** [Pipelines, orchestration and gateways](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md)

---

## Overview

Apache Airflow Job in Microsoft Fabric provides a fully managed Airflow 2.x environment within the Fabric platform. It lets data engineers author DAGs (Directed Acyclic Graphs) using the familiar Airflow Python SDK while benefiting from Fabric's integrated security, capacity management, and monitoring.

This is the right choice when your orchestration needs exceed what Fabric Pipelines can express -- complex branching logic, dynamic task generation, cross-system dependencies, or teams with existing Airflow expertise.

### Key Capabilities

| Capability | Description |
|------------|-------------|
| **Managed infrastructure** | No VMs, no Kubernetes, no Airflow metadata DB to manage |
| **Airflow 2.10.5** | Managed Airflow version (fixed per job) with Python 3.12 |
| **Fabric provider** | `MSFabricRunJobOperator` runs Fabric items (notebooks, pipelines, Copy jobs, dbt jobs, Spark job definitions, semantic model refresh, user data functions) |
| **Git sync** | DAGs sync from Git repo (GitHub, Azure DevOps) |
| **Python packages** | Install custom packages via requirements.txt |
| **Service principal auth** | Authenticate DAG calls to Fabric APIs with a service principal stored in an Airflow connection |
| **CU-based billing** | Compute charged against Fabric capacity |

---

## Architecture

```mermaid
graph TB
    subgraph "Apache Airflow Job (Managed)"
        SCHED[Scheduler]
        WEB[Airflow UI]
        EXEC[Executor Pool]
        META[(Metadata DB)]
        SCHED --> EXEC
        SCHED --> META
        WEB --> META
    end

    subgraph "DAG Sources"
        GIT[Git Repository]
        UI[Fabric Portal Editor]
    end

    GIT --> SCHED
    UI --> SCHED

    subgraph "Fabric Services"
        NB[Notebooks]
        PIPE[Pipelines]
        LH[Lakehouse]
        EH[Eventhouse]
        WH[Warehouse]
    end

    EXEC --> NB
    EXEC --> PIPE
    EXEC --> LH
    EXEC --> EH
    EXEC --> WH

    subgraph "External"
        REST[REST APIs]
        BLOB[Azure Blob]
        SQL[Azure SQL]
    end

    EXEC --> REST
    EXEC --> BLOB
    EXEC --> SQL
```

---

## When to Use Airflow vs Alternatives

### Decision Matrix

| Criterion | Fabric Pipeline | Airflow Job | Spark Job Definition |
|-----------|----------------|-------------|---------------------|
| **Simple ETL** | Excellent | Overkill | Overkill |
| **Complex branching** | Limited | Excellent | N/A |
| **Dynamic task generation** | No | Yes (expand) | No |
| **External system deps** | Some connectors | Full Python ecosystem | No |
| **Team expertise** | Low barrier | Airflow knowledge needed | Spark knowledge needed |
| **Retry/backfill** | Basic | Advanced (catchup, backfill) | Basic |
| **Cross-workspace** | Via REST | Native operators | Single workspace |
| **Scheduling** | Cron + trigger | Cron + sensors + datasets | Cron only |
| **Monitoring** | Pipeline runs view | Airflow UI + Gantt charts | Spark UI |
| **CI/CD** | fabric-cicd | Git sync + DAG tests | fabric-cicd |
| **Cost** | CU per activity | CU for scheduler + workers | CU per job |

### Decision Flowchart

```mermaid
flowchart TD
    A[Orchestration need?] --> B{Complex dependencies or branching?}
    B -->|No| C{Simple copy/transform?}
    C -->|Yes| D[Fabric Pipeline]
    C -->|No| E{Pure Spark workload?}
    E -->|Yes| F[Spark Job Definition]
    E -->|No| D
    B -->|Yes| G{Team knows Airflow?}
    G -->|Yes| H[Airflow Job]
    G -->|No| I{Dynamic task count?}
    I -->|Yes| H
    I -->|No| J{External system sensors?}
    J -->|Yes| H
    J -->|No| D
```

---

## Environment Setup

### Creating an Airflow Job

1. In your Fabric workspace, select **+ New** > **Apache Airflow Job**
2. Name the job (e.g., `casino-medallion-orchestrator`)
3. Configure Git sync (recommended) or use the built-in editor

### Git Sync Configuration

```yaml
# .airflow/config.yaml
git_sync:
  repository: https://github.com/contoso/fabric-dags.git
  branch: main
  dags_folder: dags/
  sync_interval_seconds: 60
  credentials:
    type: pat  # or ssh
    secret_name: github-pat  # from Key Vault
```

### Python Dependencies

```text
# requirements.txt
apache-airflow-providers-microsoft-fabric==1.2.0
great-expectations==0.18.0
delta-spark==3.1.0
requests==2.31.0
pydantic==2.5.0
```

### Environment Variables

```python
# Set in Airflow Job configuration, NOT in DAG code
# These are available to all DAGs in the job

# Fabric workspace settings
FABRIC_WORKSPACE_ID = "your-workspace-id"
FABRIC_LAKEHOUSE_NAME = "lh_bronze"

# Business configuration
CTR_THRESHOLD = "10000"
RETENTION_DAYS = "365"
ENVIRONMENT = "prod"
```

---

## DAG Authoring Patterns

All Fabric item calls in this page use the one operator documented by Microsoft, `MSFabricRunJobOperator` from `airflow.providers.microsoft.fabric.operators.run_item` ([tutorial](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-run-fabric-item-job)). Earlier revisions of this page used operators and clients (`FabricNotebookOperator`, `FabricPipelineOperator`, `FabricLakehouseSensor`, `FabricSqlOperator`, `FabricRestOperator`, `FabricSparkJobOperator`, `fabric.onelake`, `fabric.eventhouse`, `fabric.sqlendpoint`) that cannot be found in official documentation; they were removed. Portal alternative: on the Airflow job canvas select **Run Fabric artifact**, pick connection, workspace, item type and item, name the DAG, set max timeout and **Deferrable execution**, then **Create**.

### Prerequisites for the DAG

1. In the Airflow job **Settings > Environment configuration**, enable **triggers** (needed for deferrable operators).
2. Enable the tenant setting that lets service principals call Fabric public APIs, create a service principal, grant it `Item.Read.All` and `Item.Execute.All` (or item-specific permissions) and add it as a **Contributor** on the workspace holding the items.
3. Add an Airflow connection (Fabric UI **Add connection**, or the Airflow UI with `tenantId`, `scopes` and optional `clientSecret` in **Extra**). Keep the secret out of the DAG.

### Pattern 1: Medallion chain (casino)

```python
from datetime import datetime
from airflow import DAG
from airflow.providers.microsoft.fabric.operators.run_item import MSFabricRunJobOperator

with DAG(
    dag_id="casino_medallion_pipeline",
    schedule_interval="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
) as dag:

    def run_notebook(task_id, item_id):
        return MSFabricRunJobOperator(
            task_id=task_id,
            fabric_conn_id="fabric_conn",
            workspace_id="<workspace_id>",
            item_id=item_id,
            job_type="RunNotebook",      # case sensitive
            wait_for_termination=True,
            deferrable=True,
        )

    bronze = run_notebook("bronze_slot_telemetry", "<bronze_notebook_id>")
    silver = run_notebook("silver_slot_cleansed", "<silver_notebook_id>")
    gold = run_notebook("gold_slot_performance", "<gold_notebook_id>")

    bronze >> silver >> gold
```

`job_type` examples from the article: `RunNotebook`, `sparkjob`, `Pipeline` (case sensitive). For other item types, follow the article for the correct value.

### Pattern 2: Dynamic per-agency fan-out (federal)

Standard Airflow dynamic task mapping works with the same operator: generate one task per agency from a Python list and pass each agency's notebook or pipeline item ID. Only the Fabric call is Fabric-specific; branching, mapping and TaskFlow behave as in Apache Airflow.

### Pattern 3: Waiting for data

No Fabric-specific sensor is documented. Gate downstream tasks on an upstream Fabric item that validates arrival (a notebook or pipeline run by `MSFabricRunJobOperator` that fails when data is missing), or use standard Apache Airflow sensors.

---

## Fabric Item Operator Reference

| Operator | Purpose | Key parameters (as documented) |
|----------|---------|--------------------------------|
| `MSFabricRunJobOperator` | Run a Fabric item job | `fabric_conn_id`, `workspace_id`, `item_id`, `job_type`, `wait_for_termination`, `deferrable` |

See the [operators tutorial](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-run-fabric-item-job) for supported item types.

---

## Monitoring and Logging

### Airflow UI

The managed Airflow job provides the full Airflow web UI:

- **DAG view**: DAG dependency graphs and run history
- **Tree view**: Run status across dates
- **Gantt chart**: Task duration analysis
- **Task logs**: Stdout/stderr for each task execution

### Integration with Fabric Monitoring

Monitor DAG runs in the Airflow job UI (results pane under the DAG file) or in the Airflow UI, where an external link opens the Fabric item run and XCom shows task outputs. A custom Eventhouse client call shown in earlier revisions is not documented and was removed; to centralize run metrics, query run history through documented Fabric monitoring surfaces (for example [Workspace Monitoring](workspace-monitoring.md)).

---

## CI/CD for DAGs

### Repository Structure

```
airflow-dags/
├── dags/
│   ├── casino_medallion.py
│   ├── federal_pipeline.py
│   ├── data_quality.py
│   └── utils/
│       ├── __init__.py
│       ├── fabric_helpers.py
│       └── quality_checks.py
├── tests/
│   ├── test_casino_medallion.py
│   ├── test_federal_pipeline.py
│   └── conftest.py
├── requirements.txt
├── .airflow/
│   └── config.yaml
└── .github/
    └── workflows/
        └── test-dags.yml
```

### DAG Testing

```python
# tests/test_casino_medallion.py
import pytest
from airflow.models import DagBag

@pytest.fixture
def dagbag():
    return DagBag(dag_folder="dags/", include_examples=False)

def test_dag_loads(dagbag):
    assert "casino_medallion_pipeline" in dagbag.dags
    assert dagbag.import_errors == {}

def test_dag_structure(dagbag):
    dag = dagbag.get_dag("casino_medallion_pipeline")
    assert len(dag.tasks) >= 9  # 3 bronze + 1 quality + 3 silver + 2 gold
    
    # Verify bronze tasks have no upstream dependencies
    bronze_tasks = [t for t in dag.tasks if t.task_id.startswith("bronze_")]
    for task in bronze_tasks:
        assert len(task.upstream_list) == 0

def test_no_cycles(dagbag):
    dag = dagbag.get_dag("casino_medallion_pipeline")
    # Airflow will raise if there's a cycle during parsing
    assert dag is not None
```

### GitHub Actions Workflow

```yaml
# .github/workflows/test-dags.yml
name: Test Airflow DAGs
on:
  pull_request:
    paths: ['dags/**', 'tests/**']

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: |
          pip install apache-airflow==2.9.0 pytest
          pip install -r requirements.txt
      - run: pytest tests/ -v
```

---

## Casino Implementation

The full casino medallion DAG (shown above in Pattern 1) orchestrates:

1. **Bronze**: Parallel ingestion of slot telemetry, table games, and player tracking
2. **Quality gate**: Great Expectations validation before silver processing
3. **Silver**: Cleansing, deduplication, PII hashing
4. **Gold**: KPI computation, compliance reporting, revenue dashboards

### Compliance-Specific Tasks

Run the CTR backlog check as a Fabric notebook or pipeline (for example the gold compliance validation notebook) triggered with `MSFabricRunJobOperator`; the DAG fails when that item fails, so no direct SQL client is needed inside the DAG. An earlier inline `fabric.sqlendpoint` client example was removed because it is not documented.

---

## Federal Agency Implementation

The dynamic federal pipeline (shown in Pattern 2) processes all six agencies in parallel with per-agency freshness checks. Each agency follows the same medallion flow but with agency-specific notebooks.

### Cross-Agency Quality Report

```python
@task
def cross_agency_quality_report(agency_results: list):
    """Aggregate quality metrics across all federal agencies."""
    report = {
        "report_date": datetime.utcnow().isoformat(),
        "agencies": {},
        "overall_pass_rate": 0
    }
    
    passed = 0
    for result in agency_results:
        agency = result["agency"]
        report["agencies"][agency] = {
            "status": result["status"],
            "row_count": result.get("row_count", 0),
            "quality_score": result.get("quality_score", 0)
        }
        if result["status"] == "passed":
            passed += 1
    
    report["overall_pass_rate"] = passed / len(agency_results)
    return report
```

---

## Limitations

| Limitation | Details |
|------------|---------|
| **Networking** | Private networks and virtual networks are not supported |
| **Airflow version** | Fixed per job (Airflow 2.10.5, Python 3.12 at verification) |
| **Workspace type** | Not available on Free or PPU workspaces; region list applies |
| **Authentication** | Service principal, or workspace identity (Public preview), see [workspace identity for Apache Airflow jobs](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-workspace-identity) |
| **Other limits** | Earlier revisions listed task, XCom and executor limits that are not in the official articles; check the concepts article for current limits |

---

## References

- [Apache Airflow Job in Fabric](https://learn.microsoft.com/en-us/fabric/data-factory/apache-airflow-jobs-concepts)
- [Fabric Airflow operators](https://learn.microsoft.com/en-us/fabric/data-factory/apache-airflow-jobs-run-fabric-item-job)
- [Airflow best practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- [Fabric Pipeline comparison](https://learn.microsoft.com/en-us/fabric/data-factory/pipeline-overview)
- [Git sync for Airflow DAGs](https://learn.microsoft.com/en-us/fabric/data-factory/apache-airflow-jobs-sync-git-repo)
