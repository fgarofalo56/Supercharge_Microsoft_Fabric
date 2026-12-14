# Sample inputs: Safe public sharing

Local, synthetic, deterministic. Group 09 of the operations bundle. Not executed in Fabric (as of 2026-12-14).

Scenario: a fictional federal health reporting program. `person_detail.csv` holds
person-level service events (the data that must stay in the lakehouse);
`program_summary.csv` is the aggregate a public report may show, with counts below
11 suppressed (blank) and flagged. Person identifiers are salted hashes of
synthetic labels. No real person, agency, state or county appears, and no
sensitive attribute is generated as data: the over-wide model's sensitive columns
exist only as column names in the TMDL fixtures.

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG (seed 20261214): the same seed and salt always produce byte-identical files. The salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).

## Files produced

- `person_detail.csv`
- `program_summary.csv`
- `manifest.json` (SHA-256 of each file, for determinism checks)

Total size is under the 200 KB per-group limit.

## Committed fixtures (not generated)

- `../fixtures/over_wide/*.tmdl`: the deliberate anti-pattern model. Never deployed, never published.
- `../fixtures/governed/*.tmdl`: the aggregate-only model, with one object-level security role.
- `../fixtures/sweep/*.json`: a synthetic embed-code list and metadata-scan result with all-zero placeholder identifiers.

## Using the files

`local_validation.py --inputs <out-dir>` reads the generated CSVs. Do not load them into any production system.
