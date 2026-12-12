# Sample inputs: Mirroring: catalogs, open mirroring and platform sources

Local, synthetic, deterministic. Group 03 of the data-movement bundle. Not executed in Fabric (as of 2026-12-04).

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG: the same seed and salt always produce byte-identical files. Identifiers that look like keys to people or accounts are salted hashes of synthetic values; the salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).
- No personal data, card numbers or real identifiers are generated.

## Files produced

- `catalog_events.json`
- `catalog_tree.json`
- `landing_zone/Transactions/00000000000000000001.csv`
- `landing_zone/Transactions/00000000000000000002.csv`
- `landing_zone/Transactions/00000000000000000003.csv`
- `landing_zone/Transactions/_metadata.json`
- `manifest.json`
- `monitor_logs.csv`

Total size at authoring time: about 15 KB (well under the 200 KB per-group limit).

## Committed fixture

Only `expected_counts.json` (the golden `manifest.json`, a few hundred bytes) is committed. Compare with `diff <out-dir>/manifest.json scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/sample_inputs/expected_counts.json`.

## Loading into a source system

For portal runs, load the CSV files into a throw-away database or file store you control using that system's bulk-import tool, then apply the change files in order. Never load them into a production database. Table and column names are the CSV headers.
