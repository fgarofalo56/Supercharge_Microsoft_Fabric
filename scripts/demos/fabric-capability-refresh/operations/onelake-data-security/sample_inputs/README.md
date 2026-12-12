# Sample inputs: OneLake data security and access control

Local, synthetic, deterministic. Group 03 of the operations bundle. Not executed in Fabric (as of 2026-12-04).

Scenario: a synthetic federal justice analytics lakehouse with a ``cases``
table (200 rows, 4 districts). District analysts may see only their district;
the informant code column must be hidden from everyone except the auditor.
Case and informant identifiers are salted hashes of synthetic labels. No
personal data is generated.

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG (seed 20261203): the same seed and salt always produce byte-identical files. Identifiers are salted hashes of synthetic labels; the salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).
- No personal data, card numbers or real identifiers are generated.

## Files produced

- `cases.csv`
- `roles.json`
- `principals.json`
- `config.json`
- `manifest.json` (SHA-256 of each file, for determinism checks)

Total size is well under the 200 KB per-group limit.

## Using the files

`local_validation.py --inputs <out-dir>` reads them. For portal runs, treat them as a description of the scenario only: do not load them into any production system. Scenario values (thresholds, rules, roles) are the ones to type into the portal when a walkthrough step says `<placeholder>`.
