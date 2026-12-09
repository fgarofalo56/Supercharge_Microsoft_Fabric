# Intelligence bundle: demo scripts

**Not executed in Fabric (as of 2026-12-04).** Local scripts simulate documented behaviour on synthetic data; cloud scripts are dry-run by default.

Walkthroughs live in `docs/tutorials/capability-refresh/intelligence/`. Run every command from the repository root.

| Group | Folder | Walkthrough |
|-------|--------|-------------|
| 01 Eventstream sources, processing, destinations and Real-Time hub events | `eventstream-sources-processing-destinations/` | `docs/tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md` |
| 02 Business Events: publish and consume independently | `business-events/` | `docs/tutorials/capability-refresh/intelligence/02-business-events/README.md` |
| 03 Eventhouse operations, vector search and security | `eventhouse-operations-security/` | `docs/tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md` |
| 04 Activator, Real-Time dashboards, Maps and anomaly detection | `activator-dashboards-maps/` | `docs/tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/README.md` |
| 05 Data agents and operations agents | `data-agents-operations-agent/` | `docs/tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md` |
| 06 Fabric IQ: ontology, graph, planning and digital twin builder | `iq-ontology-graph-plan-twin/` | `docs/tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md` |
| 07 Data science lifecycle, AI functions and semantic link | `data-science-ai-functions/` | `docs/tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md` |
| 08 Copilot, MCP servers and industry solutions | `copilot-mcp-industry/` | `docs/tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md` |

Each group folder holds `preflight.py`, `generate_sample_inputs.py`, `local_validation.py`, `cloud_smoke.py` and `sample_inputs/README.md` (group 07 also has `notebook_source.py`).

```bash
python scripts/demos/fabric-capability-refresh/intelligence/<group>/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/intelligence/<group>/local_validation.py
python scripts/demos/fabric-capability-refresh/intelligence/<group>/preflight.py
python scripts/demos/fabric-capability-refresh/intelligence/<group>/cloud_smoke.py
```

`cloud_smoke.py --execute` needs `--scope-file` naming the approved workspace, capacity and budget; it uses only documented REST operations, polls with a bound, and deletes only ids it created. Generated sample data is never committed.
