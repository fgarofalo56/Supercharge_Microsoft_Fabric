# 🛠️ Operations 08: Resilience and government-cloud boundaries

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 3 (0 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A federal justice analytics office must state, in writing, what it can promise about recovery and which cloud it may use. This walkthrough replays one simulated regional incident on a synthetic timeline to compute RPO and RTO against targets the office sets itself (30 and 240 minutes), prices the two disaster-recovery meters in abstract units, and lists what the documentation says is unavailable in GCC High, so nobody writes a compliance claim the documentation does not support.

Related use case: [Federal Justice Analytics](../../../../use-cases/federal-justice-analytics.md). Related feature pages: [Fabric for US Government](../../../../features/fabric-us-government.md); [Federated Fabric and GCC](../../../../features/federated-fabric-gcc.md); [Disaster recovery and BCDR](../../../../best-practices/disaster-recovery-bcdr.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official article |
|---|---|---|---|
| `ops-onelake-dr-geo-replication` | Disaster recovery capacity setting (OneLake geo-replication), BCDR billing | GA | [Learn](https://learn.microsoft.com/fabric/security/reliability-fabric) |
| `ops-fabric-gcc-high-restrictions` | Fabric for US Government GCC High: item list and restrictions (no CMK, OAP, workspace identity, workspace monitoring, workspace private link, UDF, Fabric IQ items) | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-high) |
| `ops-fabric-gcc-commercial` | Commercial Fabric for GCC customers (dual-environment; no GCC compliance commitments) | GA | [Learn](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-medium) |

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity in a commercial cloud region for the observation steps. A GCC High tenant is needed only for the optional GCC High comparison. |
| Region | Any commercial region where your capacity runs; availability of preview items and of user data functions varies by region and is not assumed. Confirm in the portal before relying on a row. |
| License | Fabric capacity license; the signed-in user needs a Fabric (Free) license plus access on that capacity. |
| Tenant settings | None changed. The Disaster recovery setting is a capacity setting, not a tenant setting. |
| Minimal role / permissions | Capacity administrator for the Disaster recovery capacity setting (a separate written approval; this walkthrough reads the setting by default); any workspace role for the read-only item listing. |
| Authentication for cloud_smoke | `DefaultAzureCredential` with your own signed-in identity (Azure CLI sign-in or equivalent). No secrets in files, flags or this repository. |
| Local tools | Python 3.11.5+ and the repository dependencies (`uv sync`); `azure-identity` is imported only under `--execute`. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_CLOUD_ENVIRONMENT` (`commercial`, `gcc` or `gcc-high`). Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

!!! note "Safety defaults"
    Import, preflight and the local tests change nothing: no tenant setting, no permission, no cloud call. `cloud_smoke.py` is a dry run by default and, with `--execute`, issues only documented read-only GET calls. It implements no mutating call, so there is nothing to roll back from the script. Every state-changing step below is a manual portal step with its own approved scope, rollback, expected result and cost or availability limits.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations, any role-negative check, and for every state-changing step a scope, rollback and limits block. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; read-only calls only.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce, using documented rules. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-08`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in the [sample-input recipe](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/local_validation.py --inputs <out-dir>
```

Expected: each row id prints `PASS` or `PORTAL` (portal-only rows carry at most a structural check), the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<sandbox-workspace>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Disaster recovery capacity setting (OneLake geo-replication), BCDR billing (`ops-onelake-dr-geo-replication`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/reliability-fabric)). **Execution:** not executed in Fabric.

**Documented restrictions:** Capacity setting toggle then 30-day wait; BCDR Storage and BCDR Operations meters; KQL DB/queryset outside OneLake need separate approach; no pair region in some regions

**Feature pages:** [disaster-recovery-bcdr](../../../../best-practices/disaster-recovery-bcdr.md)

**Steps (portal, manual):**

1. Observation only by default: open the capacity settings for `<capacity-name>` and record the current state of the Disaster recovery setting. Do not change it.
2. Read the BCDR billing section of the Learn article and note the two meters: BCDR Storage and BCDR Operations.
3. Local only: run the RPO/RTO arithmetic in Part A.

**Expected observations:** You record the setting's state. The local simulation computes RPO as incident start minus the last replicated checkpoint and RTO as service restored minus incident start, against synthetic targets (30 and 240 minutes). Those targets are not Microsoft figures.

**Role-negative check (expected denial):** A user who is not a capacity admin cannot change the setting.

!!! warning "Admin change: separately approved"
    **Scope:** Capacity `<capacity-name>` only, as a separate written approval from the capacity owner; not part of this walkthrough's default path.

    **Expected result:** Toggling the setting starts a 30-day wait before it takes effect, so it cannot be observed within one session.

    **Rollback:** Turn the setting back off after confirming in the Learn article what happens to replicated data and billing (not verified here); record the toggle date and time.

    **Cost / availability limits:** GA. BCDR Storage and BCDR Operations meters bill additional usage; KQL databases and querysets outside OneLake storage need a separate approach; some regions have no pair region.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-onelake-dr-geo-replication`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Fabric for US Government GCC High: item list and restrictions (no CMK, OAP, workspace identity, workspace monitoring, workspace private link, UDF, Fabric IQ items) (`ops-fabric-gcc-high-restrictions`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-high)). **Execution:** not executed in Fabric.

**Documented restrictions:** GCC High only; FedRAMP High assessment in progress for GCC High; commercial docs do not establish GCC/FedRAMP availability

**Feature pages:** [fabric-us-government](../../../../features/fabric-us-government.md)

**Steps (portal, manual):**

1. Read the Learn page linked above and the [Fabric for US Government feature page](../../../../features/fabric-us-government.md).
2. If, and only if, you operate a GCC High tenant: compare the item types the portal offers with the page's list. Record differences.
3. Local only: run Part A; the boundary table asserts the documented unavailable list and rejects any authorization claim.

**Expected observations:** Documented as unavailable in GCC High: customer-managed keys, outbound access protection, workspace identity, workspace monitoring, workspace private link, user data functions and Fabric IQ items. FedRAMP High assessment for GCC High is in progress: this bundle makes no claim that Fabric is authorized.

**Note:** Commercial documentation does not establish GCC or FedRAMP availability. `cloud_smoke.py` refuses `--execute` unless `FABRIC_CLOUD_ENVIRONMENT=commercial`.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-fabric-gcc-high-restrictions`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Commercial Fabric for GCC customers (dual-environment; no GCC compliance commitments) (`ops-fabric-gcc-commercial`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-medium)). **Execution:** not executed in Fabric.

**Documented restrictions:** Commercial cloud; GCC commitments, CJIS/DFARS/CMMC not covered; Fabric REST API not available to Power BI GCC

**Feature pages:** [fabric-us-government](../../../../features/fabric-us-government.md), [federated-fabric-gcc](../../../../features/federated-fabric-gcc.md)

**Steps (portal, manual):**

1. Read the Learn page linked above and the [federated Fabric GCC page](../../../../features/federated-fabric-gcc.md).
2. Record which environment your tenant is in. A GCC customer using commercial Fabric runs in the commercial cloud.
3. Do not run `cloud_smoke.py --execute` against a Power BI GCC tenant: the Fabric REST API is not available to Power BI GCC.

**Expected observations:** Commercial Fabric for GCC customers carries no GCC compliance commitments: CJIS, DFARS and CMMC are not covered. The local boundary check asserts the empty commitments list.

**Role-negative check (expected denial):** With `FABRIC_CLOUD_ENVIRONMENT=gcc`, `cloud_smoke.py --execute` exits 2 with a message and no call.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-fabric-gcc-commercial`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` with `approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd` and an empty `allow_actions` list (the script implements no mutating call).
3. Run the preflight with the scope file, then the read-only calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> FABRIC_CLOUD_ENVIRONMENT=commercial python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints in the dry-run output are used; each is cited to its Learn page in the script. Polling is capped (10 polls) and retries are capped at 3. Everything that changes state is a portal step in Part B. Fabric Admin APIs are unconfirmed and are not called.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| `cloud_smoke.py --execute` exits 2 about the environment | Expected for `gcc` or `gcc-high`: the script only calls the public commercial endpoint. Use the portal steps. |
| Disaster recovery setting seems to have no effect | A 30-day wait applies after the toggle; check again after it elapses. |
| Region has no pair region | Record it; the Learn article notes some regions lack one. |

## 💰 Cost bounds

Observation and local arithmetic cost nothing extra. Turning the Disaster recovery setting on starts BCDR Storage and BCDR Operations metering, so it is a separately approved change with a written ceiling. Suggested ceiling for the read-only calls: US$1.

## 🧹 Cleanup

Nothing is created by the default path. If you toggled the Disaster recovery setting under a separate approval, revert it as recorded in the rollback line and keep the toggle date and time. Delete your local scratch folder.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Operations bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
