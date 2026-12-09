// Prepares the generated, gitignored files a clean clone does not have, so that
// `npm run dev`, `npm test` and `npm run build` work with no tenant and no Rayfin sign-in.
//
//   1. src/data/demo-catalog.json   <- copied from demo-catalog.example.json when missing.
//      A catalog generated for your own tenant simply replaces it and is never overwritten.
//   2. rayfin/rayfin.yml            <- rendered from rayfin.template.yml when missing. ${NAME}
//      placeholders read the environment; unset ones fall back to all-zero ids.
//   3. `rayfin env --framework vite` runs only with `--env` AND only when rayfin/.env exists
//      (it needs a Rayfin app and sign-in). The local scripts (predev/prebuild/pretest) skip it
//      when unconfigured; `npm run build:fabric`, the real publish build, always runs it.

import { copyFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PLACEHOLDER_ID = "00000000-0000-0000-0000-000000000000";

const catalog = resolve(root, "src/data/demo-catalog.json");
if (!existsSync(catalog)) {
    copyFileSync(resolve(root, "src/data/demo-catalog.example.json"), catalog);
    console.log("prepare-local: wrote src/data/demo-catalog.json from the example catalog");
}

const rendered = resolve(root, "rayfin/rayfin.yml");
if (!existsSync(rendered)) {
    const template = readFileSync(resolve(root, "rayfin/rayfin.template.yml"), "utf8");
    writeFileSync(rendered, template.replace(/\$\{([A-Z0-9_]+)\}/g, (_, name) => process.env[name] || PLACEHOLDER_ID));
    console.log("prepare-local: rendered rayfin/rayfin.yml from the template");
}

if (process.argv.includes("--env")) {
    if (existsSync(resolve(root, "rayfin/.env"))) {
        const run = spawnSync("npx", ["rayfin", "env", "--framework", "vite"], { cwd: root, stdio: "inherit", shell: true });
        process.exit(run.status ?? 1);
    }
    console.log("prepare-local: rayfin/.env not found, skipping `rayfin env` (run `npx rayfin login` to configure)");
}
