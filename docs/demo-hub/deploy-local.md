# 💻 Deploy the Demo Hub locally

Run as your own user; this path deploys everything, including item types a service principal cannot create.

## 1️⃣ Preview the plan

```bash
python -m scripts.demo_deploy hub up --capacity-id <capacity-id> --prefix "Demo - " --profile smoke --dry-run
```

The dry run prints the numbered plan (workspaces, hub, catalog, publish) and makes no calls.

## 2️⃣ Deploy

```bash
export FABRIC_POC_HASH_SALT=<any-non-empty-value>
az login
npx rayfin login        # interactive user sign-in, run from demo-hub/ after npm ci
python -m scripts.demo_deploy hub up --capacity-id <capacity-id> --prefix "Demo - " --profile smoke
```

!!! tip "Interpreter: `pyodbc` and `fabric-jumpstart`"
    The model-deployment step needs `pyodbc`, and every profile installs a Jumpstart, which needs `fabric-jumpstart`. Plain `uv run` has neither, so either run under uv with both layered in:

    ```bash
    uv run --group demo-hub --with pyodbc python -m scripts.demo_deploy hub up ...
    ```

    or install them into the interpreter you use: `python -m pip install pyodbc "fabric-jumpstart==0.1.12"`.

Preflight checks run first: Fabric token, capacity visibility, Node 22+, `npx`, `rayfin`, and the hash salt. On failure it prints `preflight failed: ...` and exits 1.

Useful flags:

| Flag | Effect |
|---|---|
| `--profile {smoke,default}` | which workspaces to deploy |
| `--with openfda` | opt in to openFDA (asks for confirmation; see [cost](cost-and-teardown.md)) |
| `--yes` | skip typed confirmations |
| `--no-publish` | deploy workspaces and catalog but skip the Rayfin publish |
| `--hub-workspace <name>` | override the hub workspace name (default `<prefix>Hub`) |
| `--state <path>` | state file (default `temp/demo_deploy/state/<prefix-slug>.json`) |

## 3️⃣ What happens after the workspaces

1. `hub up` writes the catalog to `demo-hub/src/data/demo-catalog.json` from the state file (you can regenerate it with `python -m scripts.demo_deploy catalog --prefix "Demo - "`).
2. It renders `demo-hub/rayfin/rayfin.template.yml` into `demo-hub/rayfin.yml` (gitignored) with CMS and VA connector values for the models it found.
3. It runs `npm ci`, `npm run build:fabric`, then `npx rayfin up --workspace-id <hub> --yes --json` and prints `hub published: <url>`. The hosting URL comes from the Rayfin CLI output.
4. It waits for the CMS data load (`cms_pipeline`, about 30 minutes, at most 60), then syncs the SQL endpoint and refreshes the model. The hub is already usable during this step. If the load fails or times out, `hub up` exits 1.

!!! note "Why `rayfin.yml` is generated"
    The Rayfin CLI rewrites `rayfin.yml` after each deploy, so the committed file is a template and the real one is generated and ignored by git.

!!! warning "Takeover"
    If a service principal deployed the app earlier, a user `rayfin up` takes the app over. `--allow-takeover` reverses that; this tooling never passes it by default.

Continue to [Verify](verify.md).
