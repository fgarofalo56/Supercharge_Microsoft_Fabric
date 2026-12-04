# Semantic models

The casino Direct Lake semantic model is **generated**, not hand-maintained. Run

```bash
python -m scripts.demo_deploy deploy casino
```

and the toolkit builds the model from `scripts/demo_deploy/usecases/casino.yaml`
(gold tables, relationships to `dim_date` / `dim_machine`, DAX measures and the DAX
smoke query), binds it to the workspace's gold lakehouse SQL endpoint, and refreshes it.
Edit the manifest, not a model file.

The earlier hand-written `casino_analytics_model.tmdl` template was retired: it
carried placeholders and bound `fact_daily_slot_performance`, a table no notebook
produces. The real gold tables are listed in `casino.yaml`.
