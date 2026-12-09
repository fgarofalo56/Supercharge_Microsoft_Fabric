import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ArchitectureHero } from "./architecture-hero";

function mockMotion(reduce: boolean) {
    vi.stubGlobal("matchMedia", (q: string) => ({
        matches: reduce && q.includes("reduce"),
        media: q,
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
    }));
}

afterEach(() => vi.unstubAllGlobals());

describe("ArchitectureHero", () => {
    it("renders a static diagram when reduced motion is requested", () => {
        mockMotion(true);
        const { container } = render(<ArchitectureHero />);
        expect(screen.getByTestId("architecture-hero")).toHaveAttribute("data-motion", "static");
        expect(container.querySelectorAll("[data-particle]")).toHaveLength(0);
        expect(container.querySelector('[data-node="onelake"]')).not.toBeNull();
    });

    it("animates flow particles otherwise", () => {
        mockMotion(false);
        const { container } = render(<ArchitectureHero />);
        expect(screen.getByTestId("architecture-hero")).toHaveAttribute("data-motion", "animated");
        expect(container.querySelectorAll("[data-particle]").length).toBeGreaterThanOrEqual(3);
    });

    it("exposes an accessible description", () => {
        mockMotion(true);
        render(<ArchitectureHero />);
        expect(screen.getByRole("img", { name: /fabric architecture/i })).toBeInTheDocument();
    });
});
