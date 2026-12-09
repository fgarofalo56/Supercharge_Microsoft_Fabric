# Sample inputs: business-events

Synthetic, deterministic and free of personal data. Nothing is committed here except this recipe: the inputs are regenerated on demand into `generated/` (not committed, well under 200 KB).

## Recipe

From the repository root:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/generate_sample_inputs.py --out <out-dir>
```

- Default `--out` is `generated/` next to this file; default seed is documented in the script (`DEFAULT_SEED`).
- Files produced: event_schema_set.json, publish_batch.jsonl (60), bus_fixture.jsonl (40), consumers.json (3).
- Same seed gives byte-identical files. Changing the seed changes the data, and the golden counts in `local_validation.py` will then fail on purpose.
- Identifiers are synthetic codes, so no hashing is used. If you add hashed identifiers later, require `FABRIC_POC_HASH_SALT` as the project convention says.
- Do not add real tenant, subscription, workspace, broker, endpoint or customer values to any file in this folder. Placeholders such as `<container>` stay placeholders.
- Do not commit `generated/`.
