# Fabric Demo Hub

A Fabric App (Rayfin, Vite and React) that presents the demo workspaces deployed by `python -m scripts.demo_deploy hub up` as a catalog with deep links and optional KPI strips. It started from the Microsoft Fabric Apps - Analytics template.

Walkthrough: <https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/demo-hub/>

## Local development (example catalog)

The hub ships with `src/data/demo-catalog.example.json`, so it runs without any Fabric deployment:

```bash
cd demo-hub
npm ci
npm run dev
```

`npm test` runs the unit tests and `npm run lint` runs ESLint.

## How `hub up` feeds the hub

1. `hub up` deploys the workspaces and records them in a state file.
2. It generates `src/data/demo-catalog.json` from that state (`python -m scripts.demo_deploy catalog`).
3. It renders `rayfin/rayfin.template.yml` into `rayfin.yml` (gitignored, because the Rayfin CLI rewrites it on deploy), filling the CMS and VA connector values when those models exist.
4. It builds (`npm run build:fabric`) and publishes with `npx rayfin up --workspace-id <hub-workspace-id> --yes --json`.

See [AGENTS.md](AGENTS.md) for contributor and visual-validation guidance, [SECURITY.md](SECURITY.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Need help?

[File an issue](../../issues) on this repository.

## License

MIT. Copyright (c) Microsoft Corporation. See [LICENSE](LICENSE).
