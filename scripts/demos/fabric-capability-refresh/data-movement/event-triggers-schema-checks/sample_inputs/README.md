# Sample inputs: Event triggers and schema checks

Local, synthetic, deterministic. Group 09 of the data-movement bundle. Not executed in Fabric (as of 2026-12-19).

The inputs are 18 fictional CloudEvents-shaped events, one per line, each tagged with the case id and the engine that evaluates it (`pipeline-trigger`, `activator-rule`, `schema-aware-eventstream (preview)`). Every engine has a match, near misses and a malformed event. No real person, tenant, subscription or storage account appears; every identifier is a placeholder.

## Recipe

Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/sample_inputs/generated/`, which is git-ignored and must not be committed.
- There is no random number and no clock: two runs give byte-identical files, and no environment variable is needed.

## Files produced

- `events.jsonl` (a copy of `../fixtures/events.jsonl` with LF line endings)
- `rules.json` (the demo rules and schemas, written from `event_rules.py`)
- `manifest.json` (SHA-256 of each file, for determinism checks)

Total size is under the 200 KB per-group limit.

## Committed fixture (not generated)

- `../fixtures/events.jsonl`: the source of `events.jsonl`. Edit it together with `EXPECTED` in `local_validation.py` and the tables in the walkthrough.

## Using the files

`local_validation.py --inputs <out-dir>` reads them and prints engine, rule, outcome and reason for every event.
