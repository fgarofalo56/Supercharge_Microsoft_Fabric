# 💰 Cost and teardown

## ⏸️ Pause the capacity yourself

`hub up` and `hub down` never scale, pause or resume the capacity. When you finish, pause it in the Azure portal or with your usual automation. A running capacity bills whether or not the workspaces are busy.

## 🐘 openFDA warning

openFDA is opt-in (`--with openfda`). It downloads about 400 GB of drug-event JSON (1,400+ files), flattens it into Silver Delta tables, runs for hours, holds roughly 400 GB of OneLake storage and consumes substantial capacity the whole time. CMS is included in both profiles and is much smaller.

## 🧹 Tear down

```bash
python -m scripts.demo_deploy hub down --prefix "Demo - " --yes
```

- Deletes only workspaces recorded in the state file for that prefix (`temp/demo_deploy/state/<prefix-slug>.json`), listing them first.
- Refuses an empty prefix.
- Without `--yes` it asks you to confirm; a workspace that is already gone is reported as `already gone`.
- Use `--state <path>` if you deployed with a custom state file.

Verify:

```bash
python -m scripts.demo_deploy hub status --prefix "Demo - "
```

Workspaces should read `missing`, or `hub down` reports `nothing to delete`.
