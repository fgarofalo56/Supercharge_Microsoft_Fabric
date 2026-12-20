# 🛠️ Operations, governance and security: demo bundle

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric for every group

---

## What this bundle is

Ten grouped, reproducible demos for the capacity, governance, security, networking, monitoring, DevOps, extensibility and resilience capabilities tracked in the dated capability matrix. Each group has a business use case, a walkthrough, a test plan that keeps *local simulation*, *portal validation* and *cloud smoke evidence* apart, and a set of Python scripts under `scripts/demos/fabric-capability-refresh/operations/<group>/`.

**Read-only by default.** Every group starts from a read-only posture assessment. Administrative changes (surge protection rules, network policies, keys, tenant settings) are never made during import, preflight or the local tests, and each one needs a separately approved scope, a recorded prior value, an expected result, a rollback and a cost or availability limit before anyone runs it.

## Groups

| # | Group | Matrix rows (preview) | Walkthrough | Test plan |
|---|---|---|---|---|
| 01 | Capacity, surge protection, autoscale billing and cost | 17 (5) | [README](01-capacity-surge-cost/README.md) | [TEST_PLAN](01-capacity-surge-cost/TEST_PLAN.md) |
| 02 | Governance, catalog, policies, labels and connections | 28 (9) | [README](02-governance-catalog-policies/README.md) | [TEST_PLAN](02-governance-catalog-policies/TEST_PLAN.md) |
| 03 | OneLake data security and access control | 7 (1) | [README](03-onelake-data-security/README.md) | [TEST_PLAN](03-onelake-data-security/TEST_PLAN.md) |
| 04 | Private links, outbound access protection, managed endpoints and keys | 21 (5) | [README](04-network-isolation-and-keys/README.md) | [TEST_PLAN](04-network-isolation-and-keys/TEST_PLAN.md) |
| 05 | Workspace monitoring, audit logs and diagnostics | 11 (7) | [README](05-monitoring-and-audit/README.md) | [TEST_PLAN](05-monitoring-and-audit/TEST_PLAN.md) |
| 06 | Git, deployment pipelines, plans, variable libraries, fabric-cicd and APIs | 14 (7) | [README](06-devops-lifecycle/README.md) | [TEST_PLAN](06-devops-lifecycle/TEST_PLAN.md) |
| 07 | Extensibility toolkit and user data functions | 3 (1) | [README](07-extensibility-and-udf/README.md) | [TEST_PLAN](07-extensibility-and-udf/TEST_PLAN.md) |
| 08 | Resilience and government-cloud boundaries | 3 (0) | [README](08-resilience-and-government-clouds/README.md) | [TEST_PLAN](08-resilience-and-government-clouds/TEST_PLAN.md) |
| 09 | Safe public sharing (Publish to web and model exposure) | 2 (0) | [README](09-safe-public-sharing/README.md) | [TEST_PLAN](09-safe-public-sharing/TEST_PLAN.md) |
| 10 | Recovery windows: backups, reseed, workspace and item retention | 4 (0) | [README](10-recovery-windows/README.md) | [TEST_PLAN](10-recovery-windows/TEST_PLAN.md) |

Groups 05 to 08 are authored in a parallel lane and may be added to the site after groups 01 to 04; until their pages exist, their links are forward links.

## How to use a group

1. Read the README banner and prerequisites; decide which rows you can legitimately provision and which role you actually hold.
2. Run Part A (local simulation) to see the expected-result invariants. It needs only Python 3.11.5+ and this repository's dependencies.
3. Walk Part B in an approved sandbox with the lowest role that works, recording observed / observed differently / not offered for each row, including the denied-access check.
4. Run the cloud smoke test only with written approval and a scope file; otherwise leave it as *not executed*.

## Conventions shared by all groups

- **Availability** is GA or public preview as of 2026-12-04, with the official article linked per row. Preview rows are labelled preview; unconfirmed or roadmap items are never presented as runnable.
- **Synthetic data only.** Inputs are seeded and deterministic; identifiers are salted hashes using `FABRIC_POC_HASH_SALT` (any non-secret demo value). No real secrets or personal data.
- **No import-time side effects.** Scripts make no network call unless you pass `--assess` (read-only) or `--execute` (approved scope only) to `cloud_smoke.py`.
- **Unsupported automation is not invented.** Where no documented REST API was verified, the walkthrough gives portal steps and expected observations.
- **Cleanup targets exact resource ids** you created and recorded; never wildcards or name patterns.
- **No permission grants.** The demos never grant roles or change tenant settings to make a test pass; a denied-access result is the expected outcome of the role-negative checks.
- Compliance and regional availability (for example GCC or FedRAMP) are **not** established by these demos.

## Related

- [Tutorials index](../../index.md)
- Scripts and conventions: `scripts/demos/fabric-capability-refresh/operations/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../validation/fabric-capability-coverage.yaml)
