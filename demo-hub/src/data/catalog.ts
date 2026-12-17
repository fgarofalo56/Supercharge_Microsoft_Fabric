// Typed access to the bundled tenant catalog (generated from live Fabric REST by
// scripts/demo_deploy/hub_catalog.py). Every tenant id and deep link in the hub comes from
// here: nothing else in src/ may hard-code a tenant, workspace or item id.
import raw from "./demo-catalog.json";

export interface CatalogItem {
    type: string;
    name: string;
    id: string;
    /** Deep link; null/absent for item types the generator has no route for (built from ids instead). */
    url?: string | null;
}

export interface JumpstartMeta {
    logical_id: string;
    type?: string;
    difficulty?: string;
    description?: string;
    workloads?: string[];
    scenarios?: string[];
    entry_point?: string;
    minutes_to_complete?: string;
}

/** Governance read back live by hub_catalog.py: display names only, never ids. Absent = nothing known. */
export interface CatalogGovernance {
    tags: string[];
    /** Sensitivity label display name; null when it could not be read back. */
    label: string | null;
    /**
     * True only when the manifest asks for public sharing and every item carries the matching label;
     * false when a label was read but that is not so; null or absent when no label was read back (unknown).
     */
    shareable?: boolean | null;
}

export interface CatalogWorkspace {
    name: string;
    id: string;
    /** Optional: old catalogs and workspaces without a use-case manifest have no governance key. */
    governance?: CatalogGovernance | null;
    url?: string | null;
    description?: string | null;
    kind: "showcase" | "jumpstart" | "usecase";
    jumpstart: JumpstartMeta | null;
    items: CatalogItem[];
}

export interface Catalog {
    tenant: string;
    /**
     * Workspace-name prefix the deployment used (`hub up --prefix`). Curated cards name
     * workspaces without it, so lookups try `<prefix><name>` as well. Absent or "" = no prefix.
     */
    prefix?: string;
    workspaces: CatalogWorkspace[];
    /**
     * OPTIONAL map of app key to external URL, e.g. `{"prescriber-explorer": "https://..."}`.
     * Not emitted by hub_catalog.py yet; when absent, buttons that need an app URL are hidden.
     */
    apps?: Record<string, string>;
}

const catalog = raw as unknown as Catalog;

export const workspaces: CatalogWorkspace[] = catalog.workspaces;

export function findWorkspace(name: string, source: Catalog = catalog): CatalogWorkspace | undefined {
    const prefixed = source.prefix ? `${source.prefix}${name}` : null;
    return source.workspaces.find((w) => w.name === name) ?? (prefixed ? source.workspaces.find((w) => w.name === prefixed) : undefined);
}

/** Governance of a workspace, tolerant of old catalogs: null unless there is something real to show. */
export function workspaceGovernance(ws: CatalogWorkspace | undefined): (CatalogGovernance & { shareable: boolean | null }) | null {
    const g = ws?.governance;
    if (!g || typeof g !== "object") return null;
    const tags = Array.isArray(g.tags) ? g.tags.filter((t) => typeof t === "string" && t) : [];
    const label = typeof g.label === "string" && g.label ? g.label : null;
    if (tags.length === 0 && label === null) return null;
    return { tags, label, shareable: typeof g.shareable === "boolean" ? g.shareable : null };
}

export const totalItems = workspaces.reduce((n, w) => n + w.items.length, 0);

/** Same item-type to URL segment table as ROUTE in scripts/demo_deploy/hub_catalog.py. */
export const ROUTE: Record<string, string> = {
    DataAgent: "aiskills",
    DataPipeline: "pipelines",
    Environment: "sparkenvironments",
    Eventhouse: "eventhouses",
    Eventstream: "eventstreams",
    KQLDatabase: "databases",
    KQLDashboard: "kustodashboards",
    KQLQueryset: "queryworkbenches",
    Lakehouse: "lakehouses",
    Notebook: "synapsenotebooks",
    Ontology: "ontologies",
    Report: "reports",
    SemanticModel: "datasets",
    SparkJobDefinition: "sparkjobdefinitions",
    SQLDatabase: "sqldatabases",
    VariableLibrary: "variablelibraries",
    Warehouse: "warehouses",
    Reflex: "reflexes",
    MLExperiment: "mlexperiments",
    MLModel: "mlmodels",
    GraphModel: "graphmodels",
    UserDataFunction: "userdatafunctions",
    CopyJob: "copyjobs",
    Dataflow: "dataflows",
    AppBackend: "appbackends",
};

const FABRIC = "https://app.fabric.microsoft.com";

function tail(tenant: string): string {
    return `ctid=${tenant}&experience=fabric-developer`;
}

/** The deployment's workspace-name prefix ("" when none was used). */
export function catalogPrefix(source: Catalog = catalog): string {
    return source.prefix ?? "";
}

/** The tenant id of the bundled catalog. */
export function catalogTenant(source: Catalog = catalog): string {
    return source.tenant;
}

/** Same format as `hub_catalog.link`: a workspace (no type) or an item deep link; null for unrouted types. */
export function fabricLink(tenant: string, workspaceId: string, type?: string, itemId?: string): string | null {
    const base = `${FABRIC}/groups/${workspaceId}`;
    if (!type) return `${base}/list?${tail(tenant)}`;
    const route = ROUTE[type];
    if (!route || !itemId) return null;
    return `${base}/${route}/${itemId}?${tail(tenant)}`;
}

/** Workspace deep link: the catalog's own url, else built from tenant and id. Null when the workspace is absent. */
export function workspaceLink(name: string, source: Catalog = catalog): string | null {
    const ws = findWorkspace(name, source);
    if (!ws) return null;
    return ws.url || fabricLink(source.tenant, ws.id);
}

/** Item deep link for an item resolved from a workspace of the catalog. */
export function itemUrl(ws: CatalogWorkspace, item: CatalogItem, source: Catalog = catalog): string | null {
    return item.url || fabricLink(source.tenant, ws.id, item.type, item.id);
}

/** Item deep link by workspace and item name (and optionally type). Null when the catalog has no such item. */
export function itemLink(workspaceName: string, itemName: string, type?: string, source: Catalog = catalog): string | null {
    const ws = findWorkspace(workspaceName, source);
    const item = ws?.items.find((i) => i.name === itemName && (!type || i.type === type));
    return ws && item ? itemUrl(ws, item, source) : null;
}

/** Lineage view of a workspace (the catalog has no url for it, so it is built from tenant and id). */
export function lineageLink(workspaceId: string, source: Catalog = catalog): string {
    return `${FABRIC}/groups/${workspaceId}/lineage?${tail(source.tenant)}`;
}

/** OneLake catalog entry for an item id, where access is requested. */
export function onelakeCatalogLink(itemId: string, source: Catalog = catalog): string {
    return `${FABRIC}/onelake-catalog?${tail(source.tenant)}&itemId=${itemId}`;
}

/** Optional external app URL (see `Catalog.apps`); null when the catalog does not list it. */
export function appLink(key: string, source: Catalog = catalog): string | null {
    return source.apps?.[key] ?? null;
}
