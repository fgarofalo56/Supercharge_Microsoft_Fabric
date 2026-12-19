# Sample inputs: table health, file-based views and smart hot cache

Local, synthetic, deterministic. Group 10 of the analytics bundle. Not executed in Fabric (as of 2026-12-19).

`generate_sample_inputs.py` writes five small CSV files for a fictional permits office. Files 01 to 03 share the columns `order_id`, `region`, `amount`. File 04 adds `channel`. File 05 has no `region`. No real person or place appears.

## Recipe

Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/generate_sample_inputs.py --out <out-dir>
```

- Default output is `sample_inputs/generated/` in this group, which is git-ignored.
- Seeded (20261219): the same seed gives byte-identical files and manifest.

## Files produced

- `orders/orders_2026-12-01.csv` to `orders/orders_2026-12-05.csv`
- `manifest.json` (SHA-256 of each file)

## Committed fixtures (not generated)

- `../fixtures/health_rows.json`: rows shaped like the documented procedure output. The counts are invented.
- `../fixtures/hot_cache_cases.json`: seven days of query lookbacks in hours, policies and expected results.

Rule constants live in `health_rules.py`, `mlv_file_rules.py` and `hot_cache_rules.py`; the walkthrough repeats them and `local_validation.py` checks them.
