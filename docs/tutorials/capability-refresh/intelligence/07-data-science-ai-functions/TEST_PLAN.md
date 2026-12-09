# 🧪 Test Plan: Capability Refresh Intelligence 07 (data-science-ai-functions)

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (12): `intel-ds-mlflow-experiments`, `intel-ds-ml-model-registry-batch-scoring`, `intel-ds-automl-low-code`, `intel-ds-ml-model-endpoints`, `intel-ds-ml-endpoint-dataflow-gen2`, `intel-ds-ai-functions-notebooks`, `intel-ds-ai-functions-multimodal`, `intel-ds-semantic-link`, `intel-ds-synapseml`, `intel-ds-rag-vector-patterns`, `intel-ds-data-wrangler`, `intel-ds-foundry-tools-prebuilt-ai`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network, no model calls.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/generate_sample_inputs.py --out temp/data-science-ai-functions` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/local_validation.py --inputs temp/data-science-ai-functions` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/preflight.py` (no `FABRIC_*` or `AZURE_*` variables set) | `PREFLIGHT FAILED`, exit 2 |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 1 and step 2 on 2026-12-04 (default seed):

```text
wrote {out-dir}/comments.json (3464 bytes)
wrote {out-dir}/documents.json (284 bytes)
wrote {out-dir}/endpoint_policy.json (585 bytes)
wrote {out-dir}/files.json (424 bytes)
wrote {out-dir}/meters.json (198 bytes)
wrote {out-dir}/questions.json (210 bytes)
wrote {out-dir}/registry.json (2072 bytes)
wrote {out-dir}/runs.json (634 bytes)
wrote {out-dir}/semantic_model.json (4247 bytes)
wrote {out-dir}/slot_daily.json (2750 bytes)
wrote {out-dir}/wrangler.json (541 bytes)
LOCAL SIMULATION - nothing here ran in Fabric
PASS  classify labels are all in the allowed set
PASS  classify agreement 20/20 >= 0.9
PASS  extract returns the expected keys
PASS  similarity stays within 0..1 and self-similarity is 1
PASS  embeddings have fixed dimension and unit length
PASS  embedding is deterministic
PASS  synthetic comments contain no email, SSN or card-like text
PASS  row budget: 20 rows <= 20
PASS  allowed files accepted, zip rejected
PASS  all run metrics positive and finite
PASS  best run is run7 (lowest RMSE)
PASS  PREDICT input columns equal the model signature
PASS  batch scoring keeps the row count
PASS  AutoML leaderboard sorted ascending by metric
PASS  time budget bounds the trial count
PASS  only supported flavors with a schema are accepted
PASS  active versions 3 <= 5
PASS  endpoint CU-seconds 3000 <= budget 5000
PASS  Dataflow caller needs SP flag and Contributor or higher
PASS  every Coin.machine_id resolves to Machines
PASS  measure SUM(Coin[coin_in]) equals independent sum
PASS  z-score anomaly count 1 within 1..5
PASS  retrieval top-1 matches the expected document
PASS  recorded steps give the expected schema and row count
PASS  AI Services and AI functions are separate meter lines
PASS  metered total is within budget
PASS  coverage map has all 12 row ids of the group
PASS  README mentions every row id (missing: [])
PASS  README carries an availability label for every row
PASS  no row in this group is advertised as runnable while deprecated
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note. Check grounding, permissions and schema or bounded metrics; do not compare exact answer text.

- [ ] `intel-ds-mlflow-experiments` (GA): Locally: the best run is the one with the lowest RMSE and all metrics are positive and finite. In the portal: the experiment lists five runs and the same ordering by RMSE.
- [ ] `intel-ds-ml-model-registry-batch-scoring` (GA): Locally: the scoring input has exactly the model signature's columns and the output keeps the row count. In the portal: a new version appears in the registry; Spark-mode AutoML models lack schema logging, so load those through MLflow instead.
- [ ] `intel-ds-automl-low-code` (GA): Locally: the leaderboard is sorted by the metric and the time budget bounds the trial count. In the portal: the run finishes inside its budget and lists trials; lower-confidence GA, so record the label you see.
- [ ] `intel-ds-ml-model-endpoints` (Public preview): Locally: only the supported flavors are accepted, schema-less models are refused, at most 5 versions are active and the CU-second estimate stays under the budget. In the portal: the endpoint scores one row and goes to sleep when idle (preview).
- [ ] `intel-ds-ml-endpoint-dataflow-gen2` (Public preview): Locally: the caller needs the service principal flag and at least Contributor. In the portal: one row is scored; a principal without Contributor is refused.
- [ ] `intel-ds-ai-functions-notebooks` (Unconfirmed): Locally: labels come from the allowed set, extracted records have the expected keys, similarity stays in 0-1 and embeddings have the fixed dimension with unit length. In the notebook: the same schema checks hold; never assert exact text.
- [ ] `intel-ds-ai-functions-multimodal` (Public preview): Locally: only allowed file types under the size limit are accepted and the call budget is not exceeded. In the notebook: the result is one label from the allowed set.
- [ ] `intel-ds-semantic-link` (GA): Locally: every foreign key resolves and the measure equals an independent sum. In the notebook: the measure value equals the same sum on the synthetic model; SemPy Labs functions remain preview.
- [ ] `intel-ds-synapseml` (GA): Locally: a z-score rule flags between 1 and 5 days. In the notebook: the flagged count is in the same small range; Learn recommends AI functions as the simplest path for text tasks.
- [ ] `intel-ds-rag-vector-patterns` (GA): Locally: the top hit for each question is the expected document. In the portal: the same document ranks first; vector indexes are GA for SQL database in Fabric, not for Eventhouse.
- [ ] `intel-ds-data-wrangler` (GA): Locally: applying the recorded steps yields the expected schema and row count. In the portal: the exported function produces the same schema; custom code operations support pandas only.
- [ ] `intel-ds-foundry-tools-prebuilt-ai` (Public preview): Locally: AI Services and AI functions are separate meter lines and the total stays under the budget. In the portal: usage appears under the Copilot and AI meter; bring-your-own-key tools do not.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, optional `max_model_calls` of 20 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with at least Viewer on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: one `step N list <ItemType> -> HTTP 200, <count> item(s)` line per item type (MLExperiment, MLModel, Notebook); the script then repeats the manual portal and notebook steps. It creates and deletes nothing. Model calls stay at zero unless you add `--allow-model-calls N` within the approved cap, and even then the script only prints notebook steps.

Manual checks after the run: the capacity cost for the period stays within the scope budget; Copilot and AI capacity usage matches the number of questions you asked; every portal-only capability has its observation recorded in Section 2.
