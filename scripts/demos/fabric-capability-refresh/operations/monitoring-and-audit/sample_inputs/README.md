# Sample inputs: Workspace monitoring, audit logs and diagnostics

Local, synthetic, deterministic. Group 05 of the operations bundle. Not executed in Fabric (as of 2026-12-04).

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG: the same seed and salt always produce byte-identical files. Identifiers that stand for people or accounts are salted hashes of synthetic values; the salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).
- No personal data, card numbers or real identifiers are generated.

## Files produced

- `audit_events.csv`
- `item_job_event_logs.csv`
- `manifest.json`
- `onelake_diagnostics.jsonl`
- `role_matrix.json`
- `sql_audit.csv`

Total size at authoring time: about 96 KB (well under the 200 KB per-group limit).

## Loading into a system

These files feed `local_validation.py` only. Do not load them into a production system; for portal runs create your own small throw-away items and use the README Part B steps.
