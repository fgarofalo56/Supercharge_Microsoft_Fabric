# Sample inputs: iq-ontology-graph-plan-twin

Synthetic, deterministic and free of personal data. Nothing is committed here except this recipe and a `.gitignore`: the inputs are regenerated on demand into `generated/` (git-ignored, well under 200 KB).

## Recipe

From the repository root:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/generate_sample_inputs.py --out <out-dir>
```

- Default `--out` is `generated/` next to this file; default seed is `DEFAULT_SEED` in the script.
- Files produced:
- `access.json` (205 bytes)
- `agencies.json` (116 bytes)
- `awards.json` (2693 bytes)
- `budget.json` (258 bytes)
- `drivers.json` (152 bytes)
- `ontology.json` (1520 bytes)
- `programs.json` (383 bytes)
- `proposals.json` (212 bytes)
- `recipients.json` (949 bytes)
- `stages.json` (114 bytes)
- `tables.json` (259 bytes)
- `twin.json` (974 bytes)
- Same seed gives byte-identical files. Changing the seed changes the data, and the golden values in `local_validation.py` may then fail on purpose.
- Identifiers are synthetic codes, so no hashing is used. If you add hashed identifiers later, require `FABRIC_POC_HASH_SALT` as the project convention says.
- Do not add real tenant, subscription, workspace or customer values to any file in this folder.
