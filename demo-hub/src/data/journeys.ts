// Guided journeys: ordered walkthroughs that deep-link into existing demos.

import { getDemo, type Demo } from "./demos";

export interface JourneyStep {
    id: string;
    title: string;
    /** What to say or show at this step. */
    narrative: string;
    /** Slug of the demo this step opens. */
    demo: string;
}

export interface Journey {
    id: string;
    title: string;
    tagline: string;
    /** Who this journey is for. */
    audience: string;
    steps: JourneyStep[];
    /** Extra live content shown above the steps. */
    feature?: "va";
    /** Documentation for the parts of the journey that happen outside Fabric. */
    docs?: { label: string; url: string }[];
}

export const journeys: Journey[] = [
    {
        id: "connect-dont-copy",
        title: "Connect, don't copy",
        tagline: "One copy of the data in OneLake, read by every engine and every app.",
        audience: "Data platform and architecture teams",
        steps: [
            { id: "land-once", title: "Land it once", narrative: "304 million Medicare rows sit in OneLake as Delta. Power BI reads them through Direct Lake with no import.", demo: "cms-lakehouse" },
            { id: "sql-view", title: "Query it with T-SQL", narrative: "The same data is served by a Warehouse gold layer, for teams that live in SQL.", demo: "cms-warehouse" },
            { id: "scale", title: "Prove it at scale", narrative: "About 400 GB of nested JSON is flattened by Spark into a governed model, still in place.", demo: "fda-adverse-events" },
            { id: "business-layer", title: "Add a business layer", narrative: "An ontology maps business vocabulary onto the existing tables, without copying a row.", demo: "cms-ontology" },
            { id: "app", title: "Build an app on it", narrative: "A custom Fabric App queries the model as the signed-in viewer, so permissions follow the data.", demo: "prescriber-explorer" },
        ],
    },
    {
        id: "no-code-to-report",
        title: "No-code to report",
        tagline: "From a question to a report page without writing DAX or SQL.",
        audience: "Analysts and business users",
        steps: [
            { id: "ask", title: "Ask in plain language", narrative: "A data agent answers business questions over the semantic model and shows the query it ran.", demo: "cms-lakehouse" },
            { id: "prompt-report", title: "Prompt a report page", narrative: "Copilot builds a report page from one prompt, with a slicer for prescriber type.", demo: "cms-lakehouse" },
            { id: "industry", title: "See it on another industry", narrative: "A deployed use case with synthetic data, a Direct Lake model, a report and a published agent.", demo: "uc-retail-demand-forecasting" },
            { id: "govern", title: "Evaluate and govern the agent", narrative: "Fixed evaluation sets and a calibrated LLM judge show how well the agent answers.", demo: "data-agents" },
        ],
    },
    {
        id: "agent-in-teams",
        title: "Agent in Teams",
        tagline: "Put a governed data agent in front of people, where they already work.",
        audience: "Business leaders and AI teams",
        steps: [
            { id: "build-agent", title: "Build the agent", narrative: "Scope an agent to an AI-ready model and a lakehouse, then add curated example questions.", demo: "data-agents" },
            { id: "ground", title: "Ground it in business terms", narrative: "The ontology agent answers in business vocabulary, such as top drugs by state and year.", demo: "cms-ontology" },
            { id: "sql-agent", title: "Answer from a warehouse", narrative: "A second agent over a T-SQL gold layer shows the SQL behind each answer.", demo: "cms-warehouse" },
            { id: "alerts", title: "Act on live signals", narrative: "Streaming data and Activator alerts turn an answer into an action as events arrive.", demo: "multivariate-anomaly-detection" },
        ],
        docs: [
            { label: "Use a data agent in Microsoft 365 Copilot and Teams", url: "https://learn.microsoft.com/en-us/fabric/data-science/data-agent-microsoft-365-copilot" },
            { label: "Use a data agent in Copilot Studio", url: "https://learn.microsoft.com/en-us/fabric/data-science/data-agent-microsoft-copilot-studio" },
        ],
    },
    // ---------------- VA Mission showcase (synthetic data) ----------------
    {
        id: "va-veteran-claim",
        title: "A veteran's claim",
        tagline: "Follow one synthetic disability claim from the intake form to the backlog view to a grounded answer.",
        audience: "Benefits leaders and data teams (VA Mission showcase, synthetic data)",
        feature: "va",
        steps: [
            { id: "intake", title: "Read the form", narrative: "Document Intelligence reads synthetic intake forms; Fabric scores every field against the answer key and queues low-confidence forms for review.", demo: "va-claims-document-intelligence" },
            { id: "backlog", title: "Where the claim waits", narrative: "The claim joins the pending pool. The backlog model shows pending versus over-125-day claims by invented processing center.", demo: "va-disability-claims-backlog" },
            { id: "answer", title: "Answer the question", narrative: "A grounded assistant answers policy questions with citations from a synthetic corpus, and can hand numeric questions to the Fabric data agent.", demo: "va-benefits-assistant" },
        ],
    },
    {
        id: "va-veteran-care",
        title: "A veteran's care",
        tagline: "From getting an appointment to community care, toxic-exposure screening and population health, on synthetic data.",
        audience: "Health access and program leaders (VA Mission showcase, synthetic data)",
        feature: "va",
        steps: [
            { id: "access", title: "Get an appointment", narrative: "Wait times by clinic type and fictional facility against a demo access standard.", demo: "va-health-access-wait-times" },
            { id: "community", title: "Community care", narrative: "When care is too far or too slow, a referral goes to a fictional community provider; follow it to the appointment and the payment.", demo: "va-community-care" },
            { id: "pact", title: "PACT Act screening", narrative: "A synthetic toxic-exposure screen, the follow-up it should trigger, and whether a claim follows.", demo: "va-pact-act-toxic-exposure" },
            { id: "population", title: "Population health", narrative: "Chronic-condition prevalence and care gaps across Synthea synthetic patients.", demo: "va-population-health-synthea" },
        ],
    },
];

export interface ResolvedJourneyStep {
    step: JourneyStep;
    demo: Demo | undefined;
    resolved: boolean;
}

export interface ResolvedJourney {
    journey: Journey;
    steps: ResolvedJourneyStep[];
    /** Steps whose demo slug does not exist. */
    unresolved: JourneyStep[];
}

/** Resolves each step to its demo and reports every step that points at an unknown demo. */
export function resolveJourney(journey: Journey, lookup: (slug: string) => Demo | undefined = getDemo): ResolvedJourney {
    const steps = journey.steps.map((step) => {
        const demo = lookup(step.demo);
        return { step, demo, resolved: !!demo };
    });
    return { journey, steps, unresolved: steps.filter((s) => !s.resolved).map((s) => s.step) };
}

export function getJourney(id: string): Journey | undefined {
    return journeys.find((j) => j.id === id);
}
