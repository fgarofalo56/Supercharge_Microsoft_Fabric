# Sample inputs: warehouse-performance-sql-endpoint

Deterministic, synthetic, no PII. Fixtures are generated on demand and are **not committed**; the total stays under 200 KB.

## Recipe

```bash
# from the repository root
export FABRIC_POC_HASH_SALT=<any-local-string>
python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/sample_inputs/generated
```

- Seeded (`--seed`, default per script), so reruns are byte-identical; `manifest.json` holds a sha256 per file.
- Identifiers are hashed with `FABRIC_POC_HASH_SALT` (first 16 hex characters of a salted sha256); the script refuses to run without the salt.
- Default output is `sample_inputs/generated/` next to the script; override with `--out`.
- Expected result: `wrote 4 files to <out> (103890 bytes, seed=7)`.

## Files

See the module docstring of `generate_sample_inputs.py` for the exact list. Generated JSON files describe *simulated* service state for the local checks; they are not captured from Fabric.

Walkthrough: `docs/tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md`.
