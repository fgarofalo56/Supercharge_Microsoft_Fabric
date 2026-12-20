# Sample inputs: Recovery windows

Local, synthetic, deterministic. Group 10 of the operations bundle. Not executed in Fabric (rules read 2026-12-19).

Scenario: a fictional regional benefits office has an incident at 2026-12-20 09:30 UTC. The fixture `../fixtures/incident_timeline.json` holds the incident time, "now" (2026-12-20 12:00 UTC) and every asset: nine SQL databases, seven mirrored sources, ten deleted workspaces and eleven deleted items. No real name, tenant or person appears. The scripts never read the clock.

## Recipe

Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/generate_sample_inputs.py --out <out-dir>
```

- Default output (without `--out`) is `scripts/demos/fabric-capability-refresh/operations/recovery-windows/sample_inputs/generated/`, which is git-ignored and must not be committed.
- Seeded PRNG (seed 20261219): the same seed always produces byte-identical files. No environment variable is needed.

## Files produced

- `backup_catalog.csv`: a synthetic backup history for the primary SQL database. Full backup weekly, differential every 12 hours, log backup about every 10 minutes with up to one minute of seeded jitter. It is shaped after the frequencies in the Learn backup article and is not a `sys.dm_database_backups` export.
- `manifest.json`: SHA-256 of each file, for determinism checks.

Total size is under the 200 KB per-group limit.

## Committed fixture (not generated)

- `../fixtures/incident_timeline.json`: the one timeline all four calculators read, plus the documented limits and the supported item types as read on 2026-12-19.

## Using the files

`local_validation.py --inputs <out-dir>` reads the catalog. `recovery_windows.py` prints the one table from the fixture alone. Do not load these files into any production system.
