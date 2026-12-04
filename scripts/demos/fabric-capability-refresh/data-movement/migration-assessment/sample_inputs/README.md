# Sample inputs: migration-assessment

Synthetic, deterministic and free of personal data. Nothing is committed here except this recipe: the inputs are regenerated on demand into `generated/` (not committed, well under 200 KB).

## Recipe

From the repository root:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/generate_sample_inputs.py --out <out-dir>
```

- Default `--out` is `generated/` next to this file; default seed is documented in the script (`DEFAULT_SEED`).
- Files produced: adf_inventory.csv (40 rows), gen1_dataflows.csv (12), teradata_objects.csv (30).
- Same seed gives byte-identical files. Changing the seed changes the data, and the golden counts in `local_validation.py` will then fail on purpose.
- Identifiers are synthetic asset codes, so no hashing is used. If you add hashed identifiers later, require `FABRIC_POC_HASH_SALT` as the project convention says.
- Do not add real tenant, subscription, workspace or customer values to any file in this folder.
