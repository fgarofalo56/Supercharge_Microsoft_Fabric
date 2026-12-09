import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { LiveKpis } from "./pages";
import { VaKpis } from "./va";

describe("KPI strips hide when their connector is not configured", () => {
    it("renders nothing for the CMS strip", () => {
        const { container } = render(<LiveKpis configured={false} />);
        expect(container).toBeEmptyDOMElement();
    });

    it("renders nothing for the VA strip", () => {
        const { container } = render(<VaKpis deployed={false} />);
        expect(container).toBeEmptyDOMElement();
    });
});
