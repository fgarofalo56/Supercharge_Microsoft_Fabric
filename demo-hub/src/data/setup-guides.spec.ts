import { describe, expect, it } from "vitest";
import { demos, getDemo } from "./demos";
import { guideStepIds, setupGuides, type SetupGuide } from "./setup-guides";

const guides = Object.values(setupGuides);

/** Every string a guide renders, for content-wide checks. */
function guideText(g: SetupGuide): string {
    return JSON.stringify(g);
}

function hrefs(g: SetupGuide): string[] {
    const steps = [...g.steps, g.verify];
    return [
        ...g.sources.map((s) => s.href),
        ...steps.flatMap((s) => [...(s.where ? [s.where.href] : []), ...(s.links ?? []).map((l) => l.href)]),
    ];
}

describe("setup guides", () => {
    it("cover every demo that needs operator config or setup", () => {
        const blocked = demos.filter((d) => d.status === "config" || d.status === "setup").map((d) => d.slug);
        expect(blocked.length).toBeGreaterThan(0);
        for (const slug of blocked) expect(setupGuides[slug], `guide for ${slug}`).toBeDefined();
    });

    it("only exist for real demos, keyed by their own slug", () => {
        for (const [key, g] of Object.entries(setupGuides)) {
            expect(g.slug).toBe(key);
            expect(getDemo(g.slug), g.slug).toBeDefined();
        }
    });

    it("have steps, a verify step and unique step ids", () => {
        for (const g of guides) {
            expect(g.steps.length, g.slug).toBeGreaterThan(0);
            expect(g.prerequisites.length, g.slug).toBeGreaterThan(0);
            expect(g.sources.length, g.slug).toBeGreaterThan(0);
            const ids = guideStepIds(g);
            expect(new Set(ids).size, `${g.slug} step ids`).toBe(ids.length);
            for (const s of [...g.steps, g.verify]) {
                expect(s.body.length, `${g.slug}/${s.id} body`).toBeGreaterThan(0);
                for (const c of s.code ?? []) expect(c.text.trim(), `${g.slug}/${s.id}/${c.label}`).not.toBe("");
            }
        }
    });

    it("link only over https", () => {
        for (const g of guides) for (const h of hrefs(g)) expect(h, g.slug).toMatch(/^https:\/\//);
    });

    it("hold no ids or hosts (public repo)", () => {
        const guid = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
        const dashless = /[0-9a-f]{32}/i;
        for (const g of guides) {
            const text = guideText(g);
            expect(text, g.slug).not.toMatch(guid);
            expect(text, g.slug).not.toMatch(dashless);
            expect(text, g.slug).not.toMatch(/fabricapps\.net|pbidedicated\.windows\.net/);
        }
    });

    it("never inline a secret value", () => {
        for (const g of guides) {
            const text = guideText(g);
            expect(text, g.slug).not.toMatch(/--value\s+"?[A-Za-z0-9~._-]{20,}/);
            expect(text, g.slug).not.toMatch(/client_secret\s*=\s*"(?!fpm-)[^"]{8,}"/);
        }
    });
});
