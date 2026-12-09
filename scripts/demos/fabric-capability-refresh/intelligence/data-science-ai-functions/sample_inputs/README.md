# Sample inputs: data-science-ai-functions

Synthetic, deterministic and free of personal data. Nothing is committed here except this recipe and a `.gitignore`: the inputs are regenerated on demand into `generated/` (git-ignored, well under 200 KB).

## Recipe

From the repository root:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/generate_sample_inputs.py --out <out-dir>
```

- Default `--out` is `generated/` next to this file; default seed is `DEFAULT_SEED` in the script.
- Files produced:
- `comments.json` (3464 bytes)
- `documents.json` (284 bytes)
- `endpoint_policy.json` (585 bytes)
- `files.json` (424 bytes)
- `meters.json` (198 bytes)
- `questions.json` (210 bytes)
- `registry.json` (2072 bytes)
- `runs.json` (634 bytes)
- `semantic_model.json` (4247 bytes)
- `slot_daily.json` (2750 bytes)
- `wrangler.json` (541 bytes)
- Same seed gives byte-identical files. Changing the seed changes the data, and the golden values in `local_validation.py` may then fail on purpose.
- Identifiers are synthetic codes, so no hashing is used. If you add hashed identifiers later, require `FABRIC_POC_HASH_SALT` as the project convention says.
- Do not add real tenant, subscription, workspace or customer values to any file in this folder.
