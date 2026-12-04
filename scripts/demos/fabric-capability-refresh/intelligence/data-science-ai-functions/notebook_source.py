# Databricks notebook source
# MAGIC %md
# MAGIC # Intelligence 07: AI functions with a call budget (Fabric notebook source)
# MAGIC
# MAGIC **Not executed in Fabric (as of 2026-12-04).** Every AI step below is behind
# MAGIC `RUN_AI_FUNCTIONS`, which is `False` by default, and capped by `CALL_BUDGET` rows.
# MAGIC Use only the synthetic comments written by `generate_sample_inputs.py`; never real data.
# MAGIC
# MAGIC ## Runtime notes
# MAGIC - Fabric Runtime 2.0 (Spark 4.1): pandas AI functions need the temporary `nest_asyncio`
# MAGIC   workaround described on Learn (AI functions, Runtime 2.0 workarounds).
# MAGIC - Validate **schema, label sets and counts**, never exact generated text.
# MAGIC - AI functions draw on the Copilot and AI capacity meter.
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/features/ai-functions-and-synapseml.md`
# MAGIC - `docs/features/semantic-link.md`
# MAGIC - `docs/features/automl-model-endpoints.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

import json

import pandas as pd

RUN_AI_FUNCTIONS = False  # opt in explicitly; costs Copilot and AI capacity
CALL_BUDGET = 0  # max rows to send; keep at or below the approved max_model_calls
LABELS = ["hardware", "software", "cosmetic"]
COMMENTS_PATH = (
    "Files/synthetic/comments.json"  # upload the generated comments.json here
)

print(f"RUN_AI_FUNCTIONS={RUN_AI_FUNCTIONS} CALL_BUDGET={CALL_BUDGET}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load synthetic comments (bounded)

# COMMAND ----------

with open(f"/lakehouse/default/{COMMENTS_PATH}", encoding="utf-8") as handle:
    comments = json.load(handle)
df = pd.DataFrame(comments).head(max(CALL_BUDGET, 0))
print(f"rows selected for AI functions: {len(df)} (budget {CALL_BUDGET})")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Classify (pandas AI function, opt-in)

# COMMAND ----------

if RUN_AI_FUNCTIONS and CALL_BUDGET > 0:
    # Runtime 2.0 only: apply the documented nest_asyncio workaround first.
    import synapse.ml.aifunc as aifunc  # noqa: F401 -- side-effect import registers the .ai accessor

    df["category"] = df["text"].ai.classify(*LABELS)
    # Assert schema and label set, not exact text.
    assert set(df["category"]) <= set(LABELS), "unexpected label returned"
    assert len(df) <= CALL_BUDGET, "call budget exceeded"
    print(df[["id", "category"]].to_string(index=False))
else:
    print("AI functions skipped: RUN_AI_FUNCTIONS is False or CALL_BUDGET is 0")
