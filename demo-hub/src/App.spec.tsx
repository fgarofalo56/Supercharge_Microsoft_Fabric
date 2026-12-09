import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ThemeContext } from "@/hooks/theme.context";
import App from "@/App";
import { demos, resolveButtons, sections } from "@/data/demos";
import { filterDemos } from "@/components/pages";

vi.mock("@/hooks/use-semantic-model-query", () => ({
    useSemanticModelQuery: () => ({ data: undefined, isLoading: true, error: undefined, refetch: vi.fn() }),
}));

describe("App", () => {
    it("renders the hub shell with navigation", () => {
        render(
            <ThemeContext.Provider value={{ isDark: false, toggleTheme: vi.fn(), theme: {} as never }}>
                <App />
            </ThemeContext.Provider>,
        );
        expect(screen.getByRole("heading", { name: "Fabric Demo Hub" })).toBeInTheDocument();
        for (const s of sections) expect(screen.getAllByText(s.title).length).toBeGreaterThan(0);
    });
});

describe("demo catalog wiring", () => {
    it("resolves every demo to its workspace and at least one primary link", () => {
        for (const d of demos) {
            const buttons = resolveButtons(d);
            expect(buttons.some((b) => b.kind === "workspace"), `${d.slug} workspace`).toBe(true);
            // Planned VA platform segments have no deployed items yet; the orchestrator adds typed buttons when it flips them.
            if (d.slug.startsWith("va-") && d.status === "planned") continue;
            expect(buttons.some((b) => b.primary && !b.missing), `${d.slug} primary`).toBe(true);
        }
    });

    it("keeps every demo card (at least 62, including 12 VA flagships)", () => {
        expect(demos.length).toBeGreaterThanOrEqual(62);
        expect(new Set(demos.map((d) => d.slug)).size).toBe(demos.length);
    });

    it("has six VA Mission sections listing every flagship", () => {
        const va = sections.filter((s) => s.id.startsWith("va-"));
        expect(va.map((s) => s.id)).toEqual(["va-ai", "va-benefits", "va-health-access", "va-health-programs", "va-memorial", "va-enterprise"]);
        expect(Object.fromEntries(va.map((s) => [s.id, s.demos]))).toEqual({
            "va-ai": ["va-claims-document-intelligence", "va-benefits-assistant", "va-executive-copilot", "va-knowledge-graph"],
            "va-benefits": ["va-disability-claims-backlog", "va-gi-bill-education", "va-act-from-the-report", "va-redesigned-reports"],
            "va-health-access": ["va-health-access-wait-times", "va-community-care"],
            "va-health-programs": ["va-pact-act-toxic-exposure", "va-homelessness-hud-vash", "va-population-health-synthea"],
            "va-memorial": ["va-cemetery-operations"],
            "va-enterprise": ["va-budget-execution", "va-it-ops-realtime", "va-databricks-fabric-zero-copy", "va-fine-grained-security"],
        });
    });

    it("lists the program, usage and access demos in the Use cases section", () => {
        const s = sections.find((x) => x.id === "usecases");
        expect(s?.demos).toEqual(expect.arrayContaining(["program-command-center", "pbi-usage-adoption", "veteran-access-explorer"]));
        expect(sections.some((x) => x.id === "innovation")).toBe(false);
    });

    it("every section demo exists", () => {
        for (const s of sections) for (const slug of s.demos) expect(demos.some((d) => d.slug === slug), slug).toBe(true);
    });

    it("search matches status and workload", () => {
        expect(filterDemos("start at demo time").map((d) => d.slug)).toContain("retail-sales");
        expect(filterDemos("data agents").length).toBeGreaterThan(2);
    });
});
