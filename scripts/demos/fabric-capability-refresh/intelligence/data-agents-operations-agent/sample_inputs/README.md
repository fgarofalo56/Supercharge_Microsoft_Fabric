# Sample inputs: data-agents-operations-agent

Synthetic, deterministic and free of personal data. Nothing is committed here except this recipe and a `.gitignore`: the inputs are regenerated on demand into `generated/` (git-ignored, well under 200 KB).

## Recipe

From the repository root:

```bash
FABRIC_POC_HASH_SALT=<any-non-empty-value> python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/generate_sample_inputs.py --out <out-dir>
```

- Default `--out` is `generated/` next to this file; default seed is `DEFAULT_SEED` in the script.
- Files produced:
- `bindings.json` (205 bytes)
- `keywords.json` (274 bytes)
- `manifests.json` (517 bytes)
- `mcp_exposed.json` (23 bytes)
- `metrics.json` (1403 bytes)
- `pipeline_runs.json` (937 bytes)
- `published_agents.json` (23 bytes)
- `questions.json` (2494 bytes)
- `roles.json` (454 bytes)
- `sp_configs.json` (572 bytes)
- `tables.json` (374 bytes)
- `topics.json` (219 bytes)
- Same seed gives byte-identical files. Changing the seed changes the data, and the golden values in `local_validation.py` may then fail on purpose.
- Principal identifiers are salted hashes: `FABRIC_POC_HASH_SALT` is required and the generator exits 2 without it. The salt is never written to a file.
- Do not add real tenant, subscription, workspace or customer values to any file in this folder.
