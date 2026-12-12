// VA Mission showcase helpers. Cards and sections live in demos.ts; journeys in journeys.ts.

import { sections, type Section } from "./demos";
import { connectorConfigured } from "@/lib/connector-config";

/** The six VA domain sections, in display order. */
export const vaSections: Section[] = sections.filter((s) => s.id.startsWith("va-"));

/** True when the VA connector is configured (the bundled catalog lists the KPI model). */
export function vaKpiModelDeployed(): boolean {
    return connectorConfigured("va");
}
