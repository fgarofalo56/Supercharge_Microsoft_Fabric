# 📊 Capability Refresh: Analytics bundle

> **Last Updated**: 2026-12-04 | **Status**: Authoring-phase demos | **Maintainer**: Documentation Team

> **🏠 [Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > **📖 [Tutorials](../../index.md)** > **📊 Capability Refresh: Analytics**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this bundle has been run in a Fabric tenant. Each group has a local pandas simulation (clearly labelled, not Fabric execution), a portal checklist and a dry-run-by-default cloud smoke script. Preview capabilities are labelled and not advertised as runnable.

## What is in the bundle

Ten groups cover the analytics rows of the [capability coverage matrix](../../../validation/fabric-capability-coverage.yaml). Each group folder holds a walkthrough `README.md` and a `TEST_PLAN.md`; the runnable material lives under `scripts/demos/fabric-capability-refresh/analytics/<group>/`.

| # | Group | Capabilities (preview) | Walkthrough | Test plan |
|---|---|---|---|---|
| 01 | Lakehouse schemas, shortcut transformations, delegation and maintenance | 13 (4) | [README](01-lakehouse-schemas-shortcuts-maintenance/README.md) | [TEST_PLAN](01-lakehouse-schemas-shortcuts-maintenance/TEST_PLAN.md) |
| 02 | Spark Runtime 2.0, custom pools, drivers and performance measurement | 21 (9) | [README](02-spark-runtime-compute-performance/README.md) | [TEST_PLAN](02-spark-runtime-compute-performance/TEST_PLAN.md) |
| 03 | Notebook portability, auto-binding and AI-assisted authoring | 8 (5) | [README](03-notebook-portability-authoring/README.md) | [TEST_PLAN](03-notebook-portability-authoring/TEST_PLAN.md) |
| 04 | Materialized lake views: SQL/PySpark authoring and optimal refresh | 6 (3) | [README](04-materialized-lake-views/README.md) | [TEST_PLAN](04-materialized-lake-views/TEST_PLAN.md) |
| 05 | OneLake open formats: Iceberg/Delta virtualization, table APIs, interop (forward link: written by the parallel lane) | 7 (1) | [README](05-onelake-open-formats-interop/README.md) | [TEST_PLAN](05-onelake-open-formats-interop/TEST_PLAN.md) |
| 06 | Warehouse T-SQL, clone, time travel, snapshots, ingestion and CI/CD (forward link: written by the parallel lane) | 18 (10) | [README](06-warehouse-development-recovery/README.md) | [TEST_PLAN](06-warehouse-development-recovery/TEST_PLAN.md) |
| 07 | Warehouse performance features and SQL analytics endpoint behavior (forward link: written by the parallel lane) | 12 (5) | [README](07-warehouse-performance-sql-endpoint/README.md) | [TEST_PLAN](07-warehouse-performance-sql-endpoint/TEST_PLAN.md) |
| 08 | Direct Lake modes, PBIP/TMDL dev loop, distribution and report authoring (forward link: written by the parallel lane) | 34 (13) | [README](08-semantic-models-direct-lake-reports/README.md) | [TEST_PLAN](08-semantic-models-direct-lake-reports/TEST_PLAN.md) |
| 09 | Warehouse security, OPENROWSET over drifting files and hybrid search | 3 (1) | [README](09-warehouse-security-openrowset-search/README.md) | [TEST_PLAN](09-warehouse-security-openrowset-search/TEST_PLAN.md) |
| 10 | Table health check, file-based materialized lake views and smart hot cache | 3 (2) | [README](10-table-health-mlv-files-hot-cache/README.md) | [TEST_PLAN](10-table-health-mlv-files-hot-cache/TEST_PLAN.md) |

Total: **125** capabilities across the ten groups (**53** public preview).

## How to use a group

1. Read the group README banner and prerequisites (region, SKU, license, tenant settings, permissions).
2. Run the local simulation from the repository root: generate the sample inputs, then `local_validation.py`. This models documented rules with pandas and is **not** Fabric execution.
3. Follow the portal steps per capability and compare against the stated row counts and numbers.
4. Optionally dry-run `cloud_smoke.py`. Executing it needs an approved scope file; see each `TEST_PLAN.md` section 3.

Scripts and conventions: `scripts/demos/fabric-capability-refresh/analytics/README.md`.

## Related

- [Feature pages](../../../features/index.md) | [Use cases](../../../use-cases/index.md) | [Coverage matrix](../../../validation/fabric-capability-coverage.yaml) | [Audit](../../../validation/fabric-capability-audit.md)
