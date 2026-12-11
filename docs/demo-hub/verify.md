# ✅ Verify the deployment

## 1️⃣ Check status

```bash
python -m scripts.demo_deploy hub status --prefix "Demo - "
```

Each recorded workspace prints `present` or `missing` with its kind, and the last line is `hub app: <url>` or `hub app: not published`. `--hub-id` prints only the hub workspace id.

## 2️⃣ Open the hub

Open the hosting URL printed by `hub up` (or the `hub app:` line above), or open the hub workspace in Fabric and launch the **Demo Hub** app.

## 3️⃣ Check the cards

- **Deep links** open the matching workspace or item in Fabric.
- **KPI strips** (CMS and VA) appear only when the matching connector is deployed, that is, the CMS or VA semantic model was found and written into `rayfin.yml`. `hub up` prints `connectors: cms, va` (or `none`).
    - The strips query the model **as you** (Fabric SSO), so you need access to the workspace that holds each model. After a GitHub Actions deploy the service principal owns those workspaces, so a Fabric admin must first add you to them, for example through the Power BI admin API (`POST admin/groups/{id}/users`).
    - The first time you open the app, Fabric asks you to consent to the app accessing Fabric services on your behalf.
    - The CMS strip has data only after the CMS `cms_pipeline` run finishes. `hub up` starts that pipeline but does not wait for it.
- Demos that are not part of your profile show **Not deployed in this tenant**.
- Azure-dependent cards show **Optional - needs Azure resources**.
- Demos that are blocked on operator config or post-deploy setup have a **Setup guide** button. It opens a step-by-step page with portal and Learn links, deep links to the workspace's items, and copyable Azure CLI, PowerShell, KQL and T-SQL. These demos are the Fabric Platform Monitoring Jumpstarts, Fabric Cost Analysis and two VA showcase demos. Ticked steps are remembered in your browser. Steps flagged **Run from a laptop** call the Fabric REST API, which a Spark notebook can't reach when tenant-level Private Link is on.
- Fabric Inventory also needs its dashboard and refresh pipelines published, because the Jumpstart install stops before them. Its guide uses `python -m scripts.demo_deploy.extras.fpm_inventory_repair`, which is a dry run until you pass `--apply`.

## 🛠️ Troubleshooting

| Symptom | Cause |
|---|---|
| `preflight failed: capacity not found or not visible` | wrong capacity id or no access |
| `service principal cannot create workspaces` | enable the tenant setting from [Prerequisites](prerequisites.md) |
| exit code 3 | publish needs a user; see [fallback](deploy-github-actions.md) |
| KPI strips missing | connector model not deployed; use the `smoke` or `default` profile |
| Opening the hub shows **Request access: You don't have access to this app** | the hub app is in a workspace you can't see, which is typical after a service-principal deploy; have a Fabric admin add you to the hub workspace. Signing in with a different account doesn't help. |
| Strip says `Dataset not found or the user does not have sufficient permissions` | you have no access to the model's workspace; after a service-principal deploy, have an admin add you |
| CMS strip says `Invalid object name 'dbo.cms_provider_drug_costs_star'` | the CMS `cms_pipeline` run has not finished (or failed); check its run in the CMS workspace, then **Retry** |
