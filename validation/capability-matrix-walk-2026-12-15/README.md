# Capability matrix source-universe walk, 2026-12-15: evidence

These files are the working evidence behind the 2026-12-15 changes to
`docs/validation/fabric-capability-coverage.yaml` (PRP `capability-matrix-enumeration`, issue #185).
The readable account is the "Source-universe walk (2026-12-15)" section of
`docs/validation/fabric-capability-audit.md`. Nothing here was executed in Fabric.

| File | What it holds |
|---|---|
| `lane1-sources.md` to `lane4-sources.md` | One table per section: every URL fetched, whether it was read in full, the stage label seen and how the page was accounted for (existing row, new row, exclusion, not a capability). This is the basis for each section's `enumerated` status. |
| `lane1-patch.yaml` to `lane4-patch.yaml` | What each lane proposed: section status, new rows, corrections, exclusions and conflicts, with the exact wording and URL behind each correction and conflict. |
| `conflicts.yaml` | The 26 conflicts from the four lanes in one list, with each source URL and what it says. |
| `rejected-corrections.yaml` | Proposed corrections that were not applied because a re-read of the live page did not support them. |
| `live-stage-check.txt` | Output of a scripted check of the 115 rows dated 2026-12-15 against their official URLs. |

The lanes cover: 1, Data Factory, databases and mirroring, Data Engineering, Warehouse; 2, Real-Time
Intelligence (Activator, dashboards, Maps, Eventhouse), data agents, Fabric MCP, Fabric Apps; 3, OneLake,
OneLake security, governance, external data sharing, networking and security; 4, administration, DevOps,
monthly summaries and the six conflicts named in issue #185.

## How to read these files

- **The patches are proposals, not the applied result.** Where a patch and the matrix differ, the
  matrix is what was decided. The known differences:
  - `ops-capacity-multi-geo` (lane 4) was dropped as a duplicate of `ops-multi-geo` (lane 3).
  - `ops-workspace-ip-firewall` and `ops-extensibility-toolkit` were proposed as `ga` and kept
    `unconfirmed`, because the only basis was the absence of a label.
  - `intel-data-agent-alm-git-deployment` was proposed as preview and kept `ga`; see
    `rejected-corrections.yaml`.
  - Workload names `Platform/Admin` and `Databases and mirroring` were mapped to the matrix's
    existing workloads.
  - New rows with no repo page had `owner_item` set to empty, and 18 rows were pointed at a repo
    page that mentions the capability.
- **Lanes 1 and 2 parsed pages by script.** Their leaf pages were downloaded in full and parsed
  for title, stage banner and retirement wording. They were not read line by line.
- **These files are a dated snapshot.** Microsoft Learn changes; re-read the article before relying
  on a stage recorded here.
