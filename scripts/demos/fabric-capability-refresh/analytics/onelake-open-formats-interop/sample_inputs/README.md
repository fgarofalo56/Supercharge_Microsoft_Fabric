# Sample inputs: onelake-open-formats-interop

Deterministic, synthetic, no PII. Fixtures are generated on demand and are **not committed**; the total stays under 200 KB.

## Recipe

```bash
# from the repository root
export FABRIC_POC_HASH_SALT=<any-local-string>
python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/sample_inputs/generated
```

- Seeded (`--seed`, default per script), so reruns are byte-identical; `manifest.json` holds a sha256 per file.
- Identifiers are hashed with `FABRIC_POC_HASH_SALT` (first 16 hex characters of a salted sha256); the script refuses to run without the salt.
- Default output is `sample_inputs/generated/` next to the script; override with `--out`.
- Expected result: `wrote 5 files to <out> (100861 bytes, seed=5)`.

## Files

See the module docstring of `generate_sample_inputs.py` for the exact list. Generated JSON files describe *simulated* service state for the local checks; they are not captured from Fabric.

Walkthrough: `docs/tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md`.
