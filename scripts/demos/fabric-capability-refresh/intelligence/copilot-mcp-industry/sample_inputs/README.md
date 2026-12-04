# Sample inputs: copilot-mcp-industry

Synthetic, deterministic and free of personal data. Nothing is committed here except this recipe and a `.gitignore`: the inputs are regenerated on demand into `generated/` (git-ignored, well under 200 KB).

## Recipe

From the repository root:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/generate_sample_inputs.py --out <out-dir>
```

- Default `--out` is `generated/` next to this file; default seed is `DEFAULT_SEED` in the script.
- Files produced:
- `catalogue.json` (995 bytes)
- `consumption.json` (75 bytes)
- `foundry.json` (307 bytes)
- `industry.json` (798 bytes)
- `interactions.json` (1071 bytes)
- `licenses.json` (537 bytes)
- `requested.json` (401 bytes)
- `tenant_settings.json` (495 bytes)
- `usage.json` (1246 bytes)
- Same seed gives byte-identical files. Changing the seed changes the data, and the golden values in `local_validation.py` may then fail on purpose.
- Identifiers are synthetic codes, so no hashing is used. If you add hashed identifiers later, require `FABRIC_POC_HASH_SALT` as the project convention says.
- Do not add real tenant, subscription, workspace or customer values to any file in this folder.
