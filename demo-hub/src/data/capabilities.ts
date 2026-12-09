// The capability map: what Fabric does on its own, with Azure AI, and across clouds.
// Every tile must link to an existing demo (by slug) or to a documentation page.

import { getDemo } from "./demos";

export type CapabilityLink = { kind: "demo"; slug: string } | { kind: "doc"; url: string };

export type CapabilityIcon =
    | "lakehouse"
    | "warehouse"
    | "spark"
    | "realtime"
    | "science"
    | "bi"
    | "mlv"
    | "ontology"
    | "monitor"
    | "app"
    | "agent"
    | "copilot"
    | "foundry"
    | "teams"
    | "cloud"
    | "snowflake"
    | "databricks"
    | "mirror"
    | "shortcut";

export interface Capability {
    id: string;
    title: string;
    blurb: string;
    icon: CapabilityIcon;
    link: CapabilityLink;
}

export interface CapabilityGroup {
    id: "fabric" | "ai" | "multicloud";
    title: string;
    blurb: string;
    tiles: Capability[];
}

const L = "https://learn.microsoft.com/en-us";

export const capabilityGroups: CapabilityGroup[] = [
    {
        id: "fabric",
        title: "Fabric workloads",
        blurb: "One OneLake, every engine. Pick the workload that fits the team.",
        tiles: [
            { id: "lakehouse", title: "Lakehouse and Direct Lake", blurb: "Delta tables in OneLake read directly by Power BI, with no import.", icon: "lakehouse", link: { kind: "demo", slug: "cms-lakehouse" } },
            { id: "warehouse", title: "Warehouse", blurb: "A T-SQL gold layer over the same data, for SQL-first teams.", icon: "warehouse", link: { kind: "demo", slug: "cms-warehouse" } },
            { id: "spark", title: "Data Engineering", blurb: "Spark notebooks, pipelines and performance tuning at scale.", icon: "spark", link: { kind: "demo", slug: "spark-performance-engineering" } },
            { id: "mlv", title: "Materialized lake views", blurb: "Declare the medallion once and let Fabric keep it fresh.", icon: "mlv", link: { kind: "demo", slug: "materialized-lake-views" } },
            { id: "rti", title: "Real-Time Intelligence", blurb: "Eventstreams into Eventhouse, KQL dashboards and Activator alerts.", icon: "realtime", link: { kind: "demo", slug: "banking-loan-fraud" } },
            { id: "science", title: "Data Science", blurb: "Train in Fabric and score inside Eventhouse to catch anomalies.", icon: "science", link: { kind: "demo", slug: "multivariate-anomaly-detection" } },
            { id: "ontology", title: "Ontology and governance", blurb: "Business entities defined once as a governed virtual layer.", icon: "ontology", link: { kind: "demo", slug: "cms-ontology" } },
            { id: "apps", title: "Fabric Apps", blurb: "A custom React app over a semantic model, running as the viewer.", icon: "app", link: { kind: "demo", slug: "prescriber-explorer" } },
            { id: "monitor", title: "Platform monitoring", blurb: "Capacity, activity and item events for the tenant itself.", icon: "monitor", link: { kind: "demo", slug: "fpm-capacity-events" } },
        ],
    },
    {
        id: "ai",
        title: "Azure AI and Copilot",
        blurb: "Ask questions in plain language, on governed data.",
        tiles: [
            { id: "data-agents", title: "Data agents", blurb: "Build, govern and evaluate agents over models and lakehouses.", icon: "agent", link: { kind: "demo", slug: "data-agents" } },
            { id: "copilot", title: "Copilot in Fabric", blurb: "Generate a report page or a query from a single prompt.", icon: "copilot", link: { kind: "demo", slug: "cms-lakehouse" } },
            { id: "foundry", title: "Azure AI Foundry", blurb: "Use a Fabric data agent as a grounded tool in a Foundry agent.", icon: "foundry", link: { kind: "doc", url: `${L}/fabric/data-science/data-agent-foundry` } },
            { id: "copilot-studio", title: "Copilot Studio", blurb: "Connect a data agent to a Copilot Studio agent.", icon: "teams", link: { kind: "doc", url: `${L}/fabric/data-science/data-agent-microsoft-copilot-studio` } },
            { id: "m365", title: "Microsoft 365 Copilot and Teams", blurb: "Bring a data agent into Microsoft 365 Copilot and Teams.", icon: "teams", link: { kind: "doc", url: `${L}/fabric/data-science/data-agent-microsoft-365-copilot` } },
            { id: "agent-concepts", title: "How data agents work", blurb: "Architecture, grounding sources and configuration.", icon: "agent", link: { kind: "doc", url: `${L}/fabric/data-science/concept-data-agent` } },
        ],
    },
    {
        id: "multicloud",
        title: "Multi-cloud and open data",
        blurb: "Reach data where it lives, or mirror it in, without rebuilding pipelines.",
        tiles: [
            { id: "s3", title: "Amazon S3 shortcut", blurb: "Read S3 data in place from OneLake.", icon: "shortcut", link: { kind: "doc", url: `${L}/fabric/onelake/create-s3-shortcut` } },
            { id: "gcs", title: "Google Cloud Storage shortcut", blurb: "Read GCS buckets in place from OneLake.", icon: "cloud", link: { kind: "doc", url: `${L}/fabric/onelake/create-gcs-shortcut` } },
            { id: "adls", title: "ADLS Gen2 shortcut", blurb: "Point OneLake at Azure storage without copying.", icon: "shortcut", link: { kind: "doc", url: `${L}/fabric/onelake/create-adls-shortcut` } },
            { id: "snowflake", title: "Snowflake mirroring", blurb: "Replicate Snowflake tables into OneLake as Delta.", icon: "snowflake", link: { kind: "doc", url: `${L}/fabric/database/mirrored-database/snowflake` } },
            { id: "databricks", title: "Azure Databricks mirroring", blurb: "Surface Unity Catalog tables in Fabric with no data movement.", icon: "databricks", link: { kind: "doc", url: `${L}/fabric/mirroring/azure-databricks` } },
            { id: "mirror", title: "Database mirroring", blurb: "Near real-time replicas of operational databases.", icon: "mirror", link: { kind: "doc", url: `${L}/fabric/database/mirrored-database/overview` } },
            { id: "shortcuts", title: "OneLake shortcuts", blurb: "The one mechanism behind every external-storage link.", icon: "shortcut", link: { kind: "doc", url: `${L}/fabric/onelake/onelake-shortcuts` } },
        ],
    },
];

/** Resolves a capability link to an in-app route target or an external URL. */
export function resolveCapabilityLink(link: CapabilityLink): { kind: "demo"; slug: string; title: string } | { kind: "doc"; url: string } | undefined {
    if (link.kind === "doc") return /^https:\/\//.test(link.url) ? link : undefined;
    const demo = getDemo(link.slug);
    return demo ? { kind: "demo", slug: demo.slug, title: demo.title } : undefined;
}

export const allCapabilities: Capability[] = capabilityGroups.flatMap((g) => g.tiles);
