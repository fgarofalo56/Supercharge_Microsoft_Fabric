import { beforeEach, describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { hrefFor, parseHash } from "@/lib/route";
import { guideStepIds, setupGuides } from "@/data/setup-guides";
import { SetupGuideButton } from "./demo-ui";
import { SetupGuidePage } from "./setup-guide";

const SLUG = "fpm-activity-events";

describe("setup route", () => {
    it("round-trips through hrefFor and parseHash", () => {
        const href = hrefFor({ page: "setup", slug: SLUG });
        expect(href).toBe(`#/setup/${SLUG}`);
        expect(parseHash(href)).toEqual({ page: "setup", slug: SLUG });
    });
});

describe("SetupGuideButton", () => {
    it("renders for a config-blocked demo", () => {
        render(<SetupGuideButton slug={SLUG} />);
        expect(screen.getByRole("link", { name: /Setup guide/ })).toHaveAttribute("href", `#/setup/${SLUG}`);
    });

    it("renders nothing for a demo without a guide", () => {
        const { container } = render(<SetupGuideButton slug="cms-lakehouse" />);
        expect(container).toBeEmptyDOMElement();
    });
});

/** In-memory Storage: on Node 25+ the runtime's own localStorage global shadows jsdom's and is undefined. */
function memoryStorage(): Storage {
    const data = new Map<string, string>();
    return {
        get length() {
            return data.size;
        },
        clear: () => data.clear(),
        getItem: (k) => data.get(k) ?? null,
        key: (i) => [...data.keys()][i] ?? null,
        removeItem: (k) => void data.delete(k),
        setItem: (k, v) => void data.set(k, String(v)),
    };
}

describe("SetupGuidePage", () => {
    beforeEach(() => {
        Object.defineProperty(window, "localStorage", { value: memoryStorage(), configurable: true });
    });

    it("renders every step, the verify step and copyable code", () => {
        const guide = setupGuides[SLUG];
        render(<SetupGuidePage slug={SLUG} />);
        for (const s of guide.steps) expect(screen.getByText(s.title)).toBeInTheDocument();
        expect(screen.getByText(`Verify: ${guide.verify.title}`)).toBeInTheDocument();
        expect(screen.getAllByRole("button", { name: /^Copy / }).length).toBeGreaterThan(0);
        expect(screen.getByTestId("setup-progress")).toHaveTextContent(`0 of ${guideStepIds(guide).length} steps done`);
    });

    it("persists ticked steps across remounts", () => {
        const guide = setupGuides[SLUG];
        const first = render(<SetupGuidePage slug={SLUG} />);
        fireEvent.click(screen.getAllByRole("checkbox")[0]);
        expect(screen.getByTestId("setup-progress")).toHaveTextContent("1 of");
        expect(JSON.parse(window.localStorage.getItem(`setup:${SLUG}`) ?? "[]")).toEqual([guide.steps[0].id]);
        first.unmount();

        render(<SetupGuidePage slug={SLUG} />);
        expect(screen.getByTestId("setup-progress")).toHaveTextContent("1 of");
        fireEvent.click(screen.getByRole("button", { name: /Reset/ }));
        expect(screen.getByTestId("setup-progress")).toHaveTextContent("0 of");
        expect(window.localStorage.getItem(`setup:${SLUG}`)).toBeNull();
    });

    it("shows not-found for an unknown slug", () => {
        render(<SetupGuidePage slug="no-such-demo" />);
        expect(screen.queryByTestId("setup-progress")).toBeNull();
    });
});
