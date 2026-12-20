# 🤖 Capability Refresh Intelligence 07: Data Science Lifecycle, AI Functions and Semantic Link

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Intelligence** › **Data Science Lifecycle, AI Functions and Semantic Link**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud, no model calls). Part B lists **portal and notebook steps** with expected observations taken from the official articles. 4 of 12 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A casino analytics team forecasts daily coin-in per slot machine, scores machines in batch, classifies free-text maintenance comments with AI functions and checks a semantic model's measures from a notebook. The synthetic inputs are 8 machines over 30 days of coin-in, five forecasting runs, a model registry with endpoint versions, 20 short synthetic comments, a tiny document set for retrieval, and a metered-usage list. No comment contains names, emails or numbers that look like personal data (the validator scans for that). The matrix points to a retail demand-forecasting page for the same forecasting pattern.

Use-case page: [Retail demand forecasting](../../../../use-cases/retail-demand-forecasting.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-ds-mlflow-experiments` | ML experiments (MLflow tracking, autologging) in notebooks | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/machine-learning-experiment) |
| `intel-ds-ml-model-registry-batch-scoring` | ML models registry, versions, batch scoring (Spark PREDICT) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/machine-learning-model) |
| `intel-ds-automl-low-code` | AutoML (flaml) and low-code AutoML interface | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/automated-machine-learning-fabric) |
| `intel-ds-ml-model-endpoints` | ML model endpoints (real-time scoring, auto sleep, 5 active versions) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-science/model-endpoints) |
| `intel-ds-ml-endpoint-dataflow-gen2` | Call ML model endpoints from Dataflow Gen2 | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-machine-learning-model-endpoints) |
| `intel-ds-ai-functions-notebooks` | AI Functions in notebooks (pandas/PySpark): classify, extract, summarize, translate, embed, similarity, generate_response | **Unconfirmed** | [Learn](https://learn.microsoft.com/fabric/data-science/ai-functions/overview) |
| `intel-ds-ai-functions-multimodal` | AI Functions multimodal input (images, PDFs, files; aifunc.load, infer_schema) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-science/ai-functions/multimodal-overview) |
| `intel-ds-semantic-link` | Semantic link (SemPy): semantic models in notebooks, measures, relationships | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/semantic-link-overview) |
| `intel-ds-synapseml` | SynapseML in Fabric Spark runtimes (OpenAI, anomaly detection, text analytics) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/synapse-overview) |
| `intel-ds-rag-vector-patterns` | RAG over Fabric data (Eventhouse vector, AI Functions embed, SQL vector indexes GA) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/ai-functions/overview) |
| `intel-ds-data-wrangler` | Data Wrangler (visual pandas/Spark data prep with generated code) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-science/data-wrangler) |
| `intel-ds-foundry-tools-prebuilt-ai` | Foundry Tools in Fabric: prebuilt AI models (Azure OpenAI gpt-5.1/gpt-5-mini, Text Analytics, Translator) and BYOK | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-science/ai-services/ai-services-overview) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant. Availability applies per sub-feature: a GA parent does not make its preview children GA.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | A region where the built-in AI endpoint and Copilot and AI features are available for your capacity; the Foundry Tools row also has a regional list. |
| SKU | F2 or larger (or P1 or larger) paid Fabric capacity. ML model endpoints bill 5 CU-seconds per node per second while active and sleep automatically when idle. |
| License and AI capacity | Fabric capacity with the Copilot and AI setting on. AI functions, the Foundry Tools prebuilt models and AI Services are metered on the Copilot and AI meter (AI Services are reported separately from AI functions). Bring-your-own-key tools are billed by the provider instead. |
| Tenant settings | Cross-geo AI processing if your capacity is outside the US and EU; 'ML models can serve real-time predictions' (preview) for endpoints; service principals for the Dataflow Gen2 endpoint row. |
| Permissions | Contributor on a scratch workspace; Read on the semantic model used by semantic link. |

Runtime note: on Runtime 2.0 (Spark 4.1) pandas AI functions need the temporary `nest_asyncio` workaround described on Learn. `notebook_source.py` in the scripts folder is a Fabric notebook source: every AI step is behind a flag that is off by default and capped by a call budget.

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library plus `pyyaml`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data with a deterministic stub in place of any model. A pass means the demo logic is sound (grounding, permissions, schema, bounded metrics); it says nothing about the service and does not compare model answer text.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/data-science-ai-functions`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/local_validation.py --inputs <out-dir>
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned read-only REST calls each with its documentation link, the portal and notebook steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is **read-only**: it lists workspace items of the types this group uses (`MLExperiment`, `MLModel`, `Notebook`) with the documented List Items API and prints counts. It creates and deletes nothing. Everything else is a portal or notebook step; no preview REST API is called.

To run it you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "max_model_calls": 0, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

`max_model_calls` is optional (default 0, ceiling 20). Model calls are opt-in: `--allow-model-calls N` only prints the bounded notebook steps, and N may not exceed that cap. Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script retries only 429/503 (bounded) and pages at most 5 times.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Expected observations are grounding, permission and schema checks plus bounded metrics, never exact model answer strings. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-ds-mlflow-experiments`: ML experiments (MLflow tracking, autologging) in notebooks

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/machine-learning-experiment))
- **Mode**: Local simulation plus portal
- **Restrictions**: none observed
- **Do**: Run the local run-selection model. In a Fabric notebook, log five runs with MLflow autologging and compare them in the experiment view.
- **Expect**: Locally: the best run is the one with the lowest RMSE and all metrics are positive and finite. In the portal: the experiment lists five runs and the same ordering by RMSE.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: best run by RMSE; then record the portal observation in your run notes.

#### `intel-ds-ml-model-registry-batch-scoring`: ML models registry, versions, batch scoring (Spark PREDICT)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/machine-learning-model))
- **Mode**: Local simulation plus portal
- **Restrictions**: Spark-mode AutoML models lack schema logging for PREDICT (load via MLflow).
- **Do**: Run the local PREDICT-schema check. In the notebook, register the best model, then batch score a table with Spark PREDICT.
- **Expect**: Locally: the scoring input has exactly the model signature's columns and the output keeps the row count. In the portal: a new version appears in the registry; Spark-mode AutoML models lack schema logging, so load those through MLflow instead.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: PREDICT schema and row count; then record the portal observation in your run notes.

#### `intel-ds-automl-low-code`: AutoML (flaml) and low-code AutoML interface

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/automated-machine-learning-fabric))
- **Mode**: Local simulation plus portal
- **Restrictions**: No explicit GA statement or preview banner in observed excerpts (lower-confidence GA). Full fetch of AutoML in Fabric concepts 2026-12-04: no stage banner; flaml.AutoML classification, regression and time-series forecasting, MLflow autolog, Spark parallel trials, flaml.visualization plots
- **Do**: Run the local leaderboard check. In the portal, start a low-code AutoML run (flaml) with a small time budget on the forecasting table.
- **Expect**: Locally: the leaderboard is sorted by the metric and the time budget bounds the trial count. In the portal: the run finishes inside its budget and lists trials; lower-confidence GA, so record the label you see.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: leaderboard and time budget; then record the portal observation in your run notes.

#### `intel-ds-ml-model-endpoints`: ML model endpoints (real-time scoring, auto sleep, 5 active versions)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-science/model-endpoints))
- **Mode**: Local simulation plus portal
- **Restrictions**: Flavors: Keras, LightGBM, Sklearn, XGBoost; no tensor-based or schema-less models; billed 5 CU-seconds/node/s; tenant switch 'ML models can serve real-time predictions' (preview). Whats-new preview row adds runtime/tensor support. Full fetch 2026-12-04 confirms banner "Serve real-time predictions with ML model endpoints (Preview)"; flavors Keras, LightGBM, Sklearn, XGBoost; no tensor or schema-less models; AutoML models supported; 5 CU-seconds per endpoint-version per second per node, up to 3 nodes
- **Do**: Run the local endpoint-policy check. In the portal, enable the tenant switch, activate an endpoint on a registered scikit-learn model and send one synthetic row.
- **Expect**: Locally: only the supported flavors are accepted, schema-less models are refused, at most 5 versions are active and the CU-second estimate stays under the budget. In the portal: the endpoint scores one row and goes to sleep when idle (preview).
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: flavors, 5 versions, CU-second budget; then record the portal observation in your run notes.

#### `intel-ds-ml-endpoint-dataflow-gen2`: Call ML model endpoints from Dataflow Gen2

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-machine-learning-model-endpoints))
- **Mode**: Local simulation plus portal
- **Restrictions**: Service principal + Contributor role; cross-lane with Data Factory.
- **Do**: Run the local access check. In the portal, call the endpoint from a Dataflow Gen2 query using a service principal (preview).
- **Expect**: Locally: the caller needs the service principal flag and at least Contributor. In the portal: one row is scored; a principal without Contributor is refused.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: caller role rule; then record the portal observation in your run notes.

#### `intel-ds-ai-functions-notebooks`: AI Functions in notebooks (pandas/PySpark): classify, extract, summarize, translate, embed, similarity, generate_response

- **Availability**: **Unconfirmed** ([official article](https://learn.microsoft.com/fabric/data-science/ai-functions/overview))

> **Availability:** Stage unconfirmed. The AI Functions overview (updated 2026-09-19) carries no stage banner, the release tracker has no GA row for text AI functions, and the Copilot and AI feature-state table lists AI functions as Preview (source: https://learn.microsoft.com/fabric/data-science/ai-functions/overview). Do not present this as GA.

- **Mode**: Local simulation plus portal
- **Restrictions**: Runtime 2.0/Spark 4.1 needs temporary nest_asyncio workaround for pandas; built-in endpoint, cross-geo AI setting. CONFLICT noted 2026-12-04: AI Functions overview (full fetch) has no stage banner and defaults to gpt-5-mini, but copilot-ai-feature-state lists "Data agent, AI functions, AI services" as Preview. Resolved 2026-12-05: no source states a stage, so the stage is unconfirmed.
- **Do**: Run the local deterministic stub of classify, extract, similarity and embed. In the notebook, set the flag in `notebook_source.py` and run the AI function cell on at most the approved number of rows.
- **Expect**: Locally: labels come from the allowed set, extracted records have the expected keys, similarity stays in 0-1 and embeddings have the fixed dimension with unit length. In the notebook: the same schema checks hold; never assert exact text.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: output schema and bounded metrics; then record the portal observation in your run notes.

#### `intel-ds-ai-functions-multimodal`: AI Functions multimodal input (images, PDFs, files; aifunc.load, infer_schema)

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-science/ai-functions/multimodal-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: none observed
- **Do**: Run the local file-manifest check. In the notebook (preview), classify one synthetic image or PDF with `column_type="path"`.
- **Expect**: Locally: only allowed file types under the size limit are accepted and the call budget is not exceeded. In the notebook: the result is one label from the allowed set.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: file manifest and call budget; then record the portal observation in your run notes.

#### `intel-ds-semantic-link`: Semantic link (SemPy): semantic models in notebooks, measures, relationships

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/semantic-link-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Available in Fabric Runtime 1.2+; SemPy Labs functions remain preview.
- **Do**: Run the local relationship and measure check. In the notebook, read a semantic model's relationships and evaluate one measure with SemPy.
- **Expect**: Locally: every foreign key resolves and the measure equals an independent sum. In the notebook: the measure value equals the same sum on the synthetic model; SemPy Labs functions remain preview.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: relationships and measure; then record the portal observation in your run notes.

#### `intel-ds-synapseml`: SynapseML in Fabric Spark runtimes (OpenAI, anomaly detection, text analytics)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/synapse-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Pre-installed in Fabric PySpark runtimes; Learn recommends AI Functions as simplest path.
- **Do**: Run the local anomaly check. In the notebook, run the SynapseML anomaly detection example on the coin-in series.
- **Expect**: Locally: a z-score rule flags between 1 and 5 days. In the notebook: the flagged count is in the same small range; Learn recommends AI functions as the simplest path for text tasks.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: anomaly count range; then record the portal observation in your run notes.

#### `intel-ds-rag-vector-patterns`: RAG over Fabric data (Eventhouse vector, AI Functions embed, SQL vector indexes GA)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/ai-functions/overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Vector indexes GA applies to SQL database in Fabric (not Eventhouse).
- **Do**: Run the local retrieval check. In the portal, embed the document set with the `embed` AI function and store vectors in an Eventhouse or a SQL database vector index.
- **Expect**: Locally: the top hit for each question is the expected document. In the portal: the same document ranks first; vector indexes are GA for SQL database in Fabric, not for Eventhouse.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: retrieval top-1; then record the portal observation in your run notes.

#### `intel-ds-data-wrangler`: Data Wrangler (visual pandas/Spark data prep with generated code)

- **Availability**: **GA** ([official article](https://learn.microsoft.com/fabric/data-science/data-wrangler))
- **Mode**: Local simulation plus portal
- **Restrictions**: Custom code operations support pandas only; launch from notebook ribbon or a DataFrame cell; exports a reusable function; Spark DataFrames have a separate article.
- **Do**: Run the local generated-code model. In the notebook, open Data Wrangler on a pandas DataFrame, drop nulls, rename one column and export the code.
- **Expect**: Locally: applying the recorded steps yields the expected schema and row count. In the portal: the exported function produces the same schema; custom code operations support pandas only.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: recorded steps; then record the portal observation in your run notes.

#### `intel-ds-foundry-tools-prebuilt-ai`: Foundry Tools in Fabric: prebuilt AI models (Azure OpenAI gpt-5.1/gpt-5-mini, Text Analytics, Translator) and BYOK

- **Availability**: **Public preview** ([official article](https://learn.microsoft.com/fabric/data-science/ai-services/ai-services-overview))
- **Mode**: Local simulation plus portal
- **Restrictions**: Billed on the Copilot and AI meter (AI Services reported separately from AI Functions since 2026-03-17); limited tool set; regional list; BYOK for other tools.
- **Do**: Run the local metering check. In the portal (preview), read the capacity metrics for one small Foundry Tools call, or skip if you are not approved for model calls.
- **Expect**: Locally: AI Services and AI functions are separate meter lines and the total stays under the budget. In the portal: usage appears under the Copilot and AI meter; bring-your-own-key tools do not.
- **Verify**: run `local_validation.py` (Step A2) and see the PASS lines for: simulated: separate meter lines; then record the portal observation in your run notes.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| AI function raises an event-loop error in pandas | On Runtime 2.0 apply the documented `nest_asyncio` workaround; do not switch to unofficial packages. |
| PREDICT fails with a schema error | The model was logged without a signature (common for Spark-mode AutoML); reload through MLflow or re-log with a signature. |
| Endpoint cannot be activated | Check the tenant switch, the flavor (Keras, LightGBM, scikit-learn, XGBoost) and that the model has a schema. |
| AI call refused or throttled | Check the Copilot and AI setting, cross-geo processing and capacity headroom; do not retry in a loop. |
| Smoke test returns HTTP 403 for an item type | Your identity lacks Viewer on the workspace; request it or record the refusal as the expected permission result. |
| Smoke test returns HTTP 429 | The script honours Retry-After up to 60 seconds and 4 attempts; wait and rerun once. |

## 💰 Cost bounds

Local simulation costs nothing and makes no model call. AI functions, multimodal AI functions and Foundry Tools draw on the Copilot and AI meter; the notebook caps rows with `CALL_BUDGET` (default 0, so nothing runs until you change it) and scope `max_model_calls` (ceiling 20). A model endpoint bills 5 CU-seconds per node per second while active: activate it, score one row, then deactivate or let it sleep. AutoML and MLflow runs use Spark capacity for their duration; keep the time budget under 5 minutes.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Smoke test: creates nothing, deletes nothing.
- Portal: deactivate the model endpoint first, then delete only the experiment, model versions, notebook and dataflow you created, recorded by name and item id in your run notes.
- Remove the service principal's workspace role only if you added it for the Dataflow Gen2 row.

## 🔗 Related

- [AutoML and model endpoints](../../../../features/automl-model-endpoints.md)
- [AI functions and SynapseML](../../../../features/ai-functions-and-synapseml.md)
- [Semantic link](../../../../features/semantic-link.md)
- [Use case: Retail demand forecasting](../../../../use-cases/retail-demand-forecasting.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `data-science-ai-functions`)
