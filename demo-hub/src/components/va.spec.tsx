import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ThemeContext } from "@/hooks/theme.context";
import { VA_DISCLAIMER, getDemo, resolveButtons, sections } from "@/data/demos";
import { getJourney, resolveJourney } from "@/data/journeys";
import { vaSections } from "@/data/va";
import { SectionPage } from "./pages";
import { VaDomainMap, VaKpis, VaLandingPage } from "./va";

const query = vi.hoisted(() => ({ current: { data: undefined, isLoading: true, error: undefined, refetch: () => Promise.resolve() } as unknown }));
vi.mock("@/hooks/use-semantic-model-query", () => ({ useSemanticModelQuery: () => query.current }));
// The bundled example catalog holds placeholder ids, so connectors read as unconfigured there;
// these specs exercise a deployed tenant, where the VA connector is configured.
vi.mock("@/lib/connector-config", async (importOriginal) => ({
    ...(await importOriginal<typeof import("@/lib/connector-config")>()),
    connectorConfigured: () => true,
}));

const VA_SLUGS = vaSections.flatMap((s) => s.demos);
/** Platform segments added as Planned; the orchestrator flips them once deployed. */
const PLATFORM = ["va-act-from-the-report", "va-databricks-fabric-zero-copy", "va-knowledge-graph", "va-fine-grained-security", "va-redesigned-reports"];
const FLAGSHIPS = VA_SLUGS.filter((s) => !PLATFORM.includes(s));
const VALIDATED = ["va-claims-document-intelligence", "va-it-ops-realtime", "va-disability-claims-backlog", "va-gi-bill-education", "va-pact-act-toxic-exposure", "va-homelessness-hud-vash", "va-cemetery-operations", "va-budget-execution", "va-health-access-wait-times", "va-benefits-assistant", "va-executive-copilot", "va-community-care", "va-population-health-synthea", "va-databricks-fabric-zero-copy", "va-redesigned-reports", "va-act-from-the-report"];
/** Platform segments deployed live that still need one portal step before presenting. */
const NEEDS_SETUP = ["va-knowledge-graph", "va-fine-grained-security"];

function withTheme(ui: React.ReactElement) {
    return <ThemeContext.Provider value={{ isDark: false, toggleTheme: vi.fn(), theme: {} as never }}>{ui}</ThemeContext.Provider>;
}

describe("VA Mission cards", () => {
    it("uses the verbatim disclaimer", () => {
        expect(VA_DISCLAIMER).toBe("Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.");
        for (const s of vaSections) expect(s.disclaimer, s.id).toBe(VA_DISCLAIMER);
    });

    it("lists twelve flagships, the executive copilot and five platform segments across six sections", () => {
        expect(vaSections).toHaveLength(6);
        expect(VA_SLUGS).toHaveLength(18); // 12 flagships + the cross-domain executive copilot + 5 platform segments
        expect(FLAGSHIPS).toHaveLength(13);
        expect(sections.filter((s) => !s.id.startsWith("va-")).every((s) => !s.disclaimer)).toBe(true);
    });

    it.each(FLAGSHIPS)("%s has a badge, 3 to 5 talking points, 2+ questions and named typed buttons", (slug) => {
        const d = getDemo(slug)!;
        expect(d, slug).toBeDefined();
        expect(d.statusNote.length).toBeGreaterThan(10);
        expect(d.talkingPoints.length).toBeGreaterThanOrEqual(3);
        expect(d.talkingPoints.length).toBeLessThanOrEqual(5);
        expect((d.questions ?? []).length).toBeGreaterThanOrEqual(2);
        for (const b of d.buttons) {
            if (b.type === "Report" || b.type === "DataAgent" || b.type === "SemanticModel") expect(b.name, `${slug} ${b.type}`).toBeTruthy();
        }
        const buttons = resolveButtons(d);
        expect(buttons.some((b) => b.kind === "workspace"), `${slug} workspace`).toBe(true);
        expect(buttons.some((b) => b.primary && !b.missing), `${slug} primary`).toBe(true);
    });

    it.each(VALIDATED)("%s is validated or live and every link resolves", (slug) => {
        const d = getDemo(slug)!;
        expect(d.status).not.toBe("planned");
        expect(resolveButtons(d).filter((b) => b.missing)).toEqual([]);
    });

    it.each(PLATFORM)("%s is a deployed platform segment with live links, 3 to 5 talking points and no positioning claims", (slug) => {
        const d = getDemo(slug)!;
        expect(d.status).toBe(NEEDS_SETUP.includes(slug) ? "setup" : "ready");
        expect(resolveButtons(d).filter((b) => b.missing)).toEqual([]);
        expect(d.talkingPoints.length).toBeGreaterThanOrEqual(3);
        expect(d.talkingPoints.length).toBeLessThanOrEqual(5);
        expect(JSON.stringify(d)).not.toMatch(/\b(beats?|one-ups?|better than|outperforms?|superior)\b/i);
    });

    it("marks every other flagship planned", () => {
        for (const slug of VA_SLUGS.filter((s) => !VALIDATED.includes(s) && !NEEDS_SETUP.includes(s))) expect(getDemo(slug)?.status, slug).toBe("planned");
    });

    it("gives the Foundry benefits assistant a doc link and no Fabric item buttons", () => {
        const d = getDemo("va-benefits-assistant")!;
        expect(d.buttons.every((b) => !b.type)).toBe(true);
        expect(d.buttons.some((b) => b.kind === "guide" && b.href === "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/va/benefits-assistant/")).toBe(true);
    });
});

describe("VA journeys", () => {
    it("A veteran's claim runs claims DI, backlog, benefits assistant", () => {
        const j = getJourney("va-veteran-claim")!;
        expect(j.title).toBe("A veteran's claim");
        expect(j.steps.map((s) => s.demo)).toEqual(["va-claims-document-intelligence", "va-disability-claims-backlog", "va-benefits-assistant"]);
        expect(resolveJourney(j).unresolved).toEqual([]);
    });

    it("A veteran's care runs access, community care, PACT Act, population health", () => {
        const j = getJourney("va-veteran-care")!;
        expect(j.title).toBe("A veteran's care");
        expect(j.steps.map((s) => s.demo)).toEqual(["va-health-access-wait-times", "va-community-care", "va-pact-act-toxic-exposure", "va-population-health-synthea"]);
        expect(resolveJourney(j).unresolved).toEqual([]);
    });
});

describe("VaKpis", () => {
    it("renders nothing when the va connector is not configured", () => {
        const { container } = render(withTheme(<VaKpis deployed={false} />));
        expect(screen.queryByTestId("va-kpis")).toBeNull();
        expect(container).toBeEmptyDOMElement();
    });

    it("shows values when the query succeeds", () => {
        query.current = {
            data: {
                status: "success",
                table: {
                    columns: [{ name: "[Pending Claims]" }, { name: "[Backlog Claims]" }, { name: "[Backlog %]" }, { name: "[Claims Completed]" }, { name: "[Avg Days to Complete]" }],
                    rows: [[4210, 905, 0.215, 52000, 118.4]],
                },
            },
            isLoading: false,
            error: undefined,
            refetch: vi.fn(),
        };
        render(withTheme(<VaKpis deployed />));
        expect(screen.getByTestId("va-kpis")).toHaveAttribute("data-state", "ready");
    });

    it("shows a loading state while the query runs", () => {
        query.current = { data: undefined, isLoading: true, error: undefined, refetch: vi.fn() };
        render(withTheme(<VaKpis deployed />));
        expect(screen.getByTestId("va-kpis")).toHaveAttribute("data-state", "loading");
    });

    it("shows a visible error with retry when the query fails", () => {
        query.current = { data: undefined, isLoading: false, error: new Error("no access"), refetch: vi.fn() };
        render(withTheme(<VaKpis deployed />));
        expect(screen.getByTestId("va-kpis")).toHaveAttribute("data-state", "error");
        expect(screen.getByRole("alert")).toHaveTextContent(/no access/);
        expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
    });
});

describe("VA landing and sections", () => {
    it("renders the disclaimer, the KPI strip and a six-domain map", () => {
        query.current = { data: undefined, isLoading: true, error: undefined, refetch: vi.fn() };
        const { container } = render(withTheme(<VaLandingPage />));
        expect(screen.getByRole("heading", { name: "VA Mission" })).toBeInTheDocument();
        expect(screen.getByTestId("va-disclaimer")).toHaveTextContent(VA_DISCLAIMER);
        expect(screen.getByTestId("va-kpis")).toBeInTheDocument();
        expect(container.querySelectorAll("[data-domain]")).toHaveLength(6);
        expect(container.querySelectorAll("[data-flagship]")).toHaveLength(18);
        expect(screen.getByText("A veteran's claim")).toBeInTheDocument();
        expect(screen.getByText("A veteran's care")).toBeInTheDocument();
    });

    it("claims document intelligence shows the sample form, the PDFs in OneLake and the extraction notebook", () => {
        const buttons = resolveButtons(getDemo("va-claims-document-intelligence")!);
        expect(buttons.filter((b) => b.missing)).toEqual([]);
        const labels = buttons.map((b) => b.label);
        for (const label of ["Sample claim form (PDF)", "Claim PDFs in OneLake", "Extraction notebook", "Pipeline", "Open workspace"]) expect(labels).toContain(label);
        expect(buttons.find((b) => b.label === "Sample claim form (PDF)")?.url).toBe("samples/va-claim-form-sample.pdf");
    });

    it("domain map badges a deployed segment with a pending portal step as Setup step, not Validated", () => {
        const { container } = render(<VaDomainMap />);
        const card = container.querySelector('[data-flagship="va-fine-grained-security"]');
        expect(card).toHaveTextContent("Setup step");
        expect(card).not.toHaveTextContent("Validated");
        expect(container.querySelector('[data-flagship="va-databricks-fabric-zero-copy"]')).toHaveTextContent("Validated");
    });

    it("domain map links every flagship to its demo page", () => {
        const { container } = render(<VaDomainMap />);
        expect(container.querySelector('[data-flagship="va-it-ops-realtime"] a')).toHaveAttribute("href", "#/demo/va-it-ops-realtime?from=va-enterprise");
    });

    it("section page shows the disclaimer and the planned long tail", () => {
        render(withTheme(<SectionPage id="va-benefits" />));
        expect(screen.getByTestId("va-disclaimer")).toHaveTextContent(VA_DISCLAIMER);
        expect(screen.getByTestId("section-planned")).toHaveTextContent("Appeals");
    });
});
