# 📋 Demo Hub Prerequisites

## 🖥️ Tools

- Python 3.11+ with the repo's dependencies installed (`uv sync` or `pip install -r requirements.txt`).
- Node.js 22 or later and `npx` (needed only to publish the hub; `--no-publish` skips it).
- Environment variable `FABRIC_POC_HASH_SALT` set to any non-empty value (used to hash synthetic PII).
- An Azure sign-in that can reach Fabric (`az login`) for local runs.

## ⚡ Capacity

You need a Fabric capacity id you can assign workspaces to. The `smoke` profile is small; `default` deploys every use case and needs a larger SKU than a trial. The deploy never scales or pauses it.

The hub is a Fabric App (preview), so the capacity region must support Fabric Apps. Check [region availability](https://learn.microsoft.com/en-us/fabric/admin/region-availability). A Fabric App zip is limited to 100 MB ([deploy an app](https://learn.microsoft.com/en-us/fabric/apps/deploy-app)).

## 🔐 Tenant settings (admin portal)

Required when deploying as a service principal (GitHub Actions); the first two are off by default:

1. **Service principals can use Fabric APIs**
2. **Service principals can create workspaces, connections, and deployment pipelines**
3. **Fabric Apps** (see the [overview](https://learn.microsoft.com/en-us/fabric/apps/overview))

Enable each for a security group that contains your service principal.

## 👤 Roles

- Local: your user must be able to create workspaces and assign them to the capacity (capacity admin or contributor).
- CI: the service principal needs two things.
    - **Tenant settings.** It must be in a security group allowed by "Service principals can call Fabric public APIs" and "Service principals can create workspaces, connections, and deployment pipelines". Without that, preflight fails with `capacity list failed: HTTP 401`.
    - **A capacity role: capacity contributor, through a security group.** Without one, preflight fails with `capacity not found or not visible to this identity`. The portal's picker finds users and groups but not service principals, so:
        1. Create a security group whose only member is the service principal.
        2. With the capacity running (the portal doesn't list a paused one), open the Fabric admin portal -> **Capacity settings** -> your capacity -> **Contributor permissions** and add the group.
        3. Allow time for the grant to take effect; see the note below.

!!! note "The contributor grant can be slow to take effect"
    On 2026-12-10, about three hours after we granted contributor to the group, a run still failed preflight. On 2026-12-13, with the same group and the service principal removed from the capacity admins, the Power BI API reported its right on the capacity as `Assign`, and as the service principal we could list the capacity, assign a new workspace to it and create a lakehouse ([#197](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues/197)). A full `hub up` has only been run with capacity admin.

    If you can't wait, make the service principal a capacity admin, then remove it once contributor works: `az fabric capacity update --resource-group <rg> --capacity-name <name> --administration "{members:[<you@domain>,<sp-object-id>]}"`. That call replaces the admin list, so include every existing admin, and read the list back afterwards.

## 🤖 Service principal and GitHub setup (Actions path only)

1. Create an Entra app registration and service principal; add it to the security groups above.
2. Add a federated credential ([how-to](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation-create-trust)) with issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`, and subject `<prefix>:environment:demo-hub`. Read `<prefix>` from your fork rather than assuming it:

    ```bash
    gh api repos/<you>/<fork>/actions/oidc/customization/sub --jq .sub_claim_prefix
    ```

    With immutable subject claims (`use_immutable_subject: true`) the prefix is `repo:<you>@<owner-id>/<fork>@<repo-id>`; otherwise it is the classic `repo:<you>/<fork>`. A mismatch fails the **Azure Login** step with `AADSTS700213: No matching federated identity record found`, and that step's log prints the exact subject GitHub presented.

3. In your fork, create the GitHub environment `demo-hub` and add secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `FABRIC_CAPACITY_ID` (the Fabric capacity id to deploy onto; a secret so it is masked in public run logs) and optionally `AZURE_SUBSCRIPTION_ID`. The workflow logs in with OIDC and `allow-no-subscriptions: true`, so no subscription is required.

!!! note
    Publishing the hub from a service principal is documented as unsupported by Fabric Apps ([CLI reference](https://learn.microsoft.com/en-us/fabric/apps/cli-reference)). See the fallback in [Deploy with GitHub Actions](deploy-github-actions.md).

## ✅ Verify

```bash
python -m scripts.demo_deploy hub up --help
node --version   # v22 or later
```
