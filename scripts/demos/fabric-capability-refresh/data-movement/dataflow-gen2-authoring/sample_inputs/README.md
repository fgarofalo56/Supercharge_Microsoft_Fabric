# Sample inputs: Dataflow Gen2 authoring, diagnostics and AI-assisted authoring

Local, synthetic, deterministic. Group 04 of the data-movement bundle. Not executed in Fabric (as of 2026-12-04).

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG: the same seed and salt always produce byte-identical files. Identifiers that look like keys to people or accounts are salted hashes of synthetic values; the salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).
- No personal data, card numbers or real identifiers are generated.

## Files produced

- `diagnostics.csv`
- `loans.csv`
- `manifest.json`
- `params.json`

Total size at authoring time: about 25 KB (well under the 200 KB per-group limit).

## Committed fixture

Only `expected_counts.json` (the golden `manifest.json`, a few hundred bytes) is committed. Compare with `diff <out-dir>/manifest.json scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/sample_inputs/expected_counts.json`.

## Loading into a source system

For portal runs, load the CSV files into a throw-away database or file store you control using that system's bulk-import tool, then apply the change files in order. Never load them into a production database. Table and column names are the CSV headers.
