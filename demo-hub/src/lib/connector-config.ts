// Whether a Rayfin semantic-model connector is configured for this tenant.
//
// rayfin.yml is rendered from rayfin.template.yml with workspace and model ids taken from the same
// tenant catalog the hub bundles (CMS_WORKSPACE_ID / CMS_MODEL_ID, VA_WORKSPACE_ID / VA_MODEL_ID).
// The client has no other way to see that file, so "configured" means: the catalog lists the
// connector's target model, with a real (not all-zero placeholder) id. A KPI strip whose connector
// is not configured renders nothing instead of sending a query that can only fail.

import { findWorkspace, type Catalog } from "@/data/catalog";
import { VA_KPI_SOURCE } from "@/queries/va/kpis";

export type ConnectorName = "cms" | "va";

export const CONNECTOR_TARGETS: Record<ConnectorName, { workspace: string; model: string }> = {
    cms: { workspace: "CMS Medicare Part D Demo", model: "cms_semantic_model" },
    va: { workspace: VA_KPI_SOURCE.workspace, model: VA_KPI_SOURCE.model },
};

// Example-catalog ids are 00000000-0000-0000-0000-0000000000NN, so any id with that prefix is a placeholder.
const PLACEHOLDER_ID = /^0{8}-0{4}-0{4}-0{4}-/;

export function connectorConfigured(name: ConnectorName, source?: Catalog): boolean {
    const target = CONNECTOR_TARGETS[name];
    const ws = findWorkspace(target.workspace, source);
    const model = ws?.items.find((i) => i.type === "SemanticModel" && i.name === target.model);
    return !!ws && !!model && !PLACEHOLDER_ID.test(ws.id) && !PLACEHOLDER_ID.test(model.id);
}
