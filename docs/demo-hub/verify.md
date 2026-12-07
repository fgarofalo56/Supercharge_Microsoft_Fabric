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
- Demos that are not part of your profile show **Not deployed in this tenant**.
- Azure-dependent cards show **Optional - needs Azure resources**.

## 🛠️ Troubleshooting

| Symptom | Cause |
|---|---|
| `preflight failed: capacity not found or not visible` | wrong capacity id or no access |
| `service principal cannot create workspaces` | enable the tenant setting from [Prerequisites](prerequisites.md) |
| exit code 3 | publish needs a user; see [fallback](deploy-github-actions.md) |
| KPI strips missing | connector model not deployed; use the `smoke` or `default` profile |
