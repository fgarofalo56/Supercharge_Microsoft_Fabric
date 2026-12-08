import { describe, expect, it } from "vitest";
import { VA_DISCLAIMER, demos, getDemo } from "./demos";
import { RUN_OF_SHOW_ID, authoredScripts, deriveScript, getScript, runOfShow, scriptMinutes } from "./scripts";
import { vaSections } from "./va";

const VA_SLUGS = vaSections.flatMap((s) => s.demos);

describe("authored VA scripts", () => {
    it.each(VA_SLUGS)("%s has an authored script with the VA disclaimer", (slug) => {
        const s = authoredScripts[slug];
        expect(s, slug).toBeDefined();
        expect(s.authored).toBe(true);
        expect(s.disclaimer).toBe(VA_DISCLAIMER);
        expect(getScript(slug)).toBe(s);
        expect(s.steps.length).toBeGreaterThanOrEqual(2);
        for (const st of s.steps) {
            expect(st.talk.length, `${slug}/${st.id} talk`).toBeGreaterThan(40);
            expect(st.click.length, `${slug}/${st.id} click`).toBeGreaterThan(0);
            expect(st.minutes).toBeGreaterThan(0);
        }
    });

    it("keeps verified expected answers copied exactly from the runbook", () => {
        const q = authoredScripts["va-disability-claims-backlog"].steps.flatMap((s) => s.questions ?? []);
        expect(q[0].answer).toContain("Ravenhaven 351 pending / 149 backlog (42.45%)");
        expect(q[1].answer).toContain("Ravenhaven (PA) 215.4 days");
        const pact = authoredScripts["va-pact-act-toxic-exposure"].steps.flatMap((s) => s.questions ?? []);
        expect(pact[0].answer).toContain("Post-9/11 46.3%");
    });

    it("uses no superiority language and names Databricks factually", () => {
        const text = JSON.stringify(Object.values(authoredScripts));
        expect(text).not.toMatch(/\b(beats?|one-ups?|better than|outperforms?|superior|vs\.? databricks)\b/i);
        expect(JSON.stringify(authoredScripts["va-databricks-fabric-zero-copy"])).toContain("keep what you have");
    });
});

describe("derived scripts", () => {
    it("every demo yields a script, and authored ones win", () => {
        for (const d of demos) {
            const s = getScript(d.slug);
            expect(s, d.slug).toBeDefined();
            expect(s!.steps.length).toBeGreaterThan(0);
            expect(s!.authored).toBe(d.slug in authoredScripts);
        }
    });

    it("derives a non-VA script from talking points, questions and links", () => {
        const d = getDemo("cms-lakehouse")!;
        const s = deriveScript(d);
        expect(s.authored).toBe(false);
        expect(s.disclaimer).toBeUndefined();
        expect(s.steps).toHaveLength(d.talkingPoints.length + 1); // one per point plus the questions step
        expect(s.steps[0].talk).toBe(d.talkingPoints[0]);
        expect(s.steps[0].open).toEqual(["Report", "Lakehouse Data Agent"]);
        const qs = s.steps.at(-1)!;
        expect(qs.questions?.map((q) => q.text)).toEqual(d.questions!.map((q) => q.text));
    });

    it("carries the status note into the setup checklist when the demo is not ready", () => {
        const d = getDemo("banking-loan-fraud")!;
        expect(deriveScript(d).setup).toContain(d.statusNote);
    });

    it("gives the program, usage and access cards only the derived script", () => {
        for (const slug of ["program-command-center", "pbi-usage-adoption", "veteran-access-explorer"]) expect(getScript(slug)!.authored).toBe(false);
    });
});

describe("VA run of show", () => {
    const ros = runOfShow();

    it("chains the flagships in the agreed order and totals the time", () => {
        expect(getScript(RUN_OF_SHOW_ID)!.id).toBe(RUN_OF_SHOW_ID);
        const order = ros.steps.map((s) => s.demo).filter((d, i, a): d is string => !!d && a.indexOf(d) === i);
        expect(order).toEqual([
            "va-claims-document-intelligence",
            "va-disability-claims-backlog",
            "va-benefits-assistant",
            "va-health-access-wait-times",
            "va-community-care",
            "va-pact-act-toxic-exposure",
            "va-population-health-synthea",
            "va-it-ops-realtime",
            "va-executive-copilot",
            "va-act-from-the-report",
            "va-databricks-fabric-zero-copy",
            "va-knowledge-graph",
            "va-fine-grained-security",
            "va-redesigned-reports",
        ]);
        expect(ros.steps[0].segment).toBe("Opening");
        expect(ros.steps.at(-1)!.id).toBe("close");
        expect(scriptMinutes(ros)).toBe(ros.steps.reduce((n, s) => n + s.minutes, 0));
        expect(new Set(ros.steps.map((s) => s.id)).size).toBe(ros.steps.length);
        expect(ros.disclaimer).toBe(VA_DISCLAIMER);
    });
});
