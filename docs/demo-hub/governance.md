# 🛡️ Governance for deployed demos

> The demo deployer can attach tags, descriptions, OneLake security roles and a sensitivity label to a deployed use case. It is **plan-only by default**; nothing changes in a tenant until you run `apply`.

!!! warning "Partly executed in Fabric"
    This page documents commands and their dry-run behaviour as the code defines them. The steps were tested locally against recorded responses. `governance apply` and `governance restore` were also run live on 2026-12-14 against one new workspace, and descriptions and tags were rolled out to 22 existing workspaces; see [Live evidence (2026-12-14)](../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14) for what that shows and what it does not. Not executed: publishing to web, any Fabric tenant setting change, protection policies and endorsement. The deployer's authoritative reference is the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md); the flags below match `python -m scripts.demo_deploy governance --help`.

## 1️⃣ The four commands

```bash
python -m scripts.demo_deploy governance plan <id> [--prefix PREFIX]
python -m scripts.demo_deploy governance apply <id> [--prefix PREFIX]
python -m scripts.demo_deploy governance restore <id> --snapshot <file> [--dry-run] [--prefix PREFIX]
python -m scripts.demo_deploy governance scan <id> [--tmdl-dir DIR] [--prefix PREFIX]
python -m scripts.demo_deploy deploy <id> --governance plan|apply      # plan is the default
```

| Command | What it does |
|---------|--------------|
| `plan` | Prints every intended call as `[dry-run] METHOD path`, grouped by the identity that needs it, plus portal-only steps. **Makes no network call.** Workspace and item ids are placeholders and configured GUIDs are never printed. |
| `apply` | The only command that changes anything. It reads current state, **writes a snapshot first**, applies each step, then reads back and compares. |
| `restore` | Puts tags, descriptions and the roles this tool created back to a snapshot. `--dry-run` prints the plan only. |
| `scan` | Runs the model exposure scanner offline. `--tmdl-dir` scans a directory of TMDL files instead. |

Every use case gets a complete configuration without editing its manifest: central defaults in `scripts/demo_deploy/governance_defaults.yaml`, then the manifest's own `governance:` block. Tags are unioned; label and endorsement are replaced.

## 2️⃣ Apply: snapshot, inputs and exit codes

- **Snapshot.** Before its first write, `apply` saves a snapshot under `temp/demo_deploy/state/governance/` (gitignored, written atomically, never overwritten). Keep the file; `restore` needs it.
- **Operator inputs.** The sensitivity label GUID and Fabric tag ids are tenant-specific and never committed. They come from the untracked `temp/governance.local.yaml` (`label_ids: {'General \ Anyone (unrestricted)': <id>}`, `tag_ids: {<tag name>: <id>}`) or from the `DEMO_GOVERNANCE_LABEL_IDS` and `DEMO_GOVERNANCE_TAG_IDS` (JSON) environment variables. Label assignment and tag creation need a Fabric administrator; the deploy service principal does not have that.
- **A missing id is not a failure of the rest.** The step is reported as **not applied**, the other steps carry on, and the command exits with code `3`.

| Exit code | Meaning |
|-----------|---------|
| `0` | Everything applied and read back. |
| `1` | A step failed or did not read back. |
| `2` | Usage error, such as a missing argument. |
| `3` | Applied, but at least one step needs an operator input that is missing (label or tag id). |

## 3️⃣ What apply leaves alone, and what restore does not undo

- **Roles it did not create are never changed or removed.** The OneLake roles call replaces the whole set, so the tool reads every page of current roles and merges. If that read fails, nothing is sent. Roles it creates are named `DdGov<fingerprint><Name>`; any other role that collides with a planned name is an error.
- **A preserved `DefaultReader` role can still expose restricted tables.** It grants read on the lakehouse regardless of the restrictions this tool adds. Review it in the portal.
- **Existing labels are left alone.** An item that already carries a different sensitivity label is listed as "already labelled, left unchanged", so a stricter label is not weakened.
- **Name a label that can be applied.** A label that has sublabels ["can't be applied by itself to content"](https://learn.microsoft.com/purview/sensitivity-labels#sublabels-that-use-parent-labels-or-label-groups), so the defaults name a sublabel, written `Parent \ Sublabel`. If your tenant uses other label names, map the default names to your own label ids in `temp/governance.local.yaml`.
- **A lakehouse with restricted data does not inherit the model's claims.** When a use case lists restricted tables or columns, `lh_gold` gets the manifest's optional `lakehouse_label` instead of `label` (not labelled at all if none is set, and plan and apply say so), and only the central default tags, never the use case's own. The lakehouse label is manifest only, and it must differ from `label` on a `public_shareable` use case with restricted data. Each distinct label is one bulk request, so a missing id for one label is reported as not applied (exit `3`) while the other is still applied.
- **Restore does not undo labels.** It lists the items this tool labelled as an operator step in the portal. It also refuses a snapshot taken for another use case or workspace.
- **Restore returns to the snapshot, not necessarily to the original.** A snapshot taken after an earlier apply returns to that applied state; restore prints a warning naming the earliest snapshot.
- **Endorsement is a portal step.** It is always printed, never sent as an API call, and does not affect the exit code.

## 4️⃣ Pre-share gate

For a use case with `public_shareable: true`, `plan`, `apply` and `deploy --governance apply` run the exposure scanner first and fail closed: a failing scan, or a scanner that cannot be loaded, is an error. `plan` has no network, so it scans only what the manifest declares and says what it could not see; a pass there reads `PASS (partial: declared columns only)`. See the [safe public sharing walkthrough](../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md) and the [use case](../use-cases/governance/public-health-safe-sharing.md).

## 5️⃣ Manifest keys and the hub

- `governance:` block (strict keys): `public_shareable`, `tags`, `label`, `lakehouse_label`, `endorsement`, `restricted_tables`, `restricted_columns`, `roles`. The schema is `scripts/demo_deploy/usecases/_schema.yaml`.
- `hub: false`: a manifest with this key is left out of `usecases: all` in a hub profile, and **`hub up` skips it**. A profile that names it explicitly is an error. `list` still shows it. The deliberate anti-pattern use case uses this so a Demo Hub run never deploys it.

!!! info "Further reading"
    [Public sharing exposure controls](../features/public-sharing-exposure-controls.md) · [Preventing public data exposure](../best-practices/security/preventing-public-data-exposure.md) · [Verify the deployment](verify.md)
