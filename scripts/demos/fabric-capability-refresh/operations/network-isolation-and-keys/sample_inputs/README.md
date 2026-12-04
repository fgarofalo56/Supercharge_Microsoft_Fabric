# Sample inputs: Private links, outbound access protection, managed endpoints and keys

Local, synthetic, deterministic. Group 04 of the operations bundle. Not executed in Fabric (as of 2026-12-04).

Scenario: a synthetic tribal health analytics estate: six workspaces with
inbound and outbound network policies in the shape returned by the
admin List Networking Communication Policies API, a fixed set of access
requests with expected decisions, an item-type availability matrix and
customer-managed key states. Workspace, gateway and endpoint ids are salted
hashes of synthetic labels. No personal data is generated.

## Recipe

Working directory: repository root.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG (seed 20261204): the same seed and salt always produce byte-identical files. Identifiers are salted hashes of synthetic labels; the salt comes only from `FABRIC_POC_HASH_SALT` (the generator refuses to run without it).
- No personal data, card numbers or real identifiers are generated.

## Files produced

- `workspaces.json`
- `requests.csv`
- `item_matrix.csv`
- `keys.json`
- `config.json`
- `manifest.json` (SHA-256 of each file, for determinism checks)

Total size is well under the 200 KB per-group limit.

## Using the files

`local_validation.py --inputs <out-dir>` reads them. For portal runs, treat them as a description of the scenario only: do not load them into any production system. Scenario values (thresholds, rules, roles) are the ones to type into the portal when a walkthrough step says `<placeholder>`.
