# Test plan: Data movement 09: Event triggers and schema checks

!!! warning "Not executed in Fabric (as of 2026-12-19)"
    The portal steps were not executed in Fabric. The local steps run a **simulation** in plain Python over fictional events. No cloud result is recorded in this plan.

> **Bundle:** [Data movement](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 3 (1 public preview)

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/generate_sample_inputs.py --out temp/data-movement-09
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/local_validation.py --inputs temp/data-movement-09
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/preflight.py
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/cloud_smoke.py
```

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/data-movement-09` | `wrote 3 files (... bytes) to temp/data-movement-09`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/data-movement-09` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)`; 18 event lines; 3 lines starting `PASS` for the row ids; `PASS  README mentions all 3 row ids and every rule constant`; last line `3/3 simulated rows checked, 0 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` variables | `PREFLIGHT FAILED (nothing was contacted):` and one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |
| `cloud_smoke.py --execute` | `ERROR: --execute requires --scope-file.`; exit 2 |

The event table covers every fixture event: 5 fired or accepted, 9 not fired or dropped, 1 untyped pass-through and 3 malformed, with the outcome and the reason asserted for each. A failed assertion prints `FAIL <row-id>: <case>: <reason>` and exits 1.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result; record `observed differently` or `not offered in this tenant` rather than skipping. Steps are in the [README](README.md).

- [ ] **P-01** `dm-pipelines-event-triggers`: a matching file starts the pipeline and a file of the wrong type does not; `FileName` is filled for the triggered run and null for a manual run. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `intel-activator-onelake-item-rules`: the failed-process template alerts for a failed run and not for a succeeded run; a rule in another region than the item is not supported. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03 (preview)** `intel-eventstream-schema-aware-eventstreams`: in a new schema-aware eventstream, a conforming event arrives, nonconforming events are dropped and appear as validation errors in the runtime logs, and a source with no schema set stays untyped. Preview feature: record what you see, since it can change. Outcome: ____ (observed / observed differently / not offered)

**Denied-access check (required).** Repeat the creation step in P-01 as a user with only the Viewer role:

- [ ] A user without edit rights cannot create the trigger (expected: the Trigger action is missing or returns access denied).
- [ ] The denied user did NOT gain access by any workaround (no role was granted to make the test pass).

**Rollback check.**

- [ ] The trigger, the rule, the eventstream, the schema set and the test files you created are deleted.

## 3. Cloud smoke test

**Not executed in Fabric (as of 2026-12-19).** No result table is filled in for this section.

`cloud_smoke.py` contacts nothing and has no mutating operation, so there is no scripted cloud step to approve. Anything in Part B is a manual portal action and needs its own written approval (who, when, ticket) and a sandbox workspace.

Result table (fill in when someone with approval runs the portal steps):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
