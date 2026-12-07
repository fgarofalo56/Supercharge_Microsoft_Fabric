import { afterEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { VA_DISCLAIMER } from "@/data/demos";
import { RUN_OF_SHOW_ID, getScript, scriptMinutes } from "@/data/scripts";
import { DemoCard, PresentButton } from "./demo-ui";
import { getDemo } from "@/data/demos";
import { formatClock } from "@/lib/presenter";
import { PresenterPage } from "./presenter";

afterEach(() => vi.useRealTimers());

describe("PresenterPage", () => {
    it("moves between steps with the buttons and the arrow keys, and stops at the ends", () => {
        render(<PresenterPage id="va-disability-claims-backlog" />);
        const title = () => screen.getByTestId("step-title").textContent;
        const script = getScript("va-disability-claims-backlog")!;
        expect(title()).toBe(script.steps[0].title);
        expect(screen.getByRole("button", { name: /previous/i })).toBeDisabled();

        fireEvent.click(screen.getByRole("button", { name: /next/i }));
        expect(title()).toBe(script.steps[1].title);

        fireEvent.keyDown(window, { key: "ArrowLeft" });
        expect(title()).toBe(script.steps[0].title);
        fireEvent.keyDown(window, { key: "ArrowRight" });
        fireEvent.keyDown(window, { key: "ArrowRight" });
        fireEvent.keyDown(window, { key: "ArrowRight" });
        expect(title()).toBe(script.steps.at(-1)!.title);
        expect(screen.getByRole("button", { name: /next/i })).toBeDisabled();
        expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", String(script.steps.length));
    });

    it("ignores arrow keys while typing in a field", () => {
        render(
            <>
                <input aria-label="notes" />
                <PresenterPage id="va-disability-claims-backlog" />
            </>,
        );
        const first = screen.getByTestId("step-title").textContent;
        fireEvent.keyDown(screen.getByLabelText("notes"), { key: "ArrowRight" });
        expect(screen.getByTestId("step-title").textContent).toBe(first);
    });

    it("hides the expected answer until revealed, and offers a copy button", () => {
        render(<PresenterPage id="va-disability-claims-backlog" />);
        fireEvent.click(screen.getByRole("button", { name: /next/i }));
        expect(screen.queryByTestId("expected-answer")).toBeNull();
        expect(screen.getAllByRole("button", { name: /copy question/i }).length).toBeGreaterThanOrEqual(2);
        fireEvent.click(screen.getAllByRole("button", { name: /reveal expected answer/i })[0]);
        expect(screen.getByTestId("expected-answer")).toHaveTextContent("Ravenhaven 351 pending / 149 backlog (42.45%)");
    });

    it("keeps the fallback in a collapsible", () => {
        render(<PresenterPage id="va-disability-claims-backlog" />);
        const fb = screen.getByTestId("fallback");
        expect(fb.closest("details")).not.toBeNull();
        expect(fb.closest("details")).not.toHaveAttribute("open");
    });

    it("runs a timer against the planned duration", () => {
        vi.useFakeTimers();
        render(<PresenterPage id="va-disability-claims-backlog" />);
        const planned = scriptMinutes(getScript("va-disability-claims-backlog")!);
        expect(screen.getByTestId("timer")).toHaveTextContent(`00:00 / ${formatClock(planned * 60)}`);
        fireEvent.click(screen.getByRole("button", { name: /start timer/i }));
        act(() => {
            vi.advanceTimersByTime(65_000);
        });
        expect(screen.getByTestId("timer")).toHaveTextContent("01:05");
        fireEvent.click(screen.getByRole("button", { name: /pause/i }));
        act(() => {
            vi.advanceTimersByTime(5_000);
        });
        expect(screen.getByTestId("timer")).toHaveTextContent("01:05");
        fireEvent.click(screen.getByRole("button", { name: /reset timer/i }));
        expect(screen.getByTestId("timer")).toHaveTextContent("00:00");
    });

    it("shows the VA disclaimer on every VA step and none on a non-VA demo", () => {
        const { unmount } = render(<PresenterPage id="va-budget-execution" />);
        const script = getScript("va-budget-execution")!;
        for (let i = 0; i < script.steps.length; i++) {
            expect(screen.getByTestId("va-disclaimer")).toHaveTextContent(VA_DISCLAIMER);
            fireEvent.keyDown(window, { key: "ArrowRight" });
        }
        unmount();
        render(<PresenterPage id="cms-lakehouse" />);
        expect(screen.queryByTestId("va-disclaimer")).toBeNull();
        expect(screen.getByText("Derived from the demo card")).toBeInTheDocument();
    });

    it("resolves the deep links of the card for each step", () => {
        render(<PresenterPage id="va-it-ops-realtime" />);
        const link = within(screen.getByTestId("step")).getByRole("link", { name: /Real-Time Dashboard/ });
        expect(link).toHaveAttribute("href", expect.stringContaining("/kustodashboards/"));
    });

    it("runs the VA run of show with segment labels, the total time and the disclaimer", () => {
        render(<PresenterPage id={RUN_OF_SHOW_ID} />);
        const ros = getScript(RUN_OF_SHOW_ID)!;
        expect(screen.getByTestId("va-disclaimer")).toHaveTextContent(VA_DISCLAIMER);
        expect(screen.getByTestId("timer")).toHaveTextContent(formatClock(scriptMinutes(ros) * 60));
        expect(screen.getByRole("navigation", { name: "Steps" })).toHaveTextContent("Journey 1: A veteran's claim");
        fireEvent.click(screen.getByRole("button", { name: /Claims Document Intelligence: The claim forms in OneLake/ }));
        expect(screen.getByTestId("step")).toHaveTextContent("Journey 1");
        expect(within(screen.getByTestId("step")).getByRole("link", { name: /Sample claim form \(PDF\)/ })).toHaveAttribute("href", "samples/va-claim-form-sample.pdf");
    });

    it("renders not-found for an unknown demo", () => {
        render(<PresenterPage id="no-such-demo" />);
        expect(screen.queryByTestId("presenter")).toBeNull();
    });
});

describe("Present button", () => {
    it("is on every demo card and links to the presenter route", () => {
        const { container } = render(<DemoCard demo={getDemo("cms-lakehouse")!} />);
        expect(container.querySelector('a[href="#/present/cms-lakehouse"]')).not.toBeNull();
        render(<PresentButton slug="va-budget-execution" />);
        expect(screen.getAllByRole("link", { name: /present/i }).some((a) => a.getAttribute("href") === "#/present/va-budget-execution")).toBe(true);
    });
});
