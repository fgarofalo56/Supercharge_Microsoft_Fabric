// Curated demo definitions layered over the live catalog.
// Status values and notes are measured in this tenant; do not change them without re-checking.

import { appLink, findWorkspace, itemUrl, workspaceLink, type CatalogItem, type CatalogWorkspace } from "./catalog";

export type DemoStatus = "ready" | "start" | "setup" | "config" | "tutorial" | "planned";

export const STATUS_META: Record<DemoStatus, { label: string; tone: string; help: string }> = {
    ready: { label: "Ready (validated)", tone: "ready", help: "Validated end to end in this tenant." },
    start: { label: "Start at demo time", tone: "start", help: "Run the emulator notebook to stream data, then stop it afterwards." },
    setup: { label: "Needs setup", tone: "setup", help: "Post-deploy steps must be finished from the portal or a laptop." },
    config: { label: "Needs operator config", tone: "config", help: "Needs a service principal and Key Vault." },
    tutorial: { label: "Hands-on tutorial", tone: "tutorial", help: "A guided lab rather than a click-through demo." },
    planned: {
        label: "Planned (not yet validated)",
        tone: "planned",
        help: "Built and documented in the repo; the Fabric deploy is not yet validated in this tenant. Links light up once the catalog is rebuilt.",
    },
};

export type ButtonKind =
    | "report"
    | "model"
    | "agent"
    | "ontology"
    | "lakehouse"
    | "warehouse"
    | "notebook"
    | "kqlDashboard"
    | "eventhouse"
    | "pipeline"
    | "map"
    | "activator"
    | "ml"
    | "app"
    | "guide"
    | "workspace";

/** A button resolved against catalog items by type (and optionally name). */
export interface ButtonSpec {
    kind: ButtonKind;
    label: string;
    type?: string;
    name?: string;
    /** Use the jumpstart entry-point notebook. */
    entryPoint?: boolean;
    /** Fixed external URL (guide). */
    href?: string;
    /** Resolve `type`/`name` in this catalog workspace instead of the demo's own. */
    workspace?: string;
    /** Key into the catalog's optional top-level `apps` map (external app URL). */
    app?: string;
    /** Never counted as a missing link; simply hidden when it does not resolve. */
    optional?: boolean;
    primary?: boolean;
}

export interface SampleQuestion {
    target: string;
    text: string;
    /** Measured answer, when the question was verified against the live agent. */
    answer?: string;
}

export interface Demo {
    slug: string;
    workspace: string;
    title: string;
    pitch: string;
    description?: string;
    status: DemoStatus;
    /** Optional badge text overriding the status's default label (status still drives counts and colour). */
    statusLabel?: string;
    statusNote: string;
    /** Optional measured stats line shown under the description. */
    stats?: string;
    /** Optional demo-delivery tip. */
    tip?: string;
    talkingPoints: string[];
    questions?: SampleQuestion[];
    /** Renders a live KPI strip from a semantic-model connector on the demo page. */
    liveKpis?: "va";
    /** Core of the demo runs outside Fabric (Foundry, Azure AI Search, Document Intelligence, Databricks). */
    requires?: "azure";
    buttons: ButtonSpec[];
    tags: string[];
}

export interface ResolvedButton {
    kind: ButtonKind;
    label: string;
    /** Deep link, or null when the catalog has no matching item (see `missing`). */
    url: string | null;
    primary: boolean;
    /** True when the spec could not be matched to a catalog item or fixed href. */
    missing: boolean;
    /** Missing optional buttons are hidden and never counted. */
    optional?: boolean;
}

const FPM_NOTE = "Needs a service principal and Key Vault configured by the operator before data flows.";
const EMULATOR_NOTE =
    "Run the *Emulator notebook to start streaming data before the demo, and stop it afterwards so it doesn't burn CUs.";


const rtiStarter = (dashboard: string, emulator: string): ButtonSpec[] => [
    { kind: "notebook", label: "Start emulator", type: "Notebook", name: emulator, primary: true },
    { kind: "kqlDashboard", label: "KQL dashboard", type: "KQLDashboard", name: dashboard, primary: true },
    { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse" },
];

/** Verbatim disclaimer shown on every VA page. */
export const VA_DISCLAIMER = "Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.";

/** Where the VA use-case docs are read from: the published docs site (MkDocs directory URLs). */
export const VA_DOCS_BASE = "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/va/";

export const vaDoc = (slug: string): string => `${VA_DOCS_BASE}${slug}/`;

/** Named buttons for a VA manifest deploy: `<id>_report`, `<id>_data_agent`, `<id>_model`, `<id>_pipeline` and the shared lh_gold. */
function vaFabricButtons(id: string): ButtonSpec[] {
    return [
        { kind: "report", label: "Report", type: "Report", name: `${id}_report`, primary: true },
        { kind: "agent", label: "Data agent", type: "DataAgent", name: `${id}_data_agent`, primary: true },
        { kind: "model", label: "Semantic model", type: "SemanticModel", name: `${id}_model` },
        { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
        { kind: "pipeline", label: "Pipeline", type: "DataPipeline", name: `${id}_pipeline` },
    ];
}

export const demos: Demo[] = [
    // ---------------- Healthcare showcase ----------------
    {
        slug: "cms-lakehouse",
        workspace: "CMS Medicare Part D Demo",
        title: "CMS Part D Lakehouse",
        pitch: "Direct Lake over 304 million real Medicare Part D rows, with no import and no copy.",
        status: "ready",
        statusNote: "304,308,167 rows, 2013–2024. Model, report, cms_lh_data_agent and cms_sm_data_agent all validated.",
        talkingPoints: [
            "Direct Lake reads Delta tables in OneLake directly: 304M real rows, no import, no copy.",
            "Medallion architecture: CSV download, then a Delta table, then a Gold star schema built by notebooks and a pipeline.",
            "Data Agents answer natural-language questions over the lakehouse and the semantic model.",
            "Copilot builds a report page from a single prompt.",
            "On F16 the fact table falls back to DirectQuery; scale to F64 before a big demo.",
        ],
        questions: [
            { target: "CMS Data Agent", text: "Show the top 10 quinolone drugs prescribed by internists in Florida in 2023" },
            { target: "CMS Data Agent", text: "What are the top 5 states by total drug costs for 2020?" },
            { target: "Copilot (report)", text: "Create a page showing total drug cost by state and year, with a slicer for prescriber type" },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", name: "cms_report", primary: true },
            { kind: "agent", label: "Lakehouse Data Agent", type: "DataAgent", name: "cms_lh_data_agent", primary: true },
            { kind: "agent", label: "Model Data Agent", type: "DataAgent", name: "cms_sm_data_agent" },
            { kind: "model", label: "Semantic model", type: "SemanticModel", name: "cms_semantic_model" },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse", name: "cms_lakehouse" },
            { kind: "pipeline", label: "Pipeline", type: "DataPipeline", name: "cms_pipeline" },
            { kind: "notebook", label: "Star schema notebook", type: "Notebook", name: "03-CreateCMSStarSchemaTables" },
        ],
        tags: ["Healthcare", "Direct Lake", "Data Agents", "Copilot", "Lakehouse", "Power BI"],
    },
    {
        slug: "cms-warehouse",
        workspace: "CMS Medicare Part D Demo - Warehouse Gold",
        title: "CMS Part D Warehouse Gold",
        pitch: "The same CMS data with a T-SQL Gold layer for SQL-first teams.",
        status: "ready",
        statusNote: "Star schema built by stored procedures. Model, report, cms_wh_data_agent and cms_sm_data_agent validated.",
        talkingPoints: [
            "Same 304M-row CMS data, with the Gold star schema built in the Warehouse by T-SQL stored procedures.",
            "SQL-first teams keep their skills: pipelines orchestrate stored procedures, not Spark.",
            "A Data Agent over the Warehouse answers questions in natural language and shows the SQL it ran.",
            "Lakehouse and Warehouse share OneLake: one copy of the data, two engines.",
        ],
        questions: [
            { target: "Warehouse Data Agent", text: "What are the top 5 states by total drug costs for 2020?" },
            { target: "Warehouse Data Agent", text: "Show the top 10 quinolone drugs prescribed by internists in Florida in 2023" },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", name: "cms_report", primary: true },
            { kind: "agent", label: "Warehouse Data Agent", type: "DataAgent", name: "cms_wh_data_agent", primary: true },
            { kind: "agent", label: "Model Data Agent", type: "DataAgent", name: "cms_sm_data_agent" },
            { kind: "warehouse", label: "Warehouse", type: "Warehouse", name: "cms_warehouse" },
            { kind: "model", label: "Semantic model", type: "SemanticModel", name: "cms_semantic_model" },
            { kind: "pipeline", label: "Star schema pipeline", type: "DataPipeline", name: "Populate_WH_Star_Schema" },
        ],
        tags: ["Healthcare", "Warehouse", "T-SQL", "Data Agents", "Power BI"],
    },
    {
        slug: "fda-adverse-events",
        workspace: "FDA Drug Adverse Events Demo",
        title: "FDA Adverse Events",
        pitch: "400 GB of nested openFDA JSON flattened by Spark into an analytics-ready model.",
        status: "ready",
        statusNote: "Silver: 21.1M events, 78.4M drugs, 63.2M reactions. fda_warehouse Gold and fda_adverse_events_model validated.",
        talkingPoints: [
            "Spark flattens about 400 GB of deeply nested openFDA JSON into clean Silver tables.",
            "Silver holds 21.1M adverse events, 78.4M drug records and 63.2M reactions.",
            "Gold lives in fda_warehouse and feeds the fda_adverse_events_model semantic model.",
            "Pipelines orchestrate download, flatten and load end to end.",
        ],
        questions: [{ target: "Copilot / Q&A", text: "How many fatigue vs insomnia reports by year?" }],
        buttons: [
            { kind: "model", label: "Semantic model", type: "SemanticModel", name: "fda_adverse_events_model", primary: true },
            { kind: "warehouse", label: "Warehouse (Gold)", type: "Warehouse", name: "fda_warehouse", primary: true },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse", name: "fda_drugadverse_events_lh" },
            { kind: "notebook", label: "Flatten notebook", type: "Notebook", name: "02-FDA-DrugEvent-CreateSilverTables" },
            { kind: "pipeline", label: "Silver pipeline", type: "DataPipeline", name: "fda_ds_silver_pipeline" },
        ],
        tags: ["Healthcare", "Spark", "JSON", "Warehouse", "Lakehouse"],
    },
    {
        slug: "cms-ontology",
        workspace: "CMS Medicare Part D Demo",
        title: "CMS Ontology",
        pitch: "Business vocabulary as a governed virtual layer over the CMS data.",
        status: "ready",
        statusNote:
            "Use the Ontology agent button on the ribbon in cms_partd_ontology. Florida 2024 top drugs: Eliquis, Ozempic, Jardiance, Mounjaro, Xarelto.",
        talkingPoints: [
            "The ontology defines business entities (prescribers, drugs, geographies) once, as a governed virtual layer.",
            "No data is copied: the ontology maps onto the existing lakehouse tables.",
            "Open the Ontology agent from the ribbon in cms_partd_ontology and ask questions in business terms.",
            "Florida 2024 top drugs answer: Eliquis, Ozempic, Jardiance, Mounjaro, Xarelto.",
        ],
        questions: [
            { target: "Ontology agent", text: "Which specialties have the highest cost per claim?" },
            { target: "Ontology agent", text: "What were the top 5 drugs by total drug cost in Florida in 2024?" },
        ],
        buttons: [
            { kind: "ontology", label: "Ontology", type: "Ontology", name: "cms_partd_ontology", primary: true },
            { kind: "agent", label: "Model Data Agent", type: "DataAgent", name: "cms_sm_data_agent" },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse", name: "cms_lakehouse" },
            { kind: "eventhouse", label: "Graph eventhouse", type: "Eventhouse" },
        ],
        tags: ["Healthcare", "Ontology", "Fabric IQ", "AI"],
    },
    {
        slug: "prescriber-explorer",
        workspace: "CMS Part D - Fabric App",
        title: "Prescriber Explorer (Fabric App)",
        pitch: "A custom React web app over the 304M-row model, built and hosted in Fabric with the Rayfin SDK.",
        status: "ready",
        statusNote: "Validated live: KPIs, top states, drug search and trend, and a per-user watchlist.",
        talkingPoints: [
            "From model to app quickly: a custom web app over a 304M-row Direct Lake model, with no API layer, app registration or secrets.",
            "Governance carries through: Fabric SSO with delegated identity, so every query runs as the viewer and model permissions and RLS apply.",
            "Fabric data next to app-owned data: the watchlist lives in the app's own Fabric SQL database with a per-user row policy.",
            "It's an ordinary Fabric item: lives in a workspace, runs on capacity, shared via item permissions, redeployed with one command.",
        ],
        buttons: [
            { kind: "app", label: "Open app", app: "prescriber-explorer", optional: true, primary: true },
            { kind: "app", label: "App item", type: "AppBackend", name: "CMS Prescriber Explorer", optional: true },
            { kind: "model", label: "Source semantic model", workspace: "CMS Medicare Part D Demo", type: "SemanticModel", name: "cms_semantic_model" },
        ],
        tags: ["Healthcare", "Fabric Apps", "Rayfin", "Web app"],
    },

    // ---------------- Real-Time Intelligence ----------------
    {
        slug: "banking-loan-fraud",
        workspace: "JS - Real-Time Banking Loan Fraud Detection",
        title: "Banking Loan Fraud",
        pitch: "Spot fraudulent loan applications as they stream in.",
        status: "start",
        statusNote: EMULATOR_NOTE,
        talkingPoints: [
            "Loan applications stream through Eventstream into an Eventhouse in seconds.",
            "KQL dashboards surface fraud patterns live, with no batch window.",
            "The same Eventhouse supports ad-hoc KQL for investigators.",
        ],
        buttons: rtiStarter("BankingLoanFraudDashboard", "BankingLoanFraudEmulator"),
        tags: ["Real-Time Intelligence", "Streaming", "Financial services", "KQL"],
    },
    {
        slug: "healthcare-billing",
        workspace: "JS - Real-Time Healthcare Billing System",
        title: "Healthcare Billing",
        pitch: "Real-time anomaly detection on patient billing events.",
        status: "start",
        statusNote: EMULATOR_NOTE,
        talkingPoints: [
            "Billing events stream into an Eventhouse as they happen.",
            "Live KQL dashboards flag anomalies before they become disputes.",
            "A natural healthcare follow-on to the CMS showcase.",
        ],
        buttons: rtiStarter("HealthcareBillingReport", "HealthcareBillingDataEmulator"),
        tags: ["Real-Time Intelligence", "Streaming", "Healthcare", "KQL"],
    },
    {
        slug: "retail-sales",
        workspace: "JS - Real-Time Retail Sales Monitoring",
        title: "Retail Sales",
        pitch: "Watch sales from many stores land on a live dashboard.",
        status: "start",
        statusNote: EMULATOR_NOTE,
        talkingPoints: [
            "Streaming sales from multiple stores flow into an Eventhouse.",
            "KQL dashboards refresh in near real time for instant business insight.",
            "A quick, visual introduction to Real-Time Intelligence.",
        ],
        buttons: rtiStarter("RetailSalesDashboard", "RetailSalesEmulator"),
        tags: ["Real-Time Intelligence", "Streaming", "Retail", "KQL"],
    },
    {
        slug: "telecom-cdr",
        workspace: "JS - Real-Time Telecom Call Data Records",
        title: "Telecom CDR",
        pitch: "Call data records analysed live as the network produces them.",
        status: "start",
        statusNote: EMULATOR_NOTE,
        talkingPoints: [
            "Call data records stream through Eventstream into a KQL database.",
            "Dashboards show call volume, drops and patterns as they happen.",
            "KQL handles high-volume time-series telemetry natively.",
        ],
        buttons: rtiStarter("TelecomCallDataRecordsDashboard", "TelecomCallDataRecordsEmulator"),
        tags: ["Real-Time Intelligence", "Streaming", "Telecom", "KQL"],
    },
    {
        slug: "grid-intelligence",
        workspace: "JS - Real-Time Grid Intelligence",
        title: "Grid Intelligence",
        pitch: "Smart-meter, weather and crew telematics fused to manage grid outages.",
        status: "ready",
        statusLabel: "Ready — start streams at demo time",
        statusNote:
            "About 10 minutes before demoing run `python lane_demo_streams.py start grid` from temp/demo-deploy-prior-art (3 Spark simulators, 3–6 min startup each), and `stop grid` afterwards. Dashboards use a 60-minute window.",
        stats: "18 substations, 106 feeders, 5,244 transformers, 12,337 meters; 2.93M telemetry rows in the test run.",
        talkingPoints: [
            "Advanced Metering Infrastructure data fused with weather and repair-crew telematics.",
            "Live KQL dashboards for meter status and vehicle tracking.",
            "Activator raises alerts; a Data Agent answers questions about meters.",
        ],
        questions: [
            { target: "MeterDataAgent", text: "How many meters by customer type?", answer: "residential 9,224 / commercial 2,470 / industrial 643" },
            { target: "MeterDataAgent", text: "Average voltage by substation in the last 15 minutes?", answer: "18 substations, e.g. SUB_001 ≈ 300.4 V" },
            { target: "MeterDataAgent", text: "Closest repair vehicle to XFMR_0441?", answer: "Truck46222 at 5.22 mi" },
        ],
        buttons: [
            { kind: "kqlDashboard", label: "Meter status", type: "KQLDashboard", name: "MeterStatusSummary", primary: true },
            { kind: "kqlDashboard", label: "Vehicle tracking", type: "KQLDashboard", name: "VehicleTracking", primary: true },
            { kind: "map", label: "Service area map", type: "Map", name: "ServiceAreaMap" },
            { kind: "report", label: "Meter report", type: "Report", name: "MeterExploration" },
            { kind: "agent", label: "Data Agent", type: "DataAgent", name: "MeterDataAgent", primary: true },
            { kind: "activator", label: "Activator", type: "Reflex", name: "MeterActivator" },
        ],
        tags: ["Real-Time Intelligence", "Energy", "Utilities", "Data Agents", "Activator"],
    },
    {
        slug: "real-time-manufacturing",
        workspace: "JS - Real-Time Manufacturing",
        title: "Real-Time Manufacturing",
        pitch: "IoT and test-bench telemetry joined with SAP master data, plus an AI agent.",
        status: "ready",
        statusLabel: "Ready — start simulator at demo time",
        statusNote:
            "Run SimulateMachineData_Bounded first (set RUN_SECONDS, e.g. 7200; it stops itself; the job shows Failed after the loop ends, which is harmless). Do NOT re-run PostDeploymentNotebook or OrchestrationPipeline (duplicates history).",
        tip: "Ask fully scoped questions: give the time period.",
        talkingPoints: [
            "IoT sensors and quality test benches stream into an Eventhouse.",
            "Joined with SAP ERP master data for context.",
            "Ask the TalkToManufacturingData agent questions; drill into history in Power BI.",
        ],
        questions: [
            { target: "TalkToManufacturingData", text: "Which machine has the lowest OEE across all history?", answer: "Compressor Motor, Shanghai Industrial, 56.1%" },
            { target: "TalkToManufacturingData", text: "Average OEE by site across all history", answer: "Shanghai 56.3 … Berlin 74.0" },
            { target: "TalkToManufacturingData", text: "Average temperature per machine", answer: "About 40 °C" },
        ],
        buttons: [
            { kind: "notebook", label: "Start simulator", type: "Notebook", name: "SimulateMachineData_Bounded", primary: true },
            { kind: "kqlDashboard", label: "Real-time dashboard", type: "KQLDashboard", name: "RealtimeDashboard", primary: true },
            { kind: "report", label: "Operations report", type: "Report", name: "ManufacturingOperationsReport", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", name: "TalkToManufacturingData", primary: true },
        ],
        tags: ["Real-Time Intelligence", "Manufacturing", "IoT", "Data Agents"],
    },
    {
        slug: "fabcon-rti-workshop",
        workspace: "JS - Fabcon RTI Workshop",
        title: "Fabcon RTI Workshop",
        pitch: "A complete hands-on build of a streaming analytics platform.",
        status: "tutorial",
        statusNote: "Hands-on workshop (about 6 hours). Follow the guide.",
        talkingPoints: [
            "End-to-end: Eventstreams, Eventhouse, KQL, real-time dashboards and Activator.",
            "Good for enablement sessions rather than a short demo.",
            "Ends with alerts that trigger a notebook.",
        ],
        buttons: [
            { kind: "guide", label: "Workshop guide", href: "http://aka.ms/fabconrtiworkshop", primary: true },
            { kind: "kqlDashboard", label: "KQL dashboard", type: "KQLDashboard", name: "RTD_YCDashboard" },
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse" },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse" },
        ],
        tags: ["Real-Time Intelligence", "Workshop", "Activator", "KQL"],
    },

    // ---------------- AI & Data Science ----------------
    {
        slug: "data-agents",
        workspace: "JS - Getting Started with Data Agents",
        title: "Data Agents",
        pitch: "Build, govern and evaluate a multi-source Data Agent.",
        status: "ready",
        statusNote:
            "Avoid cross-source 'line with most downtime + reasons': the model's data ends 2026-08-08 while OpsRefData runs to today, which mismatches periods (that's Lab 2's evaluation point).",
        talkingPoints: [
            "AI-ready semantic models: compare ManufacturingOps with ManufacturingOpsAIReady.",
            "MfgOps_DA_AIReady_SAP answers from the AI-ready model; the MultiSource agent adds the OpsRefData lakehouse.",
            "Evaluate quality with fixed evaluation sets, a calibrated LLM judge and MLflow tracking.",
            "Show why scoping matters: cross-source questions can mix mismatched periods.",
        ],
        questions: [
            { target: "MfgOps Data Agent", text: "What is the scrap rate for the latest 30 days?", answer: "2.36%" },
            { target: "MfgOps Data Agent", text: "Which product has the highest sales?", answer: "HelioGen 3000 Steam Turbine" },
            { target: "MfgOps Data Agent", text: "Top downtime reasons for Assembly across all history", answer: "Equipment Failure first" },
        ],
        buttons: [
            { kind: "agent", label: "AI-ready SAP agent", type: "DataAgent", name: "MfgOps_DA_AIReady_SAP", primary: true },
            { kind: "agent", label: "Multi-source agent", type: "DataAgent", name: "MfgOps_DA_AIReady_SAP_MultiSource", primary: true },
            { kind: "report", label: "AI-ready report", type: "Report", name: "ManufacturingOpsAIReady" },
            { kind: "model", label: "AI-ready model", type: "SemanticModel", name: "ManufacturingOpsAIReady" },
            { kind: "lakehouse", label: "OpsRefData lakehouse", type: "Lakehouse", name: "OpsRefData" },
        ],
        tags: ["AI", "Data Agents", "MLflow", "Semantic model"],
    },
    {
        slug: "multivariate-anomaly-detection",
        workspace: "JS - Multivariate Anomaly Detection",
        title: "Multivariate Anomaly Detection",
        pitch: "Catch subtle equipment anomalies across many correlated sensors.",
        status: "ready",
        statusLabel: "Ready — start simulator at demo time",
        statusNote:
            "Run `python lane_demo_streams.py start mvad` at least 12–15 minutes before showing anomalies (about 360 batches plus scoring). Detection pauses streaming for 1–2 min each cycle. No Data Agent in this jumpstart.",
        stats: "1.75M SCADA rows, 164 assets, 50 tags; MVAD models trained for 8K2 and MBZ; 3,148 anomaly rows.",
        talkingPoints: [
            "An ML model trained in Fabric, scored inside Eventhouse with the KQL Python plugin, with Activator alerts.",
            "SCADA telemetry streams into an Eventhouse.",
            "Multivariate models detect anomalies that single-sensor thresholds miss.",
            "Power BI supports root-cause analysis on the detected anomalies.",
        ],
        buttons: [
            { kind: "kqlDashboard", label: "Anomaly dashboard", type: "KQLDashboard", name: "ScadaTelemetryAnomalies", primary: true },
            { kind: "map", label: "Asset status map", type: "Map", name: "AssetStatus" },
            { kind: "report", label: "Analysis report", type: "Report", name: "TimeSeriesMultivariateAnomalyAnalysis", primary: true },
            { kind: "activator", label: "Activator", type: "Reflex", name: "MultivariateAnomalyActivator" },
            { kind: "ml", label: "MLflow experiment (8K2)", type: "MLExperiment", name: "MVAD_Compressor_8K2" },
            { kind: "ml", label: "ML model (8K2)", type: "MLModel", name: "mvad_compressor_model_8K2" },
            { kind: "ml", label: "MLflow experiment (MBZ)", type: "MLExperiment", name: "MVAD_Compressor_MBZ" },
            { kind: "ml", label: "ML model (MBZ)", type: "MLModel", name: "mvad_compressor_model_MBZ" },
        ],
        tags: ["AI", "Data Science", "Anomaly detection", "Real-Time Intelligence", "Manufacturing"],
    },
    {
        slug: "payer-provider-healthcare",
        workspace: "JS - Payer/Provider Healthcare",
        title: "Payer/Provider Healthcare",
        pitch: "End-to-end payer/provider analytics with fraud, care-gap and high-cost scoring.",
        status: "ready",
        statusLabel: "Ready — start RTI at demo time",
        statusNote:
            "About 10 minutes before demoing, run NB_RTI_Event_Simulator_spark_only (the RTI dashboard shows the last 1h). Optionally run the 3 _spark_only scorers, at most 2 at once. Don't use PL_Healthcare_RTI on a busy capacity. The original Healthcare_Launcher still 403s here; don't run it.",
        stats: "10K patients, 100K encounters, 100K claims, 239K prescriptions; the graph has 2.38M edges.",
        talkingPoints: [
            "Bronze, Silver and Gold lakehouses on synthetic payer and provider data.",
            "Scores for fraud, care gaps and high-cost members.",
            "The HealthcareHLSAgent answers questions over the curated model; an ontology adds business vocabulary.",
            "A live RTI dashboard streams events for the last hour.",
        ],
        questions: [
            { target: "HealthcareHLSAgent", text: "Overall claim denial rate by payer?", answer: "15.9% overall" },
            { target: "HealthcareHLSAgent", text: "Encounters per readmission risk category?", answer: "High 1,848 / Medium 53,144 / Low 45,008" },
            { target: "HealthcareHLSAgent", text: "Top 5 patients by total billed?", answer: "David Gonzalez first, $1.25M" },
        ],
        buttons: [
            { kind: "report", label: "Analytics report", type: "Report", name: "HealthcareAnalyticsDashboard", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", name: "HealthcareHLSAgent", primary: true },
            { kind: "kqlDashboard", label: "RTI dashboard", type: "KQLDashboard", name: "Healthcare RTI Dashboard", primary: true },
            { kind: "ontology", label: "Ontology", type: "Ontology", name: "Healthcare_Demo_Ontology_HLS" },
            { kind: "model", label: "Semantic model", type: "SemanticModel", name: "HealthcareDemoHLS" },
            { kind: "notebook", label: "Start RTI simulator", type: "Notebook", name: "NB_RTI_Event_Simulator_spark_only" },
        ],
        tags: ["AI", "Healthcare", "Data Agents", "Data Science"],
    },

    // ---------------- Data Engineering & Spark ----------------
    {
        slug: "analytics-roadshow-lab",
        workspace: "JS - Analytics Roadshow Lab",
        title: "Analytics Roadshow Lab",
        pitch: "Fabric Spark and Data Warehouse on streaming sales and shipment data.",
        status: "tutorial",
        statusNote: "Hands-on tutorial (about 3 hours).",
        talkingPoints: [
            "Data engineering, warehousing, modeling and streaming in one lab.",
            "Spark and the Warehouse working on the same OneLake data.",
            "Good for technical deep dives with data engineers.",
        ],
        buttons: [
            { kind: "notebook", label: "Start notebook", entryPoint: true, primary: true },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse" },
            { kind: "warehouse", label: "Warehouse", type: "Warehouse" },
        ],
        tags: ["Data Engineering", "Spark", "Warehouse", "Streaming"],
    },
    {
        slug: "materialized-lake-views",
        workspace: "JS - Getting Started with Materialized Lake Views",
        title: "Materialized Lake Views",
        pitch: "A bronze-to-gold medallion declared as views that refresh themselves.",
        status: "ready",
        statusNote: "Setup notebook ran successfully.",
        talkingPoints: [
            "Declare medallion layers as materialized lake views instead of hand-written jobs.",
            "Automatic refresh and built-in lineage.",
            "Far less pipeline code to maintain.",
        ],
        buttons: [
            { kind: "notebook", label: "Notebook", entryPoint: true, primary: true },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse", name: "mlv_lakehouse", primary: true },
        ],
        tags: ["Data Engineering", "Spark", "Medallion", "Lineage"],
    },
    {
        slug: "spark-performance-engineering",
        workspace: "JS - Spark Performance Engineering",
        title: "Spark Performance Engineering",
        pitch: "Measure and fix Spark code, tables and execution, step by step.",
        status: "tutorial",
        statusNote: "Hands-on tutorial (about 90 minutes).",
        talkingPoints: [
            "Benchmark-driven: optimize code, then tables, then execution.",
            "Python and SQL variants of every step.",
            "Side-by-side optimized and unoptimized Spark job definitions.",
        ],
        buttons: [
            { kind: "notebook", label: "Getting started", entryPoint: true, primary: true },
            { kind: "notebook", label: "Optimizing tables", type: "Notebook", name: "02_optimizing-tables" },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse", name: "toy_bricks" },
        ],
        tags: ["Data Engineering", "Spark", "Performance"],
    },
    {
        slug: "stateful-streaming-lakehouse",
        workspace: "JS - Stateful Streaming Lakehouse",
        title: "Stateful Streaming Lakehouse",
        pitch: "Spark Structured Streaming from Eventstream into a lakehouse.",
        status: "tutorial",
        statusNote: "Hands-on tutorial.",
        talkingPoints: [
            "Shipment scan events flow from Eventstream into Spark.",
            "Stateful streaming builds bronze, silver and gold zones continuously.",
            "Runs as a Spark job definition for production.",
        ],
        buttons: [
            { kind: "notebook", label: "Explore streaming", entryPoint: true, primary: true },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse" },
        ],
        tags: ["Data Engineering", "Spark", "Streaming"],
    },
    {
        slug: "stateful-streaming-rocksdb",
        workspace: "JS - Spark Stateful Streaming with RocksDB",
        title: "Stateful Streaming with RocksDB",
        pitch: "Large streaming state on RocksDB, fed by Eventstream heartbeats.",
        status: "tutorial",
        statusNote: "Hands-on tutorial.",
        talkingPoints: [
            "RocksDB state store for large, stateful streaming aggregations.",
            "Producer and consumer Eventstreams generate heartbeat traffic.",
            "Results land in a lakehouse for analysis.",
        ],
        buttons: [
            { kind: "notebook", label: "Heartbeat notebook", entryPoint: true, primary: true },
            { kind: "lakehouse", label: "Lakehouse", type: "Lakehouse" },
        ],
        tags: ["Data Engineering", "Spark", "Streaming", "RocksDB"],
    },
    {
        slug: "spark-monitoring",
        workspace: "JS - Spark Monitoring and Optimization",
        title: "Spark Monitoring & Optimization",
        pitch: "Spark job telemetry in Real-Time Intelligence, with an AI advisor.",
        status: "ready",
        statusNote:
            "Set the dashboard time range to ≥ 6h (runs were about 03:30–04:10 UTC 2026-12-01). For richer data run the Vasa Spark Simulator Pipeline (~60 min of capacity), then the Spark Recommender Pipeline.",
        talkingPoints: [
            "Spark job metrics stream into an Eventhouse.",
            "A live KQL dashboard for job performance.",
            "The Fabric Spark Advisor agent suggests optimizations.",
        ],
        questions: [{ target: "Fabric Spark Advisor", text: "How many distinct Spark applications have been monitored?", answer: "5" }],
        buttons: [
            { kind: "kqlDashboard", label: "Spark dashboard", type: "KQLDashboard", name: "Spark Monitoring Dashboard", primary: true },
            { kind: "agent", label: "Spark Advisor agent", type: "DataAgent", name: "Fabric Spark Advisor", primary: true },
            { kind: "pipeline", label: "Recommender pipeline", type: "DataPipeline", name: "Spark Recommender Pipeline" },
        ],
        tags: ["Data Engineering", "Spark", "Monitoring", "Real-Time Intelligence", "Data Agents"],
    },

    // ---------------- Platform Monitoring & FinOps ----------------
    {
        slug: "fpm-activity-events",
        workspace: "JS - Fabric Platform Monitoring - Activity Events",
        title: "Platform Monitoring: Activity Events",
        pitch: "Tenant activity events in an Eventhouse with a KQL dashboard.",
        status: "config",
        statusNote: FPM_NOTE,
        talkingPoints: [
            "Platform activity events land in an Eventhouse for near real-time analysis.",
            "A scheduled pipeline keeps pulling new events.",
            "A KQL dashboard shows who is doing what across the tenant.",
        ],
        buttons: [
            { kind: "kqlDashboard", label: "KQL dashboard", type: "KQLDashboard", name: "Platform Activities", primary: true },
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse" },
            { kind: "notebook", label: "Setup notebook", entryPoint: true },
        ],
        tags: ["Monitoring", "Governance", "Real-Time Intelligence"],
    },
    {
        slug: "fpm-capacity-events",
        workspace: "JS - Fabric Platform Monitoring - Capacity Events",
        title: "Platform Monitoring: Capacity Events",
        pitch: "Live capacity utilization from Capacity Events.",
        status: "config",
        statusNote: "Needs a capacity admin to add each capacity as a Capacity overview events source on the CapacityEvents eventstream.",
        talkingPoints: [
            "Capacity telemetry streams through Eventstream into an Eventhouse.",
            "Live dashboards show CU consumption trends.",
            "Lets admins act before throttling hits users.",
        ],
        buttons: [
            { kind: "kqlDashboard", label: "Capacity dashboard", type: "KQLDashboard", name: "Capacity Monitoring", primary: true },
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse" },
            { kind: "notebook", label: "Setup notebook", entryPoint: true },
        ],
        tags: ["Monitoring", "FinOps", "Capacity", "Real-Time Intelligence"],
    },
    {
        slug: "fpm-fabric-inventory",
        workspace: "JS - Fabric Platform Monitoring - Fabric Inventory",
        title: "Platform Monitoring: Fabric Inventory",
        pitch: "A full catalog of every item in the tenant.",
        status: "config",
        statusNote: `${FPM_NOTE} The install also stops before the "Platform Monitoring" KQL dashboard and the three refresh pipelines; the setup guide's repair script publishes them.`,
        talkingPoints: [
            "Notebooks pull the tenant inventory from the Fabric Admin REST API.",
            "Stored in an Eventhouse-backed KQL database for flexible querying.",
            "The Platform Monitoring KQL dashboard summarizes workspaces, items, refreshes and tenant settings.",
        ],
        buttons: [
            { kind: "kqlDashboard", label: "Platform Monitoring dashboard", type: "KQLDashboard", name: "Platform Monitoring", primary: true, optional: true },
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse", primary: true },
            { kind: "notebook", label: "Setup notebook", entryPoint: true },
        ],
        tags: ["Monitoring", "Governance", "Inventory"],
    },
    {
        slug: "fpm-gateway-monitoring",
        workspace: "JS - Fabric Platform Monitoring - Gateway Monitoring",
        title: "Platform Monitoring: Gateway Monitoring",
        pitch: "On-premises data gateway health and performance.",
        status: "config",
        statusNote: "Needs a service principal that is Admin on each gateway, plus the PowerShell monitoring agent and a config file on every gateway host.",
        talkingPoints: [
            "Gateway logs ingested into Fabric in near real time.",
            "Track query execution, health and resource use.",
            "A Power BI report for gateway admins.",
        ],
        buttons: [
            { kind: "report", label: "Gateway report", type: "Report", name: "Gateway Monitoring", primary: true },
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse" },
            { kind: "notebook", label: "Setup notebook", entryPoint: true },
        ],
        tags: ["Monitoring", "Gateway", "Power BI"],
    },
    {
        slug: "fpm-workspace-item-events",
        workspace: "JS - Fabric Platform Monitoring - Workspace Item Events",
        title: "Platform Monitoring: Workspace Item Events",
        pitch: "Item-level events from workspaces, streamed live.",
        status: "config",
        statusNote: "Needs a tenant admin to activate the eventstream's tenant-wide workspace item events source.",
        talkingPoints: [
            "Item create, update and delete events stream through Eventstream.",
            "Stored in an Eventhouse for real-time analysis.",
            "Useful for change tracking and governance.",
        ],
        buttons: [
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse", primary: true },
            { kind: "guide", label: "Guide", href: "https://aka.ms/fabric-platform-monitoring" },
        ],
        tags: ["Monitoring", "Governance", "Real-Time Intelligence"],
    },
    {
        slug: "fabric-cost-analysis",
        workspace: "JS - Fabric Cost Analysis",
        title: "Fabric Cost Analysis",
        pitch: "FinOps for Fabric: understand and attribute capacity cost.",
        status: "config",
        statusNote:
            "Deployed (14 notebooks, FCA_Core_SM, FCA_Core_Report, 3 pipelines; reference tables loaded). Needs a Cost Management FOCUS export to ADLS Gen2 plus a focuscost shortcut in the FCA lakehouse, then run 'Load FCA E2E' and refresh.",
        talkingPoints: [
            "Deploys a cost-analysis solution from a single notebook.",
            "Attributes Fabric spend across capacities and workspaces using FOCUS cost exports.",
            "Pairs with Capacity Events for a full FinOps story.",
        ],
        buttons: [
            { kind: "report", label: "FCA report", type: "Report", name: "FCA_Core_Report", primary: true },
            { kind: "model", label: "FCA model", type: "SemanticModel", name: "FCA_Core_SM" },
            { kind: "lakehouse", label: "FCA lakehouse", type: "Lakehouse", name: "FCA" },
            { kind: "pipeline", label: "Load FCA E2E", type: "DataPipeline", name: "Load FCA E2E" },
            { kind: "notebook", label: "Deploy notebook", entryPoint: true },
        ],
        tags: ["FinOps", "Cost", "Monitoring"],
    },
    // ---------------- Repo Use Cases ----------------
    {
        slug: "uc-agricultural-analytics",
        workspace: "UC - Agricultural Analytics",
        title: "Agricultural Analytics",
        pitch: "USDA crop production and yield, state agriculture profile and food safety recalls.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_usda_crop_summary, gold_usda_state_agriculture, gold_usda_food_safety_dashboard (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Crop Production, Average Yield, Production Value, Total Recalls.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: USDA crop production and yield, state agriculture profile and food safety recalls.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which commodities have the highest total production at the state level?", answer: "Across all available years, summed at the STATE aggregation level, the highest-production commodities are: 1. Corn — 42,919,261,141.17 2. Soybeans —..." },
            { target: "Data Agent", text: "Which 10 states have the highest production value?", answer: "For 2025, the 10 states with the highest agricultural production value are led by: 1. Mississippi — $28.90B 2. Oklahoma — $26.47B 3. Nebraska —..." },
            { target: "Data Agent", text: "How many food recalls were there by recall class?", answer: "Across all available years: - Class I: 239 recalls - Class II: 164 recalls - Class III: 39 recalls Class I had the most recalls, while Class III had..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/agricultural-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-antitrust-analytics",
        workspace: "UC - Antitrust Analytics",
        title: "Antitrust Analytics",
        pitch: "Merger review, market concentration (HHI), civil and criminal antitrust enforcement.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_doj_antitrust_metrics (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Antitrust Cases, Merger Reviews, Challenged or Blocked Mergers, Total Penalties.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Merger review, market concentration (HHI), civil and criminal antitrust enforcement.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which industries have the most antitrust cases?", answer: "Across the 4 available fiscal years, the industries with the most antitrust cases were: 1. Information/Media/Telecommunications — 127 cases 2...." },
            { target: "Data Agent", text: "Which industries have the highest post-merger market concentration?", answer: "Across fiscal years 2023–2026, the industries with the highest average post-merger HHI were: 1. Transportation and Warehousing — 3,495.26 2...." },
            { target: "Data Agent", text: "What are the total antitrust penalties by industry?", answer: "Total antitrust penalties across all fiscal years, ranked by industry: - Information/Media/Telecommunications: $865.53M - Manufacturing –..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/antitrust-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-casino",
        workspace: "UC - Casino Floor Analytics",
        title: "Casino Floor Analytics",
        pitch: "Slot floor performance, financial flows, compliance filings, table games, player 360 and security for a casino.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: dim_date, dim_machine, gold_slot_performance, gold_player_360, gold_compliance_reporting, gold_table_analytics, gold_financial_summary (built by 18 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 5 DAX measures, including Total Coin In, Net Win, Hold %, CTR Filed.", "The published Data Agent is grounded on those gold tables with 8 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Slot floor performance, financial flows, compliance filings, table games, player 360 and security for a casino.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "What is the total net win by zone?", answer: "Total net win across all available dates, by zone: - High Limit: $107,486,547.19 - West: $97,970,140.39 - East: $93,990,822.84 - South..." },
            { target: "Data Agent", text: "Which 10 machines had the highest coin in?", answer: "Across all available reporting dates, the highest coin-in machine was SLOT-0208 at $35,800,736.07. The next highest were: 1. SLOT-0485 —..." },
            { target: "Data Agent", text: "How many jackpots were paid and for how much?", answer: "Across November 17–December 17, 2026, 3,978 jackpots were paid, totaling $195,579,850.00." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-commercial-healthcare-operations",
        workspace: "UC - Commercial Healthcare Operations",
        title: "Commercial Healthcare Operations",
        pitch: "Hospital admissions KPIs, length of stay, readmission risk and case mix from synthetic encounters.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_healthcare_kpis, gold_healthcare_readmission_risk (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Encounters, Avg Length of Stay, Readmission Rate, High Risk Encounters.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Hospital admissions KPIs, length of stay, readmission risk and case mix from synthetic encounters.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which 10 DRGs have the most encounters and what is their average length of stay?", answer: "Top 10 DRGs by encounters in the available data: 1. DRG 194 — 228 encounters; average LOS 5.33 days 2. DRG 641 — 220; 4.73 days 3. DRG 190 — 216..." },
            { target: "Data Agent", text: "How many readmissions and what readmission rate does each payer have?", answer: "Across all available admission dates: - Commercial: 237 readmissions; 15.59% readmission rate - Medicaid: 142; 15.06% - Medicare: 269; 14.88%..." },
            { target: "Data Agent", text: "How many encounters are in each readmission risk tier?", answer: "Encounter counts by readmission risk tier: - LOW: 3,075 encounters - MEDIUM: 1,678 encounters - HIGH: 247 encounters LOW is the largest tier and HIGH..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/commercial-healthcare-operations/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-energy-grid-analytics",
        workspace: "UC - Energy Grid Analytics",
        title: "Energy Grid Analytics",
        pitch: "Smart meter load, IEEE 1366 reliability indices and revenue protection.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_grid_reliability, gold_energy_forecasts, gold_revenue_protection (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total kWh, Peak Demand MW, District Outages, Estimated Revenue Loss.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Smart meter load, IEEE 1366 reliability indices and revenue protection.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "What is the total energy delivered by district?", answer: "Across all available forecast dates, total energy delivered was: - EAST: 10,807.21 kWh - WEST: 7,422.41 kWh - SOUTH: 7,030.07 kWh - NORTH: 6,784.19..." },
            { target: "Data Agent", text: "Which days had the highest peak demand?", answer: "The highest aggregate forecast peak demand was 1.49 MW on December 1, 2026. Next-highest days were: - November 20, 2026: 1.48 MW - November 29, 2026..." },
            { target: "Data Agent", text: "What is the average SAIDI by district?", answer: "Average SAIDI across all available periods (district-level records only) is highest in SOUTH (2.10) and lowest in CENTRAL (1.14): - SOUTH: 2.10..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/energy-grid-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-environmental-compliance-analytics",
        workspace: "UC - Environmental Compliance Analytics",
        title: "Environmental Compliance Analytics",
        pitch: "EPA air quality, toxic release facility risk and drinking water compliance with a state environmental health scorecard.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_epa_air_quality_index, gold_epa_facility_risk, gold_epa_water_compliance, gold_epa_environmental_scorecard (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Avg Daily AQI, AQI Exceedance Days, Total Toxic Releases Lbs, Water Violations.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: EPA air quality, toxic release facility risk and drinking water compliance with a state environmental health scorecard.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which states have the worst average air quality?", answer: "Across all available daily county observations, the states with the worst average air quality (highest average daily AQI) are: 1. Washington (WA)..." },
            { target: "Data Agent", text: "Which facilities have the largest toxic releases?", answer: "The largest reported toxic releases are from Facility 778 (TRI012876638) in NC, in the Primary Metals sector, at 23,461.18 lbs. It is followed by..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/environmental-compliance-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-federal-justice-analytics",
        workspace: "UC - Federal Justice Analytics",
        title: "Federal Justice Analytics",
        pitch: "DOJ crime incidents, federal sentencing patterns and DEA drug enforcement.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_doj_crime_trends, gold_doj_sentencing_analytics, gold_doj_drug_enforcement (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Incidents, Total Arrests, Sentenced Cases, Drug Street Value.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: DOJ crime incidents, federal sentencing patterns and DEA drug enforcement.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which 10 states have the most reported incidents?", answer: "Across all offense categories and reporting years 2023–2026, the 10 states with the most reported incidents are: 1. CA — 590 2. TX — 412 3. NY — 317..." },
            { target: "Data Agent", text: "What is the average clearance rate by offense category?", answer: "Average clearance rates across all available reporting years and states: - Society: 48.94% - Property: 47.39% - Persons: 46.48% Society offenses have..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/federal-justice-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-financial-fraud-detection",
        workspace: "UC - Financial Fraud Detection",
        title: "Financial Fraud Detection",
        pitch: "Card, ACH and wire fraud scoring with AML (CTR and structuring) alerts.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_fraud_scores, gold_aml_alerts, gold_daily_fraud_summary (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Transactions Scored, Total Volume, Confirmed Fraud Loss, AML Alerts.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Card, ACH and wire fraud scoring with AML (CTR and structuring) alerts.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "How many transactions were declined or sent for step-up authentication?", answer: "There were 3,513 transactions requiring intervention: - 1,476 were declined - 2,037 were sent for step-up authentication Period covered: Nov 17, 2026..." },
            { target: "Data Agent", text: "Which channel has the highest average fraud score?", answer: "card_not_present has the highest average fraud score at 0.2459 across all available transactions. This is well above wire (0.0993), ACH (0.0633), and..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/financial-fraud-detection/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-insurance-claims-analytics",
        workspace: "UC - Insurance Claims Analytics",
        title: "Insurance Claims Analytics",
        pitch: "P&C claims loss ratios, claim fraud scoring and closure KPIs.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_insurance_loss_ratios, gold_insurance_fraud_scores, gold_insurance_kpis (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Incurred Losses, Paid Losses, Claim Count, High Risk Claims.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: P&C claims loss ratios, claim fraud scoring and closure KPIs.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "What are the incurred and paid losses by line of business?", answer: "Across accident periods 2024 Q3 through 2026 Q4: - Commercial: incurred losses $342.31M; paid losses $152.17M - Home: incurred losses $200.86M; paid..." },
            { target: "Data Agent", text: "Which 10 claims have the highest fraud score?", answer: "- CLM-0D7364AF-7CD — 90 (commercial, SC; flagged) - CLM-C342FB95-914 — 75 (commercial, NY) - CLM-D1941B0E-179 — 75 (auto, AZ) - CLM-55148F5A-564 — 75..." },
            { target: "Data Agent", text: "What is the claim closure rate by line of business?", answer: "Across all available accident periods, claim closure rates are: - Workers’ comp: 41.7% (320 closed of 768 claims) — highest - Home: 40.4% (496 of..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/insurance-claims-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-manufacturing-predictive-maintenance",
        workspace: "UC - Manufacturing Predictive Maintenance",
        title: "Manufacturing Predictive Maintenance",
        pitch: "Machine sensor health, OEE per shift and maintenance risk scoring.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_manufacturing_oee, gold_maintenance_predictions (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Average OEE, Average Availability, Anomaly Minutes, Machines At Risk.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Machine sensor health, OEE per shift and maintenance risk scoring.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "What is the average OEE by machine type?", answer: "Across the full period: CNC 0.933, Press 0.935, Robot 0.937, Conveyor 0.937 (0–1 scale; OEE = availability × performance × quality)." },
            { target: "Data Agent", text: "Which 10 machines have the highest maintenance risk?", answer: "Here are the 10 machines with the highest maintenance risk in the maintenancepredictions data (all scores on a 0–100 scale): 1. PRE-0044 – press –..." },
            { target: "Data Agent", text: "How many machines fall in each recommended maintenance action?", answer: "For the period covered in the maintenance predictions data: - NORMAL – Continue standard schedule: 151 machines - MONITOR – Increase inspection..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/manufacturing-predictive-maintenance/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-media-audience-analytics",
        workspace: "UC - Media Audience Analytics",
        title: "Media Audience Analytics",
        pitch: "Streaming content performance, viewer engagement segments and user-content affinity for recommendations.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_content_performance, gold_user_segments, gold_content_affinity (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Watch Hours, Total Sessions, Avg Completion, Active Users.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Streaming content performance, viewer engagement segments and user-content affinity for recommendations.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which content is trending right now?", answer: "CTN-00231 is trending most strongly right now, with a trending score of 53.05. It has 22 sessions, 21 unique viewers, 24.40 watch hours, and 84.2%..." },
            { target: "Data Agent", text: "How many users are in each engagement segment?", answer: "Engagement segments (adult users): - Dormant: 1,953 - At risk: 873 - Casual: 246 - Power: 113 Dormant is the largest segment, followed by at-risk." },
            { target: "Data Agent", text: "What is the average watch time by plan tier?", answer: "Average watch time over the last 30 days (adult users): - Free: 0.344 hours - Premium: 0.331 hours - Basic: 0.329 hours Free-tier users had the..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/media-audience-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-natural-resources-analytics",
        workspace: "UC - Natural Resources Analytics",
        title: "Natural Resources Analytics",
        pitch: "DOI seismic risk, USGS streamflow and national park visitation with a combined natural resources dashboard.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_doi_seismic_risk, gold_doi_water_resources, gold_doi_park_performance, gold_doi_natural_resources_dashboard (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Earthquakes, Significant Earthquakes, Avg Streamflow Cfs, Park Visitors.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: DOI seismic risk, USGS streamflow and national park visitation with a combined natural resources dashboard.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which regions had the most significant earthquakes?", answer: "Across 2025–2026, the regions with the most significant earthquakes were: 1. International — 443 significant events 2. West Coast — 291 3. Alaska —..." },
            { target: "Data Agent", text: "Which states have the highest average streamflow?", answer: "Across the available 2025–2026 measurements, the states with the highest average streamflow are: 1. Washington — 398.83 cfs across 77 monitoring..." },
            { target: "Data Agent", text: "Which parks had the most visitors?", answer: "Across all available years (2018–2025), the most-visited parks were: 1. Mistwood Peaks — 34,826,273 visitors 2. Gullhaven — 34,772,053 3. Stonebow —..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/natural-resources-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-pharma-clinical-trials",
        workspace: "UC - Pharma Clinical Trials",
        title: "Pharma Clinical Trials",
        pitch: "Trial enrollment, site performance and adverse-event safety signals from synthetic SDTM-style data.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_pharma_enrollment_study_summary, gold_pharma_enrollment_site_ranking, gold_pharma_safety_signals, gold_pharma_safety_sae_compliance (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Subjects, Dropout Rate, Adverse Events, Serious Adverse Events.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Trial enrollment, site performance and adverse-event safety signals from synthetic SDTM-style data.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which 10 adverse event terms are most common across all studies?", answer: "Across all synthetic studies, the 10 most common adverse event terms are: 1. Fatigue — 122 events 2. Pruritus — 112 3. Hypertension — 110 4. Cough —..." },
            { target: "Data Agent", text: "Which studies have the highest dropout rate?", answer: "The highest dropout-rate studies are: 1. STUDY-0031 — 41.18% (Infectious Disease, Phase II; 7 withdrawn) 2. STUDY-0002 — 37.50% (Respiratory, Phase..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/pharma-clinical-trials/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-retail-demand-forecasting",
        workspace: "UC - Retail Demand Forecasting",
        title: "Retail Demand Forecasting",
        pitch: "SKU x store daily demand features with moving averages and seasonal index, plus loyalty customer RFM and CLV.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_retail_demand, gold_retail_customer_360 (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Revenue, Units Sold, Avg Seasonal Index, Total 12M CLV.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: SKU x store daily demand features with moving averages and seasonal index, plus loyalty customer RFM and CLV.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which categories drive the most revenue?", answer: "Over the period 11/1/2026–12/1/2026, the categories driving the most revenue are: 1. Electronics – 3,094,484.80 2. Home & Garden – 1,042,648.68 3...." },
            { target: "Data Agent", text: "What are the top 10 SKUs by units sold?", answer: "Here are the top 10 SKUs by total units sold, summed over the full period available in the demand data: 1. SKU-000598 – 58 units 2. SKU-001126 – 56..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/retail-demand-forecasting/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-sap-sales-finance-migration",
        workspace: "UC - SAP Sales and Finance Migration",
        title: "SAP Sales and Finance Migration",
        pitch: "SAP ECC-shaped sales and finance tables rebuilt in Fabric: revenue with currency conversion and a GL profit and loss over an account hierarchy, the logic of two HANA calculation views.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest on 2026-12-18; gold P&L reconciles to the BSEG lines at every hierarchy level, and the Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_sap_sales_revenue, gold_sap_gl_pnl, gold_sap_company (built by 3 Bronze, Silver and Gold notebooks and one pipeline from 12 SAP-shaped tables such as VBAK, VBRP, BKPF, BSEG and TCURR).", "gold_sap_sales_revenue converts every billing item to USD at the TCURR rate in force on its billing date, the job of a HANA currency-conversion node. Target currency and rate type are notebook parameters, like calculation-view input parameters.", "gold_sap_gl_pnl rolls GL lines up a three-level account hierarchy with the SHKZG debit/credit sign; every level equals the BSEG total per company code and month.", "Direct Lake semantic model with 12 DAX measures, including Billed Net Target, Currency Effect, Gross Margin and Operating Margin Pct.", "Tutorial 58 walks through the migration: assessment, extraction paths, HANA object mapping, DirectQuery to HANA as an interim pattern, and cutover.", "All data is synthetic, and every company and customer name is invented."],
        questions: [
            { target: "Data Agent", text: "Which material group had the highest billed revenue in USD over the last 12 months, and what share of the total was it?", answer: "ZPUMPS had the highest billed revenue over the latest 12 months, January through December 2026: $54.15M USD of $199.99M, a 27.07% share." },
            { target: "Data Agent", text: "How much did exchange rates add to or take from billed revenue by sales org?", answer: "Across the full history: 1010 $0 (USD), 2010 -$198.7K, 3010 +$173.0K, 4010 -$4.42M, the largest adverse effect by a wide margin." },
            { target: "Data Agent", text: "Which company code has the best operating margin?", answer: "Company code 3000 has the best operating margin, 17.56% (operating profit of $10.51M on $59.85M revenue), just ahead of 1000 at 17.22%." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/sap-sales-finance-migration/" },
        ],
        tags: ["Repo Use Case", "SAP migration", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-small-business-lending-analytics",
        workspace: "UC - Small Business Lending Analytics",
        title: "Small Business Lending Analytics",
        pitch: "SBA PPP and 7(a)/504 lending portfolio, state economic impact and lender scorecard.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_sba_loan_portfolio, gold_sba_economic_impact, gold_sba_lender_scorecard (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Loans, Total Loan Amount, Jobs Retained, Charged Off Loans.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: SBA PPP and 7(a)/504 lending portfolio, state economic impact and lender scorecard.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "What is the total loan amount by program type?", answer: "Across all available approval years: - 7A: $3.43B - PPP: $2.99B - 504: $1.46B 7A has the largest total loan amount, followed by PPP and then 504." },
            { target: "Data Agent", text: "Which 10 states received the most lending volume?", answer: "Across all available approval years, the top 10 states by aggregated SBA lending volume are: 1. CA — $899.64M 2. NY — $489.55M 3. TX — $451.78M 4. FL..." },
            { target: "Data Agent", text: "Who are the top 10 lenders by number of loans originated?", answer: "Top 10 lenders by total loans originated: 1. Halvorne National Bank — 1,186 loans 2. Brightmere Bank, National Association — 1,118 3. Castlewick..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/small-business-lending-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-telecom-churn-network",
        workspace: "UC - Telecom Churn and Network",
        title: "Telecom Churn and Network",
        pitch: "Subscriber churn propensity (GBT), network quality KPIs by cell and hour, and ARPU by plan.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_telecom_churn, gold_network_kpis, gold_telecom_arpu (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Subscribers, Avg Churn Propensity, High Risk Subscribers, Dropped Call Rate.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Subscriber churn propensity (GBT), network quality KPIs by cell and hour, and ARPU by plan.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "How many subscribers are in each churn risk tier?", answer: "Across the full goldtelecomchurn dataset (no time filter applied): - Low risk: 1,973 subscribers - Medium risk: 8 subscribers - High risk: 19..." },
            { target: "Data Agent", text: "Which plan types have the highest average ARPU?", answer: "Based on the available period in goldtelecomarpu: - Prepaid has the highest average ARPU: 49.48 - Followed by MVNO: 48.78 - Then Postpaid: 48.32 So,..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/telecom-churn-network/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-transportation-safety-analytics",
        workspace: "UC - Transportation Safety Analytics",
        title: "Transportation Safety Analytics",
        pitch: "Airline on-time performance, safety incidents and airport traffic from synthetic DOT/FAA data.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_dot_carrier_performance, gold_dot_safety_analytics, gold_dot_airport_metrics (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Flights, On-Time Rate, Cancelled Flights, Total Safety Incidents.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Airline on-time performance, safety incidents and airport traffic from synthetic DOT/FAA data.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which carriers have the best on-time rate?", answer: "Across all available 13 reporting months, the best average on-time rates were: 1. Mesquora Airlines (0S): 81.15% 2. Solvanta Airlines (K0): 80.57% 3...." },
            { target: "Data Agent", text: "Which 10 airports have the most bird strikes?", answer: "The 10 airports with the most bird strikes in the available data are led by: 1. Jorvale Intl (JOV), NC — 8 bird strikes 2. Zephyr Point Intl (ZEP)..." },
            { target: "Data Agent", text: "How have safety incidents trended by month?", answer: "Safety incidents fluctuated month to month rather than following a sustained upward or downward trend over the available period (Nov. 2025–Nov...." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/transportation-safety-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-tribal-health-analytics",
        workspace: "UC - Tribal Health Analytics",
        title: "Tribal Health Analytics",
        pitch: "Population health, patient 360 and community KPIs from synthetic tribal healthcare encounters.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_tribal_community_kpis, gold_tribal_population_health, gold_tribal_patient_360 (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Total Patients, Total Encounters, Diabetes Prevalence Pct, Telehealth Encounters.", "The published Data Agent is grounded on those gold tables with 4 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: Population health, patient 360 and community KPIs from synthetic tribal healthcare encounters.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which area offices have the highest diabetes prevalence?", answer: "The highest diabetes prevalence is in Eastern Valleys (19.53%), followed by: 1. Coastal Range – 18.26% 2. Central Prairie – 17.83%..." },
            { target: "Data Agent", text: "Which 10 service units have the highest emergency department visit rate?", answer: "The 10 service units with the highest emergency department visit rates are led by Summit Pass Service Unit (13.78%)..." },
            { target: "Data Agent", text: "How many patients fall into each care complexity level?", answer: "Using the latest available batch in goldtribalpatient360: - Routine: 3,580 patients - Low: 1,180 patients - Medium: 240 patients Total patients in..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/tribal-health-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "uc-weather-climate-analytics",
        workspace: "UC - Weather and Climate Analytics",
        title: "Weather and Climate Analytics",
        pitch: "NOAA surface observations, storm impact, climate trends and county severe-weather risk across US stations.",
        status: "ready",
        statusLabel: "Ready",
        statusNote: "Deployed from the repo manifest; Data Agent answered sample questions with data-backed results.",
        talkingPoints: ["Gold layer in lh_gold: gold_noaa_weather_summary, gold_noaa_storm_impact, gold_noaa_climate_trends, gold_noaa_severe_weather_risk (built by 3 Bronze, Silver and Gold notebooks and one pipeline).", "Direct Lake semantic model with 4 DAX measures, including Avg Temperature F, Total Precipitation In, Storm Events, Total Storm Damage.", "The published Data Agent is grounded on those gold tables with 5 curated example questions; it shows the SQL it ran.", "All data is synthetic, generated deterministically by the repo toolkit: NOAA surface observations, storm impact, climate trends and county severe-weather risk across US stations.", "Use-case guide page and deploy commands are in the repo docs (see the Guide button)."],
        questions: [
            { target: "Data Agent", text: "Which storm event types caused the most damage?", answer: "Across the available 2026 storm-impact data, the most damaging event types were: 1. Hail — $17.55M in damage across 487 events 2. Thunderstorm wind —..." },
            { target: "Data Agent", text: "What is the average temperature by station?", answer: "Average daily temperature across the available 31 station-days per station ranges from 50.0°F to 59.3°F. - Warmest: Pedrowick Pines Weather Station..." },
            { target: "Data Agent", text: "Which 5 states had the most storm events?", answer: "The five states with the most storm events are: 1. Texas (TX): 203 2. Oklahoma (OK): 179 3. Kansas (KS): 175 4. Florida (FL): 156 5. Alabama (AL)..." },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data Agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "guide", label: "Use-case guide", href: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/weather-climate-analytics/" },
        ],
        tags: ["Repo Use Case", "Direct Lake", "Data Agents", "Synthetic data"],
    },
    {
        slug: "program-command-center",
        workspace: "Demo - Program Command Center",
        title: "Program Command Center",
        pitch: "Every program's spend against budget on one page, with an alert in Teams the moment one goes over.",
        status: "ready",
        statusNote:
            "Deployed and validated: gold tables, Direct Lake model, report with the 'All Programs' page, data agent, and a spend alert that fired to a Teams channel.",
        talkingPoints: [
            "The 'All Programs' page rolls every program into one view: 12 programs, total spend 599,507.67 against a budget of 770,012.91.",
            "Three programs are over budget: Project Granite, Project Dune and Project Fjord. The page highlights them, and the data agent names them.",
            "An Activator rule watches 'Programs Over Budget' and posted to the Program Alerts team in Teams when the value rose above zero.",
            "Gold tables come from a medallion pipeline, so the same pattern repeats for any new program feed.",
            "All program data is synthetic.",
        ],
        questions: [
            {
                target: "Data agent",
                text: "Which programs are over budget?",
                answer: "Project Granite (43,068.77 vs 31,180.10, 138.13%), Project Dune (22,557.36 vs 17,315.87, 130.27%), Project Fjord (27,491.54 vs 22,894.25, 120.08%). Matches the lakehouse.",
            },
            {
                target: "Data agent",
                text: "Give me the status of every program.",
                answer: "12 programs; Dune, Fjord and Granite are Over Budget, the other 9 are On Track. Matches the lakehouse.",
            },
        ],
        buttons: [
            { kind: "report", label: "Report (All Programs)", type: "Report", primary: true },
            { kind: "agent", label: "Data agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "pipeline", label: "Pipeline", type: "DataPipeline" },
            { kind: "activator", label: "Activator alerts", type: "Reflex" },
        ],
        tags: ["Use case", "Direct Lake", "Data Agents", "Activator", "Teams", "Synthetic data"],
    },
    {
        slug: "pbi-usage-adoption",
        workspace: "Demo - Power BI Usage & Adoption",
        title: "Power BI Usage and Adoption",
        pitch: "See which reports people open and which workspaces use the capacity, from activity-log shaped data.",
        status: "ready",
        statusNote:
            "Deployed and validated: gold tables, Direct Lake model, report with Usage Overview and Adoption Trend pages, and a data agent. The top-10 ranking ties at rank 10 (436 views), so the agent can name a different report there.",
        talkingPoints: [
            "The data uses the exact Power BI activity-log columns plus a capacity timepoint table.",
            "Usage Overview ranks reports by views and shows consumption by workspace.",
            "Adoption Trend shows how usage moves over time.",
            "Operations Hub uses the most capacity (542,354.1), ahead of Data Science Lab and Executive Dashboards.",
            "All activity is synthetic.",
        ],
        questions: [
            {
                target: "Data agent",
                text: "What are the top 10 most viewed reports?",
                answer: "Executive Report 1 (460), Customer Report 4 (459), Operations Report 3 (457) and so on. Ranks 1 to 9 match the lakehouse; rank 10 is a tie at 436 views.",
            },
            {
                target: "Data agent",
                text: "Which workspaces consume the most capacity?",
                answer: "Operations Hub 542,354.1; Data Science Lab 515,146.6; Executive Dashboards 489,539.2; Customer Insights 482,670.4; Sales Analytics 473,184.8; Finance Reporting 468,531.9. Matches the lakehouse.",
            },
        ],
        buttons: [
            { kind: "report", label: "Report", type: "Report", primary: true },
            { kind: "agent", label: "Data agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "pipeline", label: "Pipeline", type: "DataPipeline" },
        ],
        tags: ["Use case", "Direct Lake", "Data Agents", "Power BI", "Capacity", "Synthetic data"],
    },
    {
        slug: "veteran-access-explorer",
        workspace: "Demo - Veteran Access Explorer",
        title: "Veteran Access Explorer",
        pitch: "A map of real VHA facility locations with clearly labelled synthetic access metrics.",
        status: "ready",
        statusLabel: "Ready to present",
        statusNote:
            "Deployed and validated: 1,247 real facility locations, gold tables, model, report and data agent (3 of 3 answers match). The Facility Access Map page was checked in the browser: the map renders and the top-15 table shows average wait days.",
        talkingPoints: [
            "Facility locations are real: 1,247 VHA facilities from the public HRSA GIS download (about a 2018 snapshot).",
            "Every access metric, such as new-patient wait days and access score, is synthetic and labelled that way on the page.",
            "The Facility Access Map page plots facilities on an Azure Maps visual with a top-15 table beside it.",
            "The data agent answers rankings and counts, and each answer matches the lakehouse.",
        ],
        questions: [
            {
                target: "Data agent",
                text: "Which facilities have the longest new-patient wait times (synthetic)? Top 10",
                answer: "Over May to December 2026: Oscar G. Johnson VA Medical Facility MI 48.06, Robert J. Dole VA Medical and Regional Office Center KS 47.94, McClellan VA Clinic CA 47.80, Sheridan VA Medical Center WY 47.63 and so on, labelled synthetic. Matches the lakehouse.",
            },
            {
                target: "Data agent",
                text: "How many facilities are in each state?",
                answer: "55 jurisdictions, for example FL 80, NY 75, CA 73, TX 73, OH 56, PA 48. Matches the lakehouse.",
            },
            {
                target: "Data agent",
                text: "What is the monthly trend of the average access score (synthetic)?",
                answer: "May 2026 48.87, low 48.75 in June, high 48.99 in September, December 48.91: broadly stable near 49, flagged synthetic. Matches the lakehouse.",
            },
        ],
        buttons: [
            { kind: "report", label: "Report (Facility Access Map)", type: "Report", primary: true },
            { kind: "agent", label: "Data agent", type: "DataAgent", primary: true },
            { kind: "model", label: "Semantic model", type: "SemanticModel" },
            { kind: "lakehouse", label: "Gold lakehouse", type: "Lakehouse", name: "lh_gold" },
            { kind: "pipeline", label: "Pipeline", type: "DataPipeline" },
        ],
        tags: ["Use case", "Maps", "Direct Lake", "Data Agents", "Real and synthetic data"],
    },

    // ---------------- VA Mission showcase ----------------
    //
    // One card per VA flagship. Each card's readiness lives in ONE field: `status`.
    //   - "planned": built and documented in the repo, Fabric deploy not yet validated here.
    //   - "ready":   validated end to end in this tenant (or "start" for streaming demos).
    // To flip a card, change `status` (and update `statusNote` with what was measured), then
    // rebuild the catalog with temp/demo-deploy-prior-art/build_catalog.py so its named
    // buttons resolve. Typed buttons always carry `name:` because each VA workspace holds
    // several use cases. All VA data is synthetic.
    {
        slug: "va-claims-document-intelligence",
        workspace: "VA - AI Agents",
        title: "Claims Document Intelligence",
        pitch: "Synthetic claim intake forms read by Azure AI Document Intelligence, scored field by field against a known answer key in Fabric.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote:
            "Deployed to VA - AI Agents: lakehouses, medallion notebooks, report, model and data agent. 200 synthetic two-page PDF forms were extracted and scored. All data is synthetic.",
        talkingPoints: [
            "Every form is synthetic and generated with an answer key, so extraction accuracy is measured, not assumed.",
            "The PDFs sit in OneLake; one Fabric pipeline sends each to Document Intelligence, then a medallion flow scores every field against the answer key.",
            "The report leads with field accuracy and confidence, then a human-review queue by invented processing center.",
            "The data agent answers plain-English questions and shows the SQL it generated.",
        ],
        questions: [
            { target: "Claims DI data agent", text: "What is the overall field extraction accuracy?" },
            { target: "Claims DI data agent", text: "Which field has the lowest extraction accuracy?" },
            { target: "Claims DI data agent", text: "How many forms need human review by processing center?" },
        ],
        buttons: [
            ...vaFabricButtons("va-claims-document-intelligence"),
            { kind: "guide", label: "Sample claim form (PDF)", href: "samples/va-claim-form-sample.pdf" },
            { kind: "lakehouse", label: "Claim PDFs in OneLake", type: "Lakehouse", name: "lh_bronze" },
            { kind: "notebook", label: "Extraction notebook", type: "Notebook", name: "bronze_62_va_claimsdi_extract" },
            { kind: "guide", label: "Use-case doc", href: vaDoc("claims-document-intelligence") },
        ],
        requires: "azure",
        tags: ["VA Mission", "Synthetic data", "Document Intelligence", "Data Agents", "Direct Lake"],
    },
    {
        slug: "va-benefits-assistant",
        workspace: "VA - AI Agents",
        title: "Benefits Assistant (grounded RAG)",
        pitch: "A Microsoft Foundry agent that answers benefits questions only from a synthetic policy corpus in Azure AI Search, with citations.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Validated live: both policy questions answered correctly with citations, and the claims data question answered through Fabric IQ matching the gold table. The Foundry agent and Azure AI Search index are outside Fabric, so open it from the Foundry portal; this card links to the doc. The corpus of 40 policy documents is synthetic.",
        talkingPoints: [
            "Answers are grounded in 40 synthetic policy documents, chunked and pushed into a hybrid keyword, vector and semantic index.",
            "The agent cites the document it used and declines questions the corpus does not cover.",
            "Numeric questions route to the Fabric claims data agent through the Fabric IQ tool, running as the signed-in user, so Fabric permissions still apply.",
            "Copilot Studio is the documented fallback if the Foundry agent is unavailable.",
        ],
        questions: [
            { target: "Benefits assistant", text: "What is the demo processing target for a complete disability compensation request?" },
            { target: "Benefits assistant", text: "Which form starts an appeal of a home loan guaranty decision?" },
            { target: "Benefits assistant", text: "How many claims are pending and how many are in the backlog right now, by processing center?" },
        ],
        buttons: [{ kind: "guide", label: "Use-case doc", href: vaDoc("benefits-assistant"), primary: true }],
        requires: "azure",
        tags: ["VA Mission", "Synthetic data", "Foundry", "Azure AI Search", "RAG"],
    },
    {
        slug: "va-executive-copilot",
        workspace: "VA - AI Agents",
        title: "Executive Copilot",
        pitch: "One Fabric data agent over four flagship gold lakehouses: claims backlog, health access, budget execution and claims document intelligence.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Validated live: a cross-domain briefing and one question per source were checked against the gold tables. All data is synthetic.",
        talkingPoints: [
            "A single data agent reads the gold lakehouses of four workspaces in place; nothing is copied.",
            "It picks the source whose tables fit the question and names the workspace behind every number.",
            "One question can span domains: backlog, access and budget in a single briefing.",
            "Each flagship keeps its own focused agent; the copilot is the executive front door.",
        ],
        questions: [
            { target: "Executive copilot", text: "Give me a short executive briefing: which processing center has the highest backlog share right now, which facility has the lowest share of appointments within the access standard right now, and which account has the lowest share of its FY25 budget obligated?" },
            { target: "Executive copilot", text: "What is the overall field extraction accuracy, and which field is weakest?" },
        ],
        buttons: [
            { kind: "agent", label: "Data agent", type: "DataAgent", name: "va_executive_copilot", primary: true },
            { kind: "guide", label: "Use-case doc", href: vaDoc("executive-copilot"), primary: true },
        ],
        tags: ["VA Mission", "Synthetic data", "Data Agents", "Cross-domain"],
    },
    {
        slug: "va-disability-claims-backlog",
        workspace: "VA - Benefits",
        title: "Disability Claims Backlog",
        pitch: "Pending and backlogged claims by invented processing center, with a surge-and-recovery story built into synthetic data.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Benefits; the data agent's answers were checked against the gold tables. About 60,000 synthetic claims.",
        liveKpis: "va",
        talkingPoints: [
            "About 60,000 synthetic claims flow through a medallion pipeline into three gold tables; the processing centers are invented.",
            "Pending and backlog (pending more than 125 days) are month-end snapshots, so Backlog % divides two snapshots, never a sum across months.",
            "The backlog share climbs through FY24 into FY25 after an eligibility change, then recovers by FY26.",
            "The data agent answers the current backlog by center and which centers take longest to complete a claim.",
        ],
        questions: [
            { target: "Claims backlog data agent", text: "How many claims are pending and how many are in the backlog right now, by processing center?" },
            { target: "Claims backlog data agent", text: "Which processing centers take the longest to complete a claim?" },
        ],
        buttons: [...vaFabricButtons("va-disability-claims-backlog"), { kind: "guide", label: "Use-case doc", href: vaDoc("disability-claims-backlog"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Benefits"],
    },
    {
        slug: "va-gi-bill-education",
        workspace: "VA - Benefits",
        title: "GI Bill Education",
        pitch: "Who uses the education benefit, what is paid and whether it produces completions, across 150 invented institutions.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Benefits; the data agent's answers were checked against the gold tables. About 80,000 synthetic student-term enrollments.",
        talkingPoints: [
            "150 invented institutions in five types and about 80,000 synthetic student-term enrollments.",
            "Online enrollment more than triples across the period while completion differs sharply by institution type.",
            "A scatter finds expensive, low-completion schools; a map splits tuition from housing payments.",
            "The data agent ranks the lowest-completion institutions with at least 10 students.",
        ],
        questions: [
            { target: "GI Bill data agent", text: "How many students were enrolled each term and what was paid out?" },
            { target: "GI Bill data agent", text: "Which 10 institutions have the lowest completion rates among those with at least 10 students?" },
        ],
        buttons: [...vaFabricButtons("va-gi-bill-education"), { kind: "guide", label: "Use-case doc", href: vaDoc("gi-bill-education"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Benefits"],
    },
    {
        slug: "va-health-access-wait-times",
        workspace: "VA - Health Access",
        title: "Health Access: Wait Times",
        pitch: "Appointment waits from a national view down to one invented clinic, against a synthetic access standard.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Health Access; the data agent's answers were checked against the gold tables. About 60,000 synthetic appointments across about 170 fictional facilities.",
        talkingPoints: [
            "About 60,000 synthetic appointments across roughly 170 fictional facilities in 18 fictional networks, FY24 to FY26.",
            "Waits split by clinic type and new versus established patients, against a demo standard of 20 or 28 days.",
            "A map toggles struggling facilities; every figure traces back to appointment-level rows.",
            "The data agent lists the ten facilities with the lowest share within the standard.",
        ],
        questions: [
            { target: "Wait times data agent", text: "Which 10 facilities have the lowest share of appointments within the access standard right now?" },
            { target: "Wait times data agent", text: "What is the average new-patient wait in days by clinic type?" },
        ],
        buttons: [...vaFabricButtons("va-health-access-wait-times"), { kind: "guide", label: "Use-case doc", href: vaDoc("health-access-wait-times"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Maps", "Health access"],
    },
    {
        slug: "va-community-care",
        workspace: "VA - Health Access",
        title: "Health Access: Community Care",
        pitch: "Referral to appointment to claim payment for community providers, in one synthetic dataset.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Health Access; the data agent's answers were checked against the gold tables. About 40,000 synthetic referrals to about 420 fictional providers.",
        talkingPoints: [
            "About 40,000 synthetic referrals from fictional facilities to about 420 fictional community providers in five fictional networks.",
            "Each referral carries its eligibility reason, days to appointment, episode cost and claim payment timing.",
            "Slow payment and slow scheduling reinforce each other; the provider scatter finds who is paid late.",
            "It pairs with the wait-times demo: as access improves, the wait-time share of referrals falls.",
        ],
        questions: [
            { target: "Community care data agent", text: "What share of referrals does each eligibility reason account for?" },
            { target: "Community care data agent", text: "Which provider networks are slowest from referral to appointment?" },
        ],
        buttons: [...vaFabricButtons("va-community-care"), { kind: "guide", label: "Use-case doc", href: vaDoc("community-care"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Health access"],
    },
    {
        slug: "va-pact-act-toxic-exposure",
        workspace: "VA - Health Programs",
        title: "PACT Act Toxic Exposure Screening",
        pitch: "Screening volume, positive screens, follow-up and claim outcomes for a synthetic screening program.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Health Programs; the data agent's answers were checked against the gold tables. Synthetic screening stream for 170 fictional facilities, FY24 to FY26.",
        talkingPoints: [
            "A seeded synthetic screening stream across 170 fictional facilities in 18 networks, FY24 to FY26.",
            "Positive-screen patterns follow service era by construction, and the generator's tests assert it.",
            "The follow-up gap shows where a positive screen does not lead to care or to a claim.",
            "The data agent compares positive-screen rates by era and exposure type.",
        ],
        questions: [
            { target: "PACT Act data agent", text: "What is the positive-screen rate for each service era?" },
            { target: "PACT Act data agent", text: "Which exposure types drive positive screens for Post-9/11 veterans?" },
        ],
        buttons: [...vaFabricButtons("va-pact-act-toxic-exposure"), { kind: "guide", label: "Use-case doc", href: vaDoc("pact-act-toxic-exposure"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Health programs"],
    },
    {
        slug: "va-homelessness-hud-vash",
        workspace: "VA - Health Programs",
        title: "Homelessness and HUD-VASH Housing",
        pitch: "From voucher allocation to 12-month housing retention, with three strained networks to find. All synthetic.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Health Programs; the data agent's answers were checked against the gold tables. Three fiscal years of synthetic voucher and referral activity.",
        talkingPoints: [
            "Tracks the full chain: allocation, utilisation, referral, placement, days to housing and 12-month retention.",
            "The synthetic data has three strained networks that hold vouchers but struggle to use them.",
            "A cohort matrix shows retention; recent cohorts are blank because 12 months have not passed.",
            "The data agent ranks networks by voucher utilization and days to housing.",
        ],
        questions: [
            { target: "HUD-VASH data agent", text: "Which networks have the lowest voucher utilization?" },
            { target: "HUD-VASH data agent", text: "What is the 12-month housing retention rate by network?" },
        ],
        buttons: [...vaFabricButtons("va-homelessness-hud-vash"), { kind: "guide", label: "Use-case doc", href: vaDoc("homelessness-hud-vash"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Health programs"],
    },
    {
        slug: "va-population-health-synthea",
        workspace: "VA - Health Programs",
        title: "Population Health on Synthea",
        pitch: "Chronic-condition prevalence and care gaps over Synthea synthetic patients mapped to fictional facilities.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Health Programs; the data agent's answers were checked against the gold tables. 2,000 Synthea synthetic patients; nothing real is used.",
        talkingPoints: [
            "Synthea simulates whole synthetic lives; a converter turns its CSVs into bronze tables and drops SSN, name and address anyway.",
            "Prevalence of diabetes, hypertension, COPD, depression and post-traumatic stress by age band and gender.",
            "A care-gap worklist flags diabetics with no HbA1c test in 12 months (about 19%), next to a no-encounter gap.",
            "The data agent answers prevalence and care-gap questions in plain language.",
        ],
        questions: [
            { target: "Population health data agent", text: "What is the prevalence of each chronic condition group?" },
            { target: "Population health data agent", text: "How many diabetic patients have a care gap?" },
        ],
        buttons: [...vaFabricButtons("va-population-health-synthea"), { kind: "guide", label: "Use-case doc", href: vaDoc("population-health-synthea"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Synthea", "Direct Lake", "Data Agents", "Health programs"],
    },
    {
        slug: "va-cemetery-operations",
        workspace: "VA - Memorial",
        title: "Cemetery Operations",
        pitch: "Burial scheduling, marker timeliness, grounds audits and capacity across about 150 invented cemeteries.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Memorial; the data agent's answers were checked against the gold tables. About 12,000 synthetic interments, FY24 to FY26.",
        talkingPoints: [
            "Four operational streams in one lakehouse: interments, markers, grounds audits and capacity, all synthetic.",
            "A few busy sites schedule slowly, ten sites sit on a marker backlog, and a mid-FY25 supply surge slows markers everywhere.",
            "The 60-day marker target is a demo parameter, not an official standard.",
            "The data agent ranks cemeteries by scheduling lead time and years to closure.",
        ],
        questions: [
            { target: "Cemetery data agent", text: "How many interments were there by type?" },
            { target: "Cemetery data agent", text: "Which cemeteries have the longest average burial scheduling lead time?" },
        ],
        buttons: [...vaFabricButtons("va-cemetery-operations"), { kind: "guide", label: "Use-case doc", href: vaDoc("cemetery-operations"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Memorial"],
    },
    {
        slug: "va-budget-execution",
        workspace: "VA - Enterprise",
        title: "Budget Execution",
        pitch: "Enacted budget, obligations, outlays and unobligated balance by invented appropriation account.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Deployed to VA - Enterprise; the data agent's answers were checked against the gold tables. Seven invented accounts and 2,000 invented contract awards, FY24 to FY26.",
        talkingPoints: [
            "The structure mirrors public spending data, but every account, number and recipient is invented.",
            "Obligations are legal commitments; outlays are payments. The gap between them is the story.",
            "The construction account shows Q4 bunching and an outlay lag.",
            "The data agent finds the largest unobligated balance and shows the SQL it ran.",
        ],
        questions: [
            { target: "Budget data agent", text: "What percent of the enacted budget has been obligated by account for FY25?" },
            { target: "Budget data agent", text: "Which account has the largest unobligated balance, summed across all years?" },
        ],
        buttons: [...vaFabricButtons("va-budget-execution"), { kind: "guide", label: "Use-case doc", href: vaDoc("budget-execution"), primary: true }],
        tags: ["VA Mission", "Synthetic data", "Direct Lake", "Data Agents", "Finance"],
    },
    {
        slug: "va-it-ops-realtime",
        workspace: "VA - Enterprise",
        title: "Real-Time IT Operations",
        pitch: "Synthetic service-health events streamed into an Eventhouse, a live dashboard, and an Activator alert in Teams.",
        status: "start",
        statusLabel: "Live (start the producer)",
        statusNote:
            "Eventhouse eh_va_itops, Eventstream, Real-Time Dashboard rtd_va_itops and Activator act_va_itops are deployed in VA - Enterprise; the Teams alert has fired. All events are synthetic.",
        tip: "Run the bounded producer for about 15 minutes at 5 events per second before presenting, then stop it with Ctrl+C.",
        talkingPoints: [
            "Synthetic service-health events flow from an Event Hub through an Eventstream into an Eventhouse.",
            "The Real-Time Dashboard refreshes every few seconds; shared KQL functions filter before they aggregate.",
            "An Activator rule watches the per-service error rate and posts to Teams when it crosses 5%.",
            "The producer is seeded and capped, so a demo run can never stream without bound.",
        ],
        questions: [
            { target: "KQL / Real-Time Dashboard", text: "Which services are degraded in the last 15 minutes?" },
            { target: "KQL / Real-Time Dashboard", text: "What is the error rate by service per minute?" },
        ],
        buttons: [
            { kind: "kqlDashboard", label: "Real-Time Dashboard", type: "KQLDashboard", name: "rtd_va_itops", primary: true },
            { kind: "eventhouse", label: "Eventhouse", type: "Eventhouse", name: "eh_va_itops" },
            { kind: "activator", label: "Activator", type: "Reflex", name: "act_va_itops" },
            { kind: "guide", label: "Use-case doc", href: vaDoc("it-ops-realtime") },
        ],
        tags: ["VA Mission", "Synthetic data", "Real-Time Intelligence", "Eventhouse", "Activator"],
    },

    // ---------------- VA platform segments (planned until the orchestrator deploys and validates them) ----------------
    // To flip one: set `status` to "ready", update `statusNote` with what was measured, add the typed buttons.
    {
        slug: "va-act-from-the-report",
        workspace: "VA - Benefits",
        title: "Act from the Report",
        pitch: "A claims supervisor escalates or reassigns a claim from the Power BI report, and the report updates.",
        status: "ready",
        statusLabel: "Validated live",
        statusNote: "Fabric SQL database (600 synthetic claims), user data functions, Direct Lake model and supervisor report with Escalate, Add note and Reassign buttons. Escalate tested live: the claim reads Escalated and Escalated Today counts it. Reset between runs with deploy_claims_actions --apply --reseed --data-only.",
        talkingPoints: [
            "A button on the report page runs a Fabric User data function; no one leaves the report to take action.",
            "The function writes the escalation or reassignment to a Fabric SQL database, so the action is stored as data.",
            "The report reads the same data, so the change shows up on the page.",
            "Analysis and action live in one governed place, on the same Fabric capacity.",
        ],
        buttons: [
            { kind: "report", label: "Supervisor report", type: "Report", name: "va-claims-supervisor_report", primary: true },
            { kind: "warehouse", label: "Fabric SQL database", type: "SQLDatabase", name: "sqldb_va_claims_ops" },
            { kind: "app", label: "User data function", type: "UserDataFunction", name: "udf_va_claims_actions" },
            { kind: "model", label: "Direct Lake model", type: "SemanticModel", name: "va-claims-supervisor_model" },
            { kind: "guide", label: "Platform showcase doc", href: vaDoc("platform-showcase") },
        ],
        tags: ["VA Mission", "Synthetic data", "Translytical", "User data functions", "Fabric SQL database", "Power BI"],
    },
    {
        slug: "va-databricks-fabric-zero-copy",
        workspace: "VA - Benefits",
        title: "Databricks + Fabric, Zero Copy",
        pitch: "An appeals pipeline built in Azure Databricks, mirrored into Fabric: Direct Lake, a report and a data agent on the same Delta tables, with no data movement.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "Unity Catalog catalog va_showcase (24,000 synthetic appeals) mirrored into VA - Benefits, shortcut into lh_gold, Direct Lake model, 3-page report and data agent; the agent's answers were checked against SQL. 7,506 pending, 35.2% grant rate.",
        talkingPoints: [
            "Keep what you have: the Databricks tables stay where they are, and Fabric adds a layer on top.",
            "Mirroring brings the Unity Catalog catalog into Fabric as metadata and shortcuts, so no data is copied.",
            "Direct Lake, a data agent and Copilot all read the same Delta tables in place.",
            "Permissions and governance carry through Fabric's item and OneLake security model.",
        ],
        questions: [
            { target: "Appeals data agent", text: "Which regional offices take longest to decide an appeal?" },
            { target: "Appeals data agent", text: "What is the grant rate by docket?" },
        ],
        buttons: [
            { kind: "report", label: "Appeals report", type: "Report", name: "va-appeals-databricks_report", primary: true },
            { kind: "agent", label: "Appeals data agent", type: "DataAgent", name: "va-appeals-databricks_data_agent" },
            { kind: "model", label: "Direct Lake model", type: "SemanticModel", name: "va-appeals-databricks_model" },
            { kind: "lakehouse", label: "Mirrored Databricks catalog", type: "MirroredAzureDatabricksCatalog", name: "mir_va_appeals_databricks" },
            { kind: "guide", label: "Platform showcase doc", href: vaDoc("platform-showcase") },
        ],
        requires: "azure",
        tags: ["VA Mission", "Synthetic data", "Mirroring", "Azure Databricks", "Direct Lake", "Data Agents"],
    },
    {
        slug: "va-knowledge-graph",
        workspace: "VA - AI Agents",
        title: "VA Knowledge Graph",
        pitch: "A Fabric IQ ontology over facilities, networks, processing centers and programs, with its own ontology agent.",
        status: "setup",
        statusLabel: "Deployed (preview in portal)",
        statusNote: "Fabric IQ ontology va_mission_ontology with 6 entity types (Network, Facility, ProviderNetwork, ProcessingCenter, BudgetAccount, Cemetery) bound to the VA gold tables, plus its graph. Preview an entity in the portal before presenting.",
        talkingPoints: [
            "The ontology defines business entities once: facilities, networks, processing centers and programs.",
            "It maps onto the existing gold tables as a virtual layer, so no data is copied.",
            "Relationships between entities become a graph that can be explored and queried.",
            "The ontology agent answers questions in business terms, using those relationships.",
        ],
        buttons: [
            { kind: "ontology", label: "VA mission ontology", type: "Ontology", name: "va_mission_ontology", primary: true },
            { kind: "guide", label: "Platform showcase doc", href: vaDoc("platform-showcase") },
        ],
        tags: ["VA Mission", "Synthetic data", "Ontology", "Fabric IQ", "Data Agents"],
    },
    {
        slug: "va-fine-grained-security",
        workspace: "VA - Health Access",
        title: "Fine-Grained Security",
        pitch: "OneLake security roles at row and column level, enforced the same way across SQL, Spark and Power BI.",
        status: "setup",
        statusLabel: "Deployed (add a test member)",
        statusNote: "OneLake security roles NetworkAnalystsN14 and CareCoordinatorsNoCost are defined on VA - Health Access lh_gold. Add a test user to a role to show enforcement; workspace admins see everything.",
        talkingPoints: [
            "Security is defined once, on the data in OneLake, as roles with row and column rules.",
            "The same role applies whether the data is read from SQL, Spark or Power BI.",
            "Two viewers with different roles see different rows and columns from the same table.",
            "No copies of the data are made per audience.",
        ],
        buttons: [
            { kind: "lakehouse", label: "Gold lakehouse (roles)", type: "Lakehouse", name: "lh_gold", primary: true },
            { kind: "guide", label: "Platform showcase doc", href: vaDoc("platform-showcase") },
        ],
        tags: ["VA Mission", "Synthetic data", "OneLake security", "Governance"],
    },
    {
        slug: "va-redesigned-reports",
        workspace: "VA - Benefits",
        title: "Redesigned Reports",
        pitch: "The themed, multi-page Power BI reports for the VA flagships.",
        status: "ready",
        statusLabel: "Validated (live)",
        statusNote: "All ten VA flagship reports republished as 3 to 4 page command-center reports (Azure Maps, decomposition tree, key influencers, matrices, page navigation) on their Direct Lake models; every page was rendered and checked.",
        talkingPoints: [
            "Each report uses one shared theme, so the six domains read as one product family.",
            "Multi-page layouts lead with the headline measures, then drill into detail.",
            "The reports sit on the same Direct Lake semantic models as before.",
            "Navigation, tooltips and page structure are consistent across reports.",
        ],
        buttons: [
            { kind: "report", label: "Disability claims backlog", type: "Report", name: "va-disability-claims-backlog_report", primary: true },
            { kind: "report", label: "GI Bill education", type: "Report", name: "va-gi-bill-education_report" },
            { kind: "report", label: "Appeals (Databricks)", type: "Report", name: "va-appeals-databricks_report" },
        ],
        tags: ["VA Mission", "Synthetic data", "Power BI", "Direct Lake"],
    },
];

export interface Section {
    id: string;
    title: string;
    blurb: string;
    /** Longer intro shown on the section page (used when the section has no demos yet). */
    intro?: string;
    /** Disclaimer banner shown at the top of the section page. */
    disclaimer?: string;
    /** Use cases that exist in the repo but have no card yet, listed compactly as "planned". */
    planned?: string[];
    demos: string[];
}

export const sections: Section[] = [
    {
        id: "healthcare",
        title: "Healthcare Showcase",
        blurb: "Real public CMS and FDA data at scale: Direct Lake, Warehouse, Data Agents, Ontology and a custom Fabric App.",
        demos: ["cms-lakehouse", "cms-warehouse", "fda-adverse-events", "cms-ontology", "prescriber-explorer"],
    },
    {
        id: "rti",
        title: "Real-Time Intelligence",
        blurb: "Streaming data into Eventhouse, live KQL dashboards and Activator alerts.",
        demos: [
            "banking-loan-fraud",
            "healthcare-billing",
            "retail-sales",
            "telecom-cdr",
            "grid-intelligence",
            "real-time-manufacturing",
            "fabcon-rti-workshop",
        ],
    },
    {
        id: "ai",
        title: "AI & Data Science",
        blurb: "Data Agents, ontology, anomaly detection and healthcare scoring.",
        demos: ["data-agents", "multivariate-anomaly-detection", "payer-provider-healthcare", "cms-lakehouse", "cms-warehouse", "cms-ontology"],
    },
    {
        id: "de",
        title: "Data Engineering & Spark",
        blurb: "Spark, streaming, materialized lake views and performance engineering.",
        demos: [
            "analytics-roadshow-lab",
            "materialized-lake-views",
            "spark-performance-engineering",
            "stateful-streaming-lakehouse",
            "stateful-streaming-rocksdb",
            "spark-monitoring",
        ],
    },
    {
        id: "monitoring",
        title: "Platform Monitoring & FinOps",
        blurb: "Observe the tenant itself: activity, capacity, inventory, gateways and cost.",
        demos: [
            "fpm-activity-events",
            "fpm-capacity-events",
            "fpm-fabric-inventory",
            "fpm-gateway-monitoring",
            "fpm-workspace-item-events",
            "fabric-cost-analysis",
        ],
    },
    {
        id: "usecases",
        title: "Repo Use Cases",
        blurb: "Industry use cases deployed from this repo's manifests: synthetic data, medallion notebooks, Direct Lake model, report and a published Data Agent.",
        demos: ["uc-agricultural-analytics", "uc-antitrust-analytics", "uc-casino", "uc-commercial-healthcare-operations", "uc-energy-grid-analytics", "uc-environmental-compliance-analytics", "uc-federal-justice-analytics", "uc-financial-fraud-detection", "uc-insurance-claims-analytics", "uc-manufacturing-predictive-maintenance", "uc-media-audience-analytics", "uc-natural-resources-analytics", "uc-pharma-clinical-trials", "uc-retail-demand-forecasting", "uc-sap-sales-finance-migration", "uc-small-business-lending-analytics", "uc-telecom-churn-network", "uc-transportation-safety-analytics", "uc-tribal-health-analytics", "uc-weather-climate-analytics", "program-command-center", "pbi-usage-adoption", "veteran-access-explorer"],
    },
    // ---------------- VA Mission showcase (one section per domain; landing page at #/va) ----------------
    {
        id: "va-ai",
        title: "VA AI Agents",
        blurb: "Document intelligence and a grounded benefits assistant. All data is synthetic.",
        disclaimer: VA_DISCLAIMER,
        demos: ["va-claims-document-intelligence", "va-benefits-assistant", "va-executive-copilot", "va-knowledge-graph"],
    },
    {
        id: "va-benefits",
        title: "VA Benefits",
        blurb: "Disability claims backlog and GI Bill education on synthetic data.",
        disclaimer: VA_DISCLAIMER,
        planned: ["Appeals", "Home loans", "Veteran Readiness and Employment", "Pension and survivors", "Insurance"],
        demos: ["va-disability-claims-backlog", "va-gi-bill-education", "va-act-from-the-report", "va-redesigned-reports"],
    },
    {
        id: "va-health-access",
        title: "VA Health Access",
        blurb: "Appointment wait times and community care referrals on synthetic data.",
        disclaimer: VA_DISCLAIMER,
        planned: ["Telehealth"],
        demos: ["va-health-access-wait-times", "va-community-care"],
    },
    {
        id: "va-health-programs",
        title: "VA Health Programs",
        blurb: "PACT Act screening, HUD-VASH housing and Synthea population health. All data is synthetic.",
        disclaimer: VA_DISCLAIMER,
        planned: ["Pharmacy and opioid safety", "Caregivers", "Suicide prevention", "Women veterans", "Long-term care"],
        demos: ["va-pact-act-toxic-exposure", "va-homelessness-hud-vash", "va-population-health-synthea"],
    },
    {
        id: "va-memorial",
        title: "VA Memorial",
        blurb: "Cemetery operations across invented national cemeteries. All data is synthetic.",
        disclaimer: VA_DISCLAIMER,
        planned: ["Memorial benefits", "Gravesite locator"],
        demos: ["va-cemetery-operations"],
    },
    {
        id: "va-enterprise",
        title: "VA Enterprise",
        blurb: "Budget execution and real-time IT operations on synthetic data.",
        disclaimer: VA_DISCLAIMER,
        planned: ["Workforce and HR", "Acquisition and supply chain", "OIG improper payments", "Veteran population demand", "EHR go-live operations"],
        demos: ["va-budget-execution", "va-it-ops-realtime", "va-databricks-fabric-zero-copy", "va-fine-grained-security"],
    },
];

export const homeQuickLaunch = [
    "cms-lakehouse",
    "prescriber-explorer",
    "cms-ontology",
    "fda-adverse-events",
    "cms-warehouse",
    "materialized-lake-views",
];

export const resources = [
    { title: "Supercharge Microsoft Fabric", text: "Tutorials, feature guides and best practices for this POC.", url: "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/" },
    { title: "Fabric Jumpstart catalog", text: "The Microsoft catalog the JS - workspaces were deployed from.", url: "https://jumpstart.fabric.microsoft.com/catalog/" },
    { title: "Fabric Demo Gallery", text: "More Fabric demos and walkthroughs.", url: "https://www.fabricdemogallery.com/" },
    { title: "fabric-samples-healthcare", text: "Source of the CMS and FDA healthcare showcases.", url: "https://github.com/isinghrana/fabric-samples-healthcare" },
    { title: "Healthcare showcase video", text: "Video walkthrough.", url: "https://youtu.be/2tLIGVZ4c8E" },
    { title: "Fabric Apps overview", text: "Microsoft Learn: build apps on Fabric with the Rayfin SDK.", url: "https://learn.microsoft.com/fabric/apps/overview" },
];

export function getDemo(slug: string): Demo | undefined {
    return demos.find((d) => d.slug === slug);
}

export function demoWorkspace(demo: Demo): CatalogWorkspace | undefined {
    return findWorkspace(demo.workspace);
}

function matchItem(items: CatalogItem[], type: string, name?: string): CatalogItem | undefined {
    const ofType = items.filter((i) => i.type === type);
    if (name) return ofType.find((i) => i.name === name);
    return ofType[0];
}

/** The deep link a button spec resolves to in the tenant catalog, or undefined. */
function resolveSpec(demo: Demo, b: ButtonSpec): string | undefined {
    const ws = demoWorkspace(demo);
    let url: string | undefined = b.href;
    if (!url && b.app) url = appLink(b.app) ?? undefined;
    if (!url && b.workspace && b.type) {
        const other = findWorkspace(b.workspace);
        const hit = other ? matchItem(other.items, b.type, b.name) : undefined;
        if (other && hit) url = itemUrl(other, hit) ?? undefined;
    } else if (!url && b.entryPoint) {
        const ep = ws?.jumpstart?.entry_point ?? "";
        if (/^https?:\/\//i.test(ep)) url = ep;
        else if (ws && ep.endsWith(".Notebook")) {
            const nb = matchItem(ws.items, "Notebook", ep.replace(/\.Notebook$/, ""));
            url = nb ? (itemUrl(ws, nb) ?? undefined) : undefined;
        }
    }
    if (!url && !b.workspace && b.type && ws) {
        const hit = matchItem(ws.items, b.type, b.name);
        url = hit ? (itemUrl(ws, hit) ?? undefined) : undefined;
    }
    return url;
}

/**
 * True when the demo's workspace is in the tenant catalog and, if the demo has required Fabric
 * items (typed or entry-point buttons), at least one of them resolves. Demos that are only
 * guides (for example Azure-hosted ones) count as deployed once their workspace exists.
 */
export function demoDeployed(demo: Demo): boolean {
    if (!demoWorkspace(demo)) return false;
    const typed = demo.buttons.filter((b) => (b.type || b.entryPoint) && !b.optional);
    return typed.length === 0 || typed.some((b) => !!resolveSpec(demo, b));
}

/** Where a demo card points when it is not deployed: its first external guide, else the docs site. */
export function demoDocUrl(demo: Demo): string {
    const guide = demo.buttons.find((b) => b.kind === "guide" && b.href && /^https?:\/\//i.test(b.href));
    return guide?.href ?? DOCS_SITE;
}

const DOCS_SITE = "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/";

/** Buttons that resolved. Unresolved ones are hidden on cards (the readiness badge still counts them unless optional). */
export function visibleButtons(demo: Demo): ResolvedButton[] {
    return resolveButtons(demo).filter((b) => !b.missing);
}

/**
 * Resolves button specs to live deep links. Specs that match no catalog item are returned
 * with `missing: true` and `url: null` so the UI shows "link missing" instead of dropping them.
 */
export function resolveButtons(demo: Demo): ResolvedButton[] {
    const ws = demoWorkspace(demo);
    const out: ResolvedButton[] = [];
    for (const b of demo.buttons) {
        const url = resolveSpec(demo, b);
        const optional = !!b.optional;
        if (url) {
            if (!out.some((o) => o.url === url)) out.push({ kind: b.kind, label: b.label, url, primary: !!b.primary, missing: false, optional });
        } else if (!out.some((o) => o.missing && o.kind === b.kind && o.label === b.label)) {
            out.push({ kind: b.kind, label: b.label, url: null, primary: !!b.primary, missing: true, optional });
        }
    }
    const wsUrl = ws ? workspaceLink(ws.name) : null;
    if (ws && wsUrl) out.push({ kind: "workspace", label: "Open workspace", url: wsUrl, primary: false, missing: false });
    return out;
}

export type ReadinessLevel = "ready" | "attention" | "blocked" | "guided";

export interface Readiness {
    level: ReadinessLevel;
    /** Short label, derived from the status field. */
    label: string;
    /** Explanation, from the status help text. */
    help: string;
    /** Number of buttons whose catalog item could not be found. */
    missingLinks: number;
}

const READINESS_LEVEL: Record<DemoStatus, ReadinessLevel> = {
    ready: "ready",
    start: "attention",
    setup: "attention",
    config: "blocked",
    tutorial: "guided",
    planned: "attention",
};

const READINESS_LABEL: Record<DemoStatus, string> = {
    ready: "Ready to present",
    start: "Start before demo",
    setup: "Setup pending",
    config: "Operator config",
    tutorial: "Guided lab",
    planned: "Planned",
};

/** Readiness derived from the existing `status` field plus any unresolved links. */
export function demoReadiness(demo: Demo): Readiness {
    return {
        level: READINESS_LEVEL[demo.status],
        label: READINESS_LABEL[demo.status],
        help: STATUS_META[demo.status].help,
        // A demo that is not in the catalog at all shows "Not deployed" instead of per-link noise.
        missingLinks: demoDeployed(demo) ? resolveButtons(demo).filter((b) => b.missing && !b.optional).length : 0,
    };
}

export function demoDescription(demo: Demo): string {
    return demo.description ?? demoWorkspace(demo)?.jumpstart?.description ?? demoWorkspace(demo)?.description ?? demo.pitch;
}

export function demoWorkloads(demo: Demo): string[] {
    const js = demoWorkspace(demo)?.jumpstart;
    return Array.from(new Set([...(js?.workloads ?? []), ...demo.tags]));
}
