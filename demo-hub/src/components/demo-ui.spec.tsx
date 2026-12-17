import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { demoDeployed, demoReadiness, demos, demoWorkspace, resolveButtons, type Demo } from "@/data/demos";
import { workspaceGovernance } from "@/data/catalog";
import { DemoCard, GovernanceChips, LaunchButton, ReadinessBadge } from "./demo-ui";

const base = demos.find((d) => d.slug === "cms-lakehouse") as Demo;
const withGhost: Demo = {
    ...base,
    buttons: [{ kind: "report", label: "Ghost report", type: "Report", name: "does_not_exist", primary: true }, ...base.buttons],
};

describe("resolveButtons", () => {
    it("returns unresolved buttons flagged instead of dropping them", () => {
        const ghost = resolveButtons(withGhost).find((b) => b.label === "Ghost report");
        expect(ghost).toMatchObject({ missing: true, url: null });
        expect(resolveButtons(withGhost).filter((b) => !b.missing).every((b) => !!b.url)).toBe(true);
    });
});

describe("readiness and link-missing UI", () => {
    it("derives readiness from status", () => {
        expect(demoReadiness({ ...base, status: "ready" }).level).toBe("ready");
        expect(demoReadiness({ ...base, status: "start" }).level).toBe("attention");
        expect(demoReadiness({ ...base, status: "config" }).level).toBe("blocked");
        expect(demoReadiness({ ...base, status: "tutorial" }).level).toBe("guided");
        expect(demoReadiness(withGhost).missingLinks).toBe(1);
    });

    it("shows a disabled link missing state", () => {
        const ghost = resolveButtons(withGhost).find((b) => b.missing)!;
        render(<LaunchButton button={ghost} />);
        expect(screen.getByText("link missing")).toBeInTheDocument();
        expect(screen.queryByRole("link")).toBeNull();
    });

    it("badges a demo card with its readiness and missing-link count", () => {
        render(<ReadinessBadge demo={withGhost} />);
        expect(screen.getByText("Ready to present")).toBeInTheDocument();
        expect(screen.getByText(/1 link missing/)).toBeInTheDocument();
        render(<DemoCard demo={withGhost} />);
        // Partial presence: the buttons that resolve stay, the unresolved one is hidden.
        expect(screen.queryByText("link missing")).toBeNull();
        expect(screen.queryByText("Ghost report")).toBeNull();
        const resolvedPrimary = resolveButtons(withGhost).filter((b) => b.primary && !b.missing)[0];
        expect(screen.getByRole("link", { name: new RegExp(resolvedPrimary.label) })).toHaveAttribute("href", resolvedPrimary.url!);
    });
});

describe("governance chips", () => {
    it("show shareable state, label and tags as text", () => {
        render(<GovernanceChips governance={{ tags: ["synthetic-data"], label: "Public", shareable: true }} />);
        expect(screen.getByText("Shareable publicly")).toBeInTheDocument();
        expect(screen.getByText("Label: Public")).toBeInTheDocument();
        expect(screen.getByText("Tag: synthetic-data")).toBeInTheDocument();
    });

    it("show Internal only when a label was read and the demo is not shareable", () => {
        render(<GovernanceChips governance={{ tags: ["demo"], label: "General", shareable: false }} />);
        expect(screen.getByText("Internal only")).toBeInTheDocument();
        expect(screen.getByText("Label: General")).toBeInTheDocument();
    });

    it("show no sharing text and no label chip when the sharing state is unknown", () => {
        for (const shareable of [null, undefined]) {
            const { unmount } = render(<GovernanceChips governance={{ tags: ["demo"], label: null, shareable }} />);
            expect(screen.queryByText("Internal only")).toBeNull();
            expect(screen.queryByText("Shareable publicly")).toBeNull();
            expect(screen.queryByText(/^Label:/)).toBeNull();
            expect(screen.getByText("Tag: demo")).toBeInTheDocument();
            unmount();
        }
    });

    it("render nothing when governance is absent or empty", () => {
        const { container } = render(<GovernanceChips governance={undefined} />);
        expect(container).toBeEmptyDOMElement();
        const empty = render(<GovernanceChips governance={{ tags: [], label: null, shareable: true }} />);
        expect(empty.container).toBeEmptyDOMElement();
    });

    it("appear on a deployed demo card only when the catalog has them", () => {
        const ws = demoWorkspace(base);
        render(<DemoCard demo={base} />);
        expect(screen.queryByTestId("governance-chips") !== null).toBe(!!workspaceGovernance(ws));
    });
});

describe("card deployment status", () => {
    const notDeployed: Demo = { ...base, workspace: "No Such Workspace In This Tenant" };

    it("renders 'Not deployed in this tenant' with a doc link instead of dead buttons", () => {
        expect(demoDeployed(notDeployed)).toBe(false);
        render(<DemoCard demo={notDeployed} />);
        expect(screen.getByText("Not deployed in this tenant")).toBeInTheDocument();
        expect(screen.getByRole("link", { name: /Docs/ })).toHaveAttribute("href", expect.stringMatching(/^https:\/\//));
        expect(screen.queryByText("link missing")).toBeNull();
        expect(screen.queryByText("Lakehouse")).toBeNull();
        expect(screen.queryByText(/link(s)? missing/)).toBeNull();
    });

    it("is also not deployed when the workspace exists but none of the demo's Fabric items do", () => {
        const noItems: Demo = {
            ...base,
            buttons: [{ kind: "report", label: "Ghost report", type: "Report", name: "does_not_exist", primary: true }],
        };
        expect(demoDeployed(noItems)).toBe(false);
    });

    it("renders the optional Azure badge for requires: azure and keeps a doc link", () => {
        const azure = demos.find((d) => d.slug === "va-benefits-assistant") as Demo;
        expect(azure.requires).toBe("azure");
        render(<DemoCard demo={azure} />);
        expect(screen.getByTestId("azure-badge")).toHaveTextContent("Optional — needs Azure resources");
        expect(screen.getByRole("link", { name: /Use-case doc/ })).toBeInTheDocument();
    });

    it("tags the Azure-dependent VA cards and no plain Fabric card", () => {
        const tagged = demos.filter((d) => d.requires === "azure").map((d) => d.slug);
        expect(tagged).toEqual(expect.arrayContaining(["va-benefits-assistant", "va-claims-document-intelligence"]));
        expect(demos.find((d) => d.slug === "cms-lakehouse")?.requires).toBeUndefined();
    });

    it("hides the Prescriber Explorer app button when the catalog has no app url", () => {
        const p = demos.find((d) => d.slug === "prescriber-explorer") as Demo;
        const open = resolveButtons(p).find((b) => b.label === "Open app");
        expect(open?.url).toBe("https://prescriber-explorer.example.com");
        const unlisted: Demo = { ...p, buttons: p.buttons.map((b) => (b.app ? { ...b, app: "not-in-catalog" } : b)) };
        const hidden = resolveButtons(unlisted).find((b) => b.label === "Open app");
        expect(hidden).toMatchObject({ missing: true, optional: true });
        expect(demoReadiness(unlisted).missingLinks).toBe(0);
        render(<DemoCard demo={unlisted} />);
        expect(screen.queryByText("Open app")).toBeNull();
    });
});
