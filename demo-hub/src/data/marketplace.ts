// VA data marketplace: the VA data products presented like a OneLake catalog.
// Items are the curated va-items.ts metadata joined to the tenant catalog (ids and links come from the catalog). All data is synthetic.

import { catalogTenant, fabricLink, lineageLink, onelakeCatalogLink } from "./catalog";
import { vaItemRecords, type VaItemRecord, type VaItemType } from "./va-items";

export type ProductType = "Lakehouse gold" | "Semantic model" | "Data agent" | "Report" | "Eventhouse" | "Real-Time dashboard" | "Activator";

export const PRODUCT_TYPES: ProductType[] = ["Lakehouse gold", "Semantic model", "Data agent", "Report", "Eventhouse", "Real-Time dashboard", "Activator"];

const TYPE_LABEL: Record<VaItemType, ProductType> = {
    Lakehouse: "Lakehouse gold",
    SemanticModel: "Semantic model",
    DataAgent: "Data agent",
    Report: "Report",
    Eventhouse: "Eventhouse",
    KQLDashboard: "Real-Time dashboard",
    Reflex: "Activator",
};

export const PRODUCT_OWNER = "VA showcase team (synthetic)";

export interface DataProduct {
    key: string;
    name: string;
    type: ProductType;
    /** The `VA - ...` workspace the product lives in. */
    domain: string;
    description: string;
    owner: string;
    endorsement: "Certified" | "None";
    /** Sensitivity label text; only the gold lakehouses carry one. */
    sensitivity: "Confidential" | null;
    freshness: string;
    itemName: string;
    openUrl: string;
    lineageUrl: string;
    /** The item in the OneLake catalog, where access is requested. */
    requestUrl: string;
}

export function toProduct(r: VaItemRecord): DataProduct {
    const certified = r.type === "Lakehouse" || r.type === "SemanticModel";
    const streaming = r.type === "Eventhouse" || r.type === "KQLDashboard" || r.type === "Reflex";
    return {
        key: r.id,
        name: r.name,
        type: TYPE_LABEL[r.type],
        domain: r.workspace,
        description: r.description,
        owner: PRODUCT_OWNER,
        endorsement: certified ? "Certified" : "None",
        sensitivity: r.type === "Lakehouse" ? "Confidential" : null,
        freshness: streaming ? "Streaming (demo)" : "Daily (demo)",
        itemName: r.itemName,
        openUrl: r.url || fabricLink(catalogTenant(), r.workspaceId, r.type, r.id) || lineageLink(r.workspaceId),
        lineageUrl: lineageLink(r.workspaceId),
        requestUrl: onelakeCatalogLink(r.id),
    };
}

export const products: DataProduct[] = vaItemRecords.map(toProduct);

/** Domains in display order (the six `VA - ...` workspaces). */
export const productDomains: string[] = Array.from(new Set(products.map((p) => p.domain)));

export interface ProductFilter {
    q?: string;
    domain?: string;
    type?: string;
}

export function filterProducts(f: ProductFilter, list: DataProduct[] = products): DataProduct[] {
    const q = (f.q ?? "").trim().toLowerCase();
    return list.filter(
        (p) =>
            (!f.domain || p.domain === f.domain) &&
            (!f.type || p.type === f.type) &&
            (!q || `${p.name} ${p.description} ${p.type} ${p.domain} ${p.itemName}`.toLowerCase().includes(q)),
    );
}
