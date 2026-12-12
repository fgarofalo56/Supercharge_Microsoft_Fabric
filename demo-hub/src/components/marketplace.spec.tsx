import { describe, expect, it } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { VA_DISCLAIMER } from "@/data/demos";
import { catalogTenant } from "@/data/catalog";
import { filterProducts, productDomains, products } from "@/data/marketplace";
import { vaItemRecords } from "@/data/va-items";
import { parseHash, hrefFor } from "@/lib/route";
import { MarketplacePage } from "./marketplace";

describe("marketplace data", () => {
    it("lists only the allowed item kinds, six domains, and every item once", () => {
        expect(products).toHaveLength(40);
        expect(vaItemRecords.every((r) => r.type !== "Lakehouse" || r.itemName === "lh_gold")).toBe(true);
        expect(new Set(products.map((p) => p.key)).size).toBe(products.length);
        expect(productDomains).toEqual(["VA - AI Agents", "VA - Benefits", "VA - Health Access", "VA - Health Programs", "VA - Memorial", "VA - Enterprise"]);
    });

    it("certifies gold lakehouses and semantic models, labels lakehouses Confidential", () => {
        for (const p of products) {
            expect(p.endorsement === "Certified", p.name).toBe(p.type === "Lakehouse gold" || p.type === "Semantic model");
            expect(p.sensitivity === "Confidential", p.name).toBe(p.type === "Lakehouse gold");
            expect(p.owner).toBe("VA showcase team (synthetic)");
        }
        expect(products.filter((p) => p.type === "Lakehouse gold")).toHaveLength(6);
    });

    it("builds item, lineage and catalog links in the same shape as the hub's other deep links", () => {
        const lh = products.find((p) => p.type === "Lakehouse gold" && p.domain === "VA - AI Agents")!;
        const rec = vaItemRecords.find((r) => r.type === "Lakehouse" && r.workspace === "VA - AI Agents")!;
        expect(lh.openUrl).toBe(`https://app.fabric.microsoft.com/groups/${rec.workspaceId}/lakehouses/${rec.id}?ctid=${catalogTenant()}&experience=fabric-developer`);
        expect(lh.lineageUrl).toContain(`/groups/${rec.workspaceId}/lineage`);
        expect(lh.requestUrl).toContain("/onelake-catalog");
        expect(lh.requestUrl).toContain(`itemId=${rec.id}`);
    });

    it("filters by domain, type and search text", () => {
        expect(filterProducts({ domain: "VA - Memorial" }).every((p) => p.domain === "VA - Memorial")).toBe(true);
        expect(filterProducts({ type: "Data agent" }).every((p) => p.type === "Data agent")).toBe(true);
        expect(filterProducts({ type: "Eventhouse" })).toHaveLength(1);
        expect(filterProducts({ domain: "VA - Enterprise", type: "Report" }).map((p) => p.name)).toEqual(["Budget Execution report"]);
        expect(filterProducts({ q: "hud-vash" }).length).toBeGreaterThan(0);
        expect(filterProducts({ q: "zzz-nothing" })).toEqual([]);
        expect(filterProducts({})).toHaveLength(products.length);
    });
});

describe("MarketplacePage", () => {
    it("shows the disclaimer and every product grouped by domain, with the three actions", () => {
        render(<MarketplacePage />);
        expect(screen.getByTestId("va-disclaimer")).toHaveTextContent(VA_DISCLAIMER);
        expect(screen.getAllByTestId("product")).toHaveLength(40);
        const card = screen.getAllByTestId("product")[0];
        for (const name of ["Open", "Lineage", "Request access"]) expect(within(card).getByRole("link", { name: new RegExp(name) })).toBeInTheDocument();
        expect(screen.getAllByText("Certified").length).toBeGreaterThan(0);
        expect(screen.getAllByText("Confidential")).toHaveLength(6);
    });

    it("filters with the search box and the domain and type selects", () => {
        render(<MarketplacePage />);
        fireEvent.change(screen.getByLabelText(/^Domain/), { target: { value: "VA - Health Programs" } });
        expect(screen.getAllByTestId("product").every((c) => c.getAttribute("data-domain") === "VA - Health Programs")).toBe(true);
        fireEvent.change(screen.getByLabelText(/^Type/), { target: { value: "Report" } });
        expect(screen.getAllByTestId("product")).toHaveLength(3);
        fireEvent.change(screen.getByLabelText("Search data products"), { target: { value: "population" } });
        expect(screen.getAllByTestId("product")).toHaveLength(1);
        expect(screen.getByTestId("product-count")).toHaveTextContent("1 of 40");
        fireEvent.change(screen.getByLabelText("Search data products"), { target: { value: "zzz" } });
        expect(screen.queryAllByTestId("product")).toHaveLength(0);
        expect(screen.getByRole("status")).toHaveTextContent(/No data products match/);
    });
});

describe("routes", () => {
    it("round-trips the marketplace and presenter routes", () => {
        expect(parseHash("#/va/marketplace")).toEqual({ page: "marketplace" });
        expect(parseHash("#/va")).toEqual({ page: "va" });
        expect(parseHash("#/present/va-run-of-show")).toEqual({ page: "present", id: "va-run-of-show" });
        expect(hrefFor({ page: "marketplace" })).toBe("#/va/marketplace");
        expect(hrefFor({ page: "present", id: "cms-lakehouse" })).toBe("#/present/cms-lakehouse");
    });
});
