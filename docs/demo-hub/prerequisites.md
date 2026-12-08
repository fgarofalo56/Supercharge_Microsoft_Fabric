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
- CI: the service principal needs the same, via the tenant settings above.

## 🤖 Service principal and GitHub setup (Actions path only)

1. Create an Entra app registration and service principal; add it to the security groups above.
2. Add a federated credential ([how-to](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation-create-trust)) with subject:

    ```text
    repo:<you>/<fork>:environment:demo-hub
    ```

3. In your fork, create the GitHub environment `demo-hub` and add secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `FABRIC_CAPACITY_ID` (the Fabric capacity id to deploy onto; a secret so it is masked in public run logs) and optionally `AZURE_SUBSCRIPTION_ID`. The workflow logs in with OIDC and `allow-no-subscriptions: true`, so no subscription is required.

!!! note
    Publishing the hub from a service principal is documented as unsupported by Fabric Apps ([CLI reference](https://learn.microsoft.com/en-us/fabric/apps/cli-reference)). See the fallback in [Deploy with GitHub Actions](deploy-github-actions.md).

## ✅ Verify

```bash
python -m scripts.demo_deploy hub up --help
node --version   # v22 or later
```
