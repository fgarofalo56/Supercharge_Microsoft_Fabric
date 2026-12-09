import { describe, expect, it } from "vitest";
import { capabilityGroups, resolveCapabilityLink } from "./capabilities";
import { getDemo } from "./demos";
import { journeys, resolveJourney, type Journey } from "./journeys";

describe("journeys", () => {
    it("has at least three journeys, each with ordered steps", () => {
        expect(journeys.length).toBeGreaterThanOrEqual(3);
        expect(journeys.map((j) => j.id)).toEqual(expect.arrayContaining(["connect-dont-copy", "no-code-to-report", "agent-in-teams"]));
        for (const j of journeys) expect(j.steps.length).toBeGreaterThan(1);
    });

    it("includes the two VA Mission journeys, flagged for the VA disclaimer", () => {
        const va = journeys.filter((j) => j.feature === "va").map((j) => j.id);
        expect(va).toEqual(["va-veteran-claim", "va-veteran-care"]);
    });

    it("resolves every step to an existing demo", () => {
        for (const j of journeys) {
            const r = resolveJourney(j);
            expect(r.unresolved, j.id).toEqual([]);
            expect(r.steps.every((s) => s.demo && s.resolved)).toBe(true);
        }
    });

    it("reports an unknown step id", () => {
        const bad: Journey = {
            ...journeys[0],
            steps: [...journeys[0].steps, { id: "ghost", title: "Ghost", narrative: "n", demo: "no-such-demo" }],
        };
        const r = resolveJourney(bad, getDemo);
        expect(r.unresolved.map((s) => s.id)).toEqual(["ghost"]);
        expect(r.steps.at(-1)?.resolved).toBe(false);
    });
});

describe("capability map", () => {
    it("groups fabric, ai and multicloud, and every tile links somewhere real", () => {
        expect(capabilityGroups.map((g) => g.id)).toEqual(["fabric", "ai", "multicloud"]);
        for (const g of capabilityGroups) for (const t of g.tiles) expect(resolveCapabilityLink(t.link), t.id).toBeDefined();
    });
});
