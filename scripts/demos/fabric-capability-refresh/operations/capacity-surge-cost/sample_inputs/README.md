# Sample inputs: Capacity, surge protection, autoscale billing and cost

Local, synthetic, deterministic. Group 01 of the operations bundle. Not executed in Fabric (as of 2026-12-04).

Scenario: a synthetic F64 capacity shared by four workspaces of a casino
operator. For 48 hours (5-minute buckets) one ad-hoc development workspace
runs away with compute; the others stay near their baseline. Series values are
CU-seconds consumed per bucket. Workspace names are salted hashes of synthetic
labels. No personal data is generated.

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG (seed 20261201): the same seed and salt always produce byte-identical files. Identifiers are salted hashes of synthetic labels; the salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).
- No personal data, card numbers or real identifiers are generated.

## Files produced

- `cu_series.csv`
- `bg24.csv`
- `config.json`
- `billing.json`
- `sku_catalog.json`
- `trial.json`
- `manifest.json` (SHA-256 of each file, for determinism checks)

Total size is well under the 200 KB per-group limit.

## Using the files

`local_validation.py --inputs <out-dir>` reads them. For portal runs, treat them as a description of the scenario only: do not load them into any production system. Scenario values (thresholds, rules, roles) are the ones to type into the portal when a walkthrough step says `<placeholder>`.
