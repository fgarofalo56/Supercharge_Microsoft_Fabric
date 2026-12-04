# Sample inputs: Spark Runtime 2.0, custom pools, drivers and performance measurement

Inputs are generated, not committed. Only tiny fixtures (< 200 KB per group) may be committed; this group currently commits none.

## Recipe

```bash
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/generate_sample_inputs.py --out <out-dir>
```

- `--out` defaults to `sample_inputs/generated/` next to the script. That folder receives a `.gitignore` containing `*`, so nothing generated is tracked.
- The seed is fixed in the script (`SEED`); the same seed always writes byte-identical files.
- Data is synthetic and contains no PII. Identifiers are tokens such as `SLOT-0007` or `P00123`. Nothing is hashed, so `FABRIC_POC_HASH_SALT` is not required.
- To upload to Fabric, follow the Files paths in the walkthrough [README](../../../../../../docs/tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md).
