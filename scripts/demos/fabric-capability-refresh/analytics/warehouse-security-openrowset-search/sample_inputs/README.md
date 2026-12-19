# Sample inputs: Warehouse security, OPENROWSET and search

Local, synthetic, deterministic. Group 09 of the analytics bundle. Not executed in Fabric (as of 2026-12-19). The OneLake OPENROWSET part is in public preview.

Scenario: a fictional retailer. All people are invented, e-mail addresses use `example.com` and phone numbers use the 555 range. Card numbers are made-up digits that start with 9000.

## Recipe

Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/generate_sample_inputs.py --out <out-dir>
```

The default output (no `--out`) is `sample_inputs/generated/` in the group folder. It is git-ignored and must not be committed. The generator uses a fixed seed (20261219) and no clock, so the same files come out every time.

## Files produced

- `accounts.csv`: eight rows for the security part.
- `user_region.csv`: the user to region mapping a row-level security predicate joins to.
- `openrowset/sales_2026_01.csv`, `sales_2026_02.csv`, `sales_2026_03.csv`: the third adds `promo_code` and changes `store_code` from numbers to codes.
- `search_documents.jsonl`: ten documents with three-number vectors.
- `manifest.json`: SHA-256 of each file.

## Committed fixtures (not generated)

- `../fixtures/security_cases.json`: documented mask examples, the Msg 230 text and the expected rows.
- `../fixtures/search_expected.json`: the search constants and the expected order under each weighting.

`local_validation.py` checks that the constants in the rule modules equal these fixtures.
