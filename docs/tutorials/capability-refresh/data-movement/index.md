# 🚚 Data movement and operational databases: demo bundle

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric for every group

---

## What this bundle is

Nine grouped, reproducible demos for the Data Factory, mirroring, Dataflow Gen2, migration, pipeline-orchestration, operational-database and Fabric Apps capabilities tracked in the dated capability matrix. Each group has a business use case, a walkthrough, a test plan that keeps *local simulation*, *portal validation* and *cloud smoke evidence* apart, and a set of Python scripts under `scripts/demos/fabric-capability-refresh/data-movement/<group>/`.

## Groups

| # | Group | Matrix rows (preview) | Walkthrough | Test plan |
|---|---|---|---|---|
| 01 | Copy job: full, watermark and log-based CDC, connectors and operations | 16 (5) | [README](01-copy-job-incremental-cdc/README.md) | [TEST_PLAN](01-copy-job-incremental-cdc/TEST_PLAN.md) |
| 02 | Mirroring: database sources, extended capabilities and change feed | 18 (3) | [README](02-mirroring-database-sources/README.md) | [TEST_PLAN](02-mirroring-database-sources/TEST_PLAN.md) |
| 03 | Mirroring: catalogs, open mirroring and platform sources | 6 (4) | [README](03-mirroring-catalog-and-open/README.md) | [TEST_PLAN](03-mirroring-catalog-and-open/TEST_PLAN.md) |
| 04 | Dataflow Gen2 authoring, diagnostics and AI-assisted authoring | 14 (8) | [README](04-dataflow-gen2-authoring/README.md) | [TEST_PLAN](04-dataflow-gen2-authoring/TEST_PLAN.md) |
| 05 | Migration assessment: mapping data flows, ADF/Synapse, Teradata | 7 (5) | [README](05-migration-assessment/README.md) | [TEST_PLAN](05-migration-assessment/TEST_PLAN.md) |
| 06 | Pipelines, Airflow, dbt, gateways and connection governance | 23 (14) | [README](06-pipelines-orchestration-gateways/README.md) | [TEST_PLAN](06-pipelines-orchestration-gateways/TEST_PLAN.md) |
| 07 | SQL database, Cosmos DB, HorizonDB and Database Hub | 13 (8) | [README](07-operational-databases-hub/README.md) | [TEST_PLAN](07-operational-databases-hub/TEST_PLAN.md) |
| 08 | Fabric Apps and translytical write-back | 5 (4) | [README](08-apps-writeback/README.md) | [TEST_PLAN](08-apps-writeback/TEST_PLAN.md) |
| 09 | Event triggers and schema-aware eventstream checks | 3 (1) | [README](09-event-triggers-schema-checks/README.md) | [TEST_PLAN](09-event-triggers-schema-checks/TEST_PLAN.md) |

Groups 05 to 08 are authored in a parallel lane and may be added to the site after groups 01 to 04; until their pages exist, their links are forward links.

## How to use a group

1. Read the README banner and prerequisites; decide which rows you can legitimately provision.
2. Run Part A (local simulation) to see the expected-result invariants. It needs only Python 3.11.5+ and this repository's dependencies.
3. Walk Part B in an approved sandbox, recording observed / observed differently / not offered for each row.
4. Run the cloud smoke test only with written approval and a scope file; otherwise leave it as *not executed*.

## Conventions shared by all groups

- **Availability** is GA or public preview as of 2026-12-04, with the official article linked per row. Preview rows are labelled preview; unconfirmed or roadmap items are never presented as runnable.
- **Synthetic data only.** Inputs are seeded and deterministic; identifiers are salted hashes using `FABRIC_POC_HASH_SALT` (any non-secret demo value). No real secrets, patient or player identifiers.
- **No import-time side effects.** Scripts make no network call unless you pass `--execute` to `cloud_smoke.py` with an approved scope file.
- **Unsupported automation is not invented.** Where no documented REST API was verified, the walkthrough gives portal steps and expected observations.
- **Cleanup targets exact resource ids** you created and recorded; never wildcards or name patterns.
- Compliance and regional availability (for example GCC or FedRAMP) are **not** established by these demos.

## Related

- [Tutorials index](../../index.md)
- Scripts and conventions: `scripts/demos/fabric-capability-refresh/data-movement/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../validation/fabric-capability-coverage.yaml)
