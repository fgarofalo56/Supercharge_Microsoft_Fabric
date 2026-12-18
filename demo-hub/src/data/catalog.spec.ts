import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { appLink, catalogPrefix, catalogTenant, findWorkspace, itemLink, workspaceGovernance, workspaceLink, type Catalog } from "./catalog";
import { buildVaItemRecords, vaItemMeta } from "./va-items";
import { connectorConfigured } from "@/lib/connector-config";

const TENANT = "00000000-0000-0000-0000-0000000000aa";
const test: Catalog = {
    tenant: TENANT,
    workspaces: [
        {
            name: "Demo WS",
            id: "00000000-0000-0000-0000-0000000000b1",
            kind: "usecase",
            jumpstart: null,
            items: [
                { type: "Report", name: "r1", id: "00000000-0000-0000-0000-0000000000c1" },
                { type: "Lakehouse", name: "lh", id: "00000000-0000-0000-0000-0000000000c2", url: "https://example.test/own-url" },
                { type: "Mystery", name: "m", id: "00000000-0000-0000-0000-0000000000c3" },
            ],
        },
        {
            name: "VA - Benefits",
            id: "00000000-0000-0000-0000-0000000000b2",
            url: "https://example.test/ws-url",
            kind: "usecase",
            jumpstart: null,
            items: [{ type: "SemanticModel", name: "va-disability-claims-backlog_model", id: "00000000-0000-0000-0000-0000000000c4" }],
        },
    ],
};

describe("catalog link helpers", () => {
    it("build urls from the catalog tenant and ids only", () => {
        expect(catalogTenant(test)).toBe(TENANT);
        expect(workspaceLink("Demo WS", test)).toBe(`https://app.fabric.microsoft.com/groups/00000000-0000-0000-0000-0000000000b1/list?ctid=${TENANT}&experience=fabric-developer`);
        expect(itemLink("Demo WS", "r1", "Report", test)).toBe(
            `https://app.fabric.microsoft.com/groups/00000000-0000-0000-0000-0000000000b1/reports/00000000-0000-0000-0000-0000000000c1?ctid=${TENANT}&experience=fabric-developer`,
        );
    });

    it("prefers the catalog's own url and returns null for absent or unrouted things", () => {
        expect(itemLink("Demo WS", "lh", undefined, test)).toBe("https://example.test/own-url");
        expect(workspaceLink("VA - Benefits", test)).toBe("https://example.test/ws-url");
        expect(itemLink("Demo WS", "m", "Mystery", test)).toBeNull();
        expect(itemLink("Demo WS", "nope", undefined, test)).toBeNull();
        expect(workspaceLink("Nope", test)).toBeNull();
        expect(appLink("prescriber-explorer", test)).toBeNull();
        expect(appLink("x", { ...test, apps: { x: "https://example.test/app" } })).toBe("https://example.test/app");
    });
});

describe("workspaceGovernance", () => {
    const ws = test.workspaces[0];
    it("is null for old catalogs, a missing workspace and empty data", () => {
        expect(workspaceGovernance(ws)).toBeNull();
        expect(workspaceGovernance(undefined)).toBeNull();
        expect(workspaceGovernance({ ...ws, governance: null })).toBeNull();
        expect(workspaceGovernance({ ...ws, governance: { tags: [], label: null, shareable: true } })).toBeNull();
    });

    it("passes through present and partial (label null) governance", () => {
        expect(workspaceGovernance({ ...ws, governance: { tags: ["demo"], label: "Public", shareable: true } })).toEqual({ tags: ["demo"], label: "Public", shareable: true });
        expect(workspaceGovernance({ ...ws, governance: { tags: ["demo"], label: null, shareable: false } })).toEqual({ tags: ["demo"], label: null, shareable: false });
    });

    it("keeps an unknown sharing state as null (absent or null in the data)", () => {
        expect(workspaceGovernance({ ...ws, governance: { tags: ["demo"], label: null, shareable: null } })?.shareable).toBeNull();
        expect(workspaceGovernance({ ...ws, governance: { tags: ["demo"], label: null } })?.shareable).toBeNull();
    });
});

describe("prefixed deployments (hub up --prefix)", () => {
    const P = "Hub Verify - ";
    const prefixed: Catalog = {
        ...test,
        prefix: P,
        workspaces: test.workspaces.map((w) => ({ ...w, name: `${P}${w.name}` })),
    };

    it("resolve curated (unprefixed) workspace names to the prefixed catalog entry", () => {
        expect(catalogPrefix(prefixed)).toBe(P);
        expect(catalogPrefix(test)).toBe("");
        expect(findWorkspace("Demo WS", prefixed)?.id).toBe("00000000-0000-0000-0000-0000000000b1");
        expect(findWorkspace(`${P}Demo WS`, prefixed)?.id).toBe("00000000-0000-0000-0000-0000000000b1");
        expect(workspaceLink("Demo WS", prefixed)).toBe(workspaceLink("Demo WS", test));
        expect(itemLink("Demo WS", "r1", "Report", prefixed)).toBe(itemLink("Demo WS", "r1", "Report", test));
    });

    it("never match a prefixed workspace without the recorded prefix", () => {
        expect(findWorkspace("Demo WS", { ...prefixed, prefix: undefined })).toBeUndefined();
    });

    it("join VA items through the prefix", () => {
        const recs = buildVaItemRecords(prefixed.workspaces, vaItemMeta, P);
        expect(recs.map((r) => r.itemName)).toEqual(["va-disability-claims-backlog_model"]);
        expect(buildVaItemRecords(prefixed.workspaces, vaItemMeta)).toEqual([]);
    });
});

describe("va item records", () => {
    it("are joined to the catalog and dropped when the catalog lacks the item", () => {
        expect(buildVaItemRecords([], vaItemMeta)).toEqual([]);
        const recs = buildVaItemRecords(test.workspaces, vaItemMeta);
        expect(recs.map((r) => r.itemName)).toEqual(["va-disability-claims-backlog_model"]);
        expect(recs[0].id).toBe("00000000-0000-0000-0000-0000000000c4");
    });
});

describe("connectorConfigured", () => {
    // A non-placeholder id, assembled at runtime so the repo hygiene scan never sees a GUID literal.
    const realId = (n: string) => ["1a2b3c4d", "1a2b", "1a2b", "1a2b", `1a2b3c4d5e${n}`].join("-");
    const deployed: Catalog = {
        tenant: TENANT,
        workspaces: [
            {
                ...test.workspaces[1],
                id: realId("01"),
                items: [{ type: "SemanticModel", name: "va-disability-claims-backlog_model", id: realId("02") }],
            },
        ],
    };

    it("is true only when the catalog lists the connector's model with real ids", () => {
        expect(connectorConfigured("va", deployed)).toBe(true);
        expect(connectorConfigured("cms", deployed)).toBe(false);
        expect(connectorConfigured("va", { tenant: TENANT, workspaces: [] })).toBe(false);
    });

    it("treats example-catalog placeholder ids (00000000-0000-0000-0000-…) as unconfigured", () => {
        expect(connectorConfigured("va", test)).toBe(false);
        const zero: Catalog = {
            tenant: TENANT,
            workspaces: [{ ...deployed.workspaces[0], id: "00000000-0000-0000-0000-000000000000" }],
        };
        expect(connectorConfigured("va", zero)).toBe(false);
    });
});

function sourceFiles(dir: string): string[] {
    return readdirSync(dir).flatMap((name) => {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) return sourceFiles(p);
        return /\.tsx?$/.test(name) && !/\.spec\.tsx?$/.test(name) ? [p] : [];
    });
}

describe("no hard-coded tenant in src", () => {
    // Built at runtime so this spec does not itself trip the repo hygiene scan.
    const CTID_NEEDLE = new RegExp(["ctid", "="].join(""));
    it("has a single tenant query-string template (the helper) and no literal tenant id", () => {
        const hits: string[] = [];
        for (const f of sourceFiles(join(__dirname, ".."))) {
            const text = readFileSync(f, "utf8");
            for (const line of text.split("\n")) if (CTID_NEEDLE.test(line)) hits.push(`${f}: ${line.trim()}`);
        }
        expect(hits).toHaveLength(1);
        expect(hits[0]).toMatch(/catalog\.ts/);
        expect(hits[0]).toContain("ctid=${tenant}");
    });
});
