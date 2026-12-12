# ⚙️ Deploy with GitHub Actions

!!! info "Source of truth"
    `.github/workflows/deploy-demo-hub.yml` defines the inputs. This page summarises it.

Complete the service principal and environment setup in [Prerequisites](prerequisites.md) first.

## ▶️ Run it

In your fork: **Actions** -> **Deploy Demo Hub** -> **Run workflow**, then fill in:

| Input | Meaning |
|---|---|
| `prefix` | workspace-name prefix, for example `Demo - ` |
| `profile` | `smoke` or `default` |
| `with_openfda` | opt in to openFDA (multi-hour, about 400 GB) |
| `publish_hub` | publish the hub app after deploying |

The job uses the `demo-hub` environment (so you can add required reviewers), logs in with `azure/login@v3` over OIDC (`allow-no-subscriptions: true`) using secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and optional `AZURE_SUBSCRIPTION_ID`, and runs `hub up --non-interactive` on the capacity in the `FABRIC_CAPACITY_ID` secret.

!!! warning "Your fork's run logs are public"
    A fork of a public repository is public, and so are its Actions logs. That is why the capacity id is a secret rather than a dispatch input (inputs and step environment values are printed in the log), and why `hub up` masks every workspace and item id it records, your tenant id and the hub host. On success the hub URL shows as `***`: open the hub from Fabric instead (workspace `<prefix>Hub` -> the Fabric App item -> **Run and interact**), or run `python -m scripts.demo_deploy hub status --prefix '<prefix>'` locally after a local deploy.

## 🧱 Known limitation: publishing as a service principal

Fabric Apps documents service-principal login as unsupported ([CLI reference](https://learn.microsoft.com/en-us/fabric/apps/cli-reference)). The workflow still tries a `RAYFIN_TOKEN` publish. In this project's own test run (December 2026, Rayfin CLI 2.0.0) that publish succeeded, but treat it as best effort. If Rayfin refuses it, `hub up` prints `known-limitation: ...` and exits with code **3**. On exit code 3 the workflow:

1. uploads `demo-hub/dist/` and the catalog as an artifact kept for 1 day, and
2. writes the fallback commands to the job summary.

The workspaces are already deployed. Finish the publish as a user from a checkout:

```bash
cd demo-hub
npx rayfin login
npx rayfin up --workspace-id "$(cd .. && python -m scripts.demo_deploy hub status --prefix '<prefix>' --hub-id)" --yes
```

(You can also download the artifact into `demo-hub/dist/` and the catalog into `demo-hub/src/data/demo-catalog.json`.)

!!! warning "Takeover"
    A user `rayfin up` on an app a service principal deployed takes the app over. `--allow-takeover` reverses it; never use it by default.

!!! danger "Public forks: the artifact is public"
    On a public repository anyone can download workflow artifacts. The fallback artifact contains the catalog, which has your workspace names and ids. Use a private fork for real tenants, or delete the artifact once you have published.

## 🔎 Skipped under a service principal

Item types that need a user identity are skipped; see [what is skipped](index.md#what-is-skipped-or-optional).

The DAX smoke query after each model refresh is skipped too, and the log says `DAX smoke skipped: ...`. The [Execute Queries API](https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/execute-queries-in-group) does not support service principals on semantic models with SSO enabled, which Direct Lake models are by default. The model, report and data agent still deploy. To check the measures, open the report as a user.
