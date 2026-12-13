import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ThemeContext } from "@/hooks/theme.context";
import { LiveKpis } from "./pages";

const query = vi.hoisted(() => ({ error: undefined as Error | undefined }));
vi.mock("@/hooks/use-semantic-model-query", () => ({
    useSemanticModelQuery: () => ({ data: undefined, isLoading: false, error: query.error, refetch: () => Promise.resolve() }),
}));

function renderStrip(message: string) {
    query.error = new Error(message);
    render(
        <ThemeContext.Provider value={{ isDark: false, toggleTheme: vi.fn(), theme: {} as never }}>
            <LiveKpis configured />
        </ThemeContext.Provider>,
    );
}

describe("CMS strip errors", () => {
    beforeEach(() => {
        query.error = undefined;
    });

    it("says the data is still loading when the CMS table does not exist yet", () => {
        renderStrip("Invalid object name 'dbo.cms_provider_drug_costs_star'.");
        expect(screen.getByRole("alert")).toHaveTextContent("CMS data is still loading");
        expect(screen.getByRole("alert")).not.toHaveTextContent("Invalid object name");
        expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
    });

    it("still shows any other error as it is", () => {
        renderStrip("Dataset not found");
        expect(screen.getByRole("alert")).toHaveTextContent("Live metrics are unavailable: Dataset not found");
    });
});
