// Presenter scripts: ordered, timed steps that let one person run a whole demo from the hub.
// Authored scripts (VA) win; every other demo gets a script derived from its card fields.
// Expected answers below were checked against the gold tables (runbook, 2026-12-02/03). Do not invent numbers.

import { VA_DISCLAIMER, getDemo, sections, type Demo } from "./demos";

export interface ScriptQuestion {
    target: string;
    text: string;
    /** Verified expected answer; hidden in the presenter view until revealed. */
    answer?: string;
}

export interface ScriptStep {
    id: string;
    title: string;
    /** Planned minutes for this step. */
    minutes: number;
    /** What to say: two to four sentences. */
    talk: string;
    /** What to open or click, in order. */
    click: string[];
    /** Labels of the demo card's buttons to show as deep links (for example "Report"). */
    open?: string[];
    /** Extra links, for steps that are not tied to one card. */
    links?: { label: string; href: string }[];
    questions?: ScriptQuestion[];
    /** If it goes wrong. */
    fallback?: string;
    /** A moment to slow down for. */
    wow?: string;
    /** How to word a number so it is not misread. */
    caution?: string;
    /** Slug of the card whose links this step opens (run of show; defaults to the script's demo). */
    demo?: string;
    /** Run-of-show grouping label. */
    segment?: string;
}

export interface KeyNumber {
    label: string;
    value: string;
}

export interface DemoScript {
    /** Demo slug, or "va-run-of-show". */
    id: string;
    title: string;
    /** True when hand-written; false when derived from card fields. */
    authored: boolean;
    /** Shown on every screen of the presenter view when set. */
    disclaimer?: string;
    setup: string[];
    keyNumbers: KeyNumber[];
    steps: ScriptStep[];
}

export const RUN_OF_SHOW_ID = "va-run-of-show";

export const scriptMinutes = (s: Pick<DemoScript, "steps">): number => s.steps.reduce((n, st) => n + st.minutes, 0);

// ---------------- Authored VA scripts ----------------

const SETUP_COMMON = [
    "Capacity fabriccaplimitlessdatadev is Active (F64). Resume it in the Azure portal if it is paused.",
    "Open the hub on #/va. If it shows \"Sign in with Fabric\", click it once; the KPI strip then shows live.",
    "Open this demo's links (shown on each step) in browser tabs before you start.",
];

const FALLBACK_REPORT = "Report blank: in the workspace, open the semantic model, choose Refresh now, then reload the report.";
const FALLBACK_AGENT = "Data agent slow or wrong: paste the copyable question from this step; if it still fails, fall back to the report.";

interface FlagshipSpec {
    demo: string;
    title: string;
    setupExtra?: string[];
    keyNumbers: KeyNumber[];
    report: { talk: string; click?: string[]; wow?: string; caution?: string; minutes?: number };
    agent: { talk: string; questions: ScriptQuestion[]; fallback?: string; minutes?: number };
    /** Steps shown before the report, for segments that start from source data. */
    intro?: ScriptStep[];
    extra?: ScriptStep[];
}

/** The common VA flagship shape: open the report, then ask the data agent. */
function flagship(s: FlagshipSpec): DemoScript {
    return {
        id: s.demo,
        title: s.title,
        authored: true,
        disclaimer: VA_DISCLAIMER,
        setup: [...SETUP_COMMON, ...(s.setupExtra ?? [])],
        keyNumbers: s.keyNumbers,
        steps: [
            ...(s.intro ?? []),
            {
                id: "report",
                title: "Open the report",
                minutes: s.report.minutes ?? 2,
                talk: s.report.talk,
                click: s.report.click ?? ["Open the report from the button below.", "Walk the first page: headline cards, then the main chart."],
                open: ["Report", "Semantic model"],
                wow: s.report.wow,
                caution: s.report.caution,
                fallback: FALLBACK_REPORT,
            },
            {
                id: "agent",
                title: "Ask the data agent",
                minutes: s.agent.minutes ?? 3,
                talk: s.agent.talk,
                click: ["Open the data agent from the button below.", "Paste each question, then show the SQL the agent ran."],
                open: ["Data agent", "Gold lakehouse"],
                questions: s.agent.questions,
                fallback: s.agent.fallback ?? FALLBACK_AGENT,
            },
            ...(s.extra ?? []),
        ],
    };
}

const claimsDocIntel = flagship({
    demo: "va-claims-document-intelligence",
    title: "Claims Document Intelligence",
    keyNumbers: [
        { label: "Field accuracy", value: "96.9% on 200 forms" },
        { label: "Weakest field", value: "conditions_claimed 80.5%" },
        { label: "Next weakest", value: "signature_date 88%" },
    ],
    intro: [
        {
            id: "forms",
            title: "The claim forms in OneLake",
            minutes: 2,
            talk: "Here is one of the forms: a two-page PDF stamped \"SAMPLE - synthetic\". Two hundred like it sit in OneLake, and every one was generated with an answer key, so extraction accuracy is measured, not assumed.",
            click: [
                "Open the sample claim form (PDF) from the button below.",
                "Open Claim PDFs in OneLake, then Files > input > va_claimsdi > pdfs to show all 200.",
            ],
            open: ["Sample claim form (PDF)", "Claim PDFs in OneLake", "Open workspace"],
        },
        {
            id: "pipeline",
            title: "One pipeline: extract, then score",
            minutes: 2,
            talk: "One Fabric pipeline does the work. Its first notebook sends each PDF to Azure AI Document Intelligence and writes the fields to OneLake; the key comes from Key Vault at run time, never from code. Then bronze, silver and gold notebooks score every field against the answer key.",
            click: [
                "Open the pipeline and show the four activities in order.",
                "Open the extraction notebook and point at the Key Vault and Document Intelligence cells.",
                "Show the last run: its first activity's output says how many PDFs were extracted.",
            ],
            open: ["Pipeline", "Extraction notebook"],
            caution: "Don't run the pipeline live: 200 forms take several minutes. Show the last run instead.",
        },
    ],
    report: {
        talk: "The report leads with field accuracy and confidence, then a human-review queue by invented processing center.",
        click: [
            "Open the extraction quality report from the button below.",
            "Point at overall accuracy, then the weakest fields.",
        ],
        wow: "96.9% field accuracy on 200 forms, with the weak spots named: conditions_claimed 80.5% and signature_date 88%.",
    },
    agent: {
        talk: "The same facts are one question away. The agent answers in plain English and shows the SQL it generated, so the answer can be checked.",
        questions: [
            { target: "Claims DI data agent", text: "What is the overall field extraction accuracy?", answer: "96.85%." },
            { target: "Claims DI data agent", text: "Which field has the lowest extraction accuracy?", answer: "conditions_claimed, 80.5%." },
            { target: "Claims DI data agent", text: "How many forms need human review by processing center?" },
        ],
    },
});

const benefitsAssistant: DemoScript = {
    id: "va-benefits-assistant",
    title: "Benefits Assistant (grounded RAG)",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [
        ...SETUP_COMMON.slice(0, 2),
        "The Foundry agent and Azure AI Search index are outside Fabric: open the agent from the Foundry portal in a tab before you start.",
    ],
    keyNumbers: [{ label: "Policy corpus", value: "40 synthetic policy documents" }],
    steps: [
        {
            id: "ask",
            title: "Ask a policy question",
            minutes: 3,
            talk: "This is a Microsoft Foundry agent that answers only from a synthetic policy corpus in Azure AI Search, and cites the document it used. It also declines questions the corpus does not cover. Ask the first question and point at the citation.",
            click: ["Open the Foundry agent in its tab.", "Paste the first question and wait for the answer.", "Point at the cited sample guide."],
            open: ["Use-case doc"],
            questions: [
                { target: "Benefits assistant", text: "What is the demo processing target for a complete disability compensation request?", answer: "Answered from a cited synthetic guide (checked live)." },
                { target: "Benefits assistant", text: "Which form starts an appeal of a home loan guaranty decision?", answer: "Answered from a cited synthetic guide (checked live)." },
                { target: "Benefits assistant", text: "How many claims are pending and how many are in the backlog right now, by processing center?", answer: "12 centers from the claims data agent via Fabric IQ, e.g. Maplevale 824 pending / 293 backlog, Ravenhaven 351 / 149 (checked live)." },
            ],
            fallback: "Benefits assistant fails: show the saved transcript evidence/va-benefits-assistant/ask_agent.md. Copilot Studio is the documented fallback.",
        },
        {
            id: "ground",
            title: "How it stays grounded",
            minutes: 1,
            talk: "The 40 documents are chunked and pushed into a hybrid keyword, vector and semantic index. Numeric questions can route to the Fabric claims data agent once it is attached as a tool.",
            click: ["Open the use-case doc from the button below.", "Show the architecture section."],
            open: ["Use-case doc"],
        },
    ],
};

const executiveCopilot = flagship({
    demo: "va-executive-copilot",
    title: "Executive Copilot",
    keyNumbers: [
        { label: "Sources", value: "4 gold lakehouses, 4 workspaces" },
        { label: "Backlog", value: "Ravenhaven Regional Processing Center (PA)" },
        { label: "Access", value: "Ashview VA Medical Center (ID) 21.1%" },
        { label: "Budget", value: "Facilities Construction and Renovation 60.9%" },
    ],
    report: {
        talk: "One data agent reads the gold lakehouses of four workspaces in place; nothing is copied. It picks the source whose tables fit the question and names the workspace behind every number. Each flagship keeps its own focused agent; this is the executive front door.",
        click: ["Open the executive copilot agent from the button below.", "Say which four workspaces it reads."],
        wow: "One question spans backlog, access and budget, and each part names its source workspace.",
    },
    agent: {
        talk: "Paste the briefing question. The answer should cover three domains in one reply.",
        questions: [
            {
                target: "Executive copilot",
                text: "Give me a short executive briefing: which processing center has the highest backlog share right now, which facility has the lowest share of appointments within the access standard right now, and which account has the lowest share of its FY25 budget obligated?",
                answer: "Ravenhaven Regional Processing Center (PA); Ashview VA Medical Center (ID) 21.1%, about 64-day new-patient waits; Facilities Construction and Renovation 60.9%, about $1.46B unobligated. Each part names its source workspace.",
            },
            {
                target: "Executive copilot",
                text: "What is the overall field extraction accuracy, and which field is weakest?",
                answer: "96.85%, conditions_claimed 80.5%.",
            },
        ],
        fallback: "Also verified: the FY25 budget question (same seven percentages as the budget agent) and the monthly backlog trend, which answers in text here: pending peaks at 12,783 in Jul 2024; backlog first appears Feb 2024 at 469 and peaks at 4,543 in Nov 2024. " + FALLBACK_AGENT,
    },
});
// The executive copilot has no report of its own: its first step opens the agent only.
executiveCopilot.steps[0] = { ...executiveCopilot.steps[0], id: "frontdoor", title: "The executive front door", open: ["Data agent"], fallback: FALLBACK_AGENT };

const disability = flagship({
    demo: "va-disability-claims-backlog",
    title: "Disability Claims Backlog",
    keyNumbers: [
        { label: "Pending (latest month)", value: "4,619" },
        { label: "Backlog (latest month)", value: "979 (21.2%)" },
        { label: "Completed (all months)", value: "55K" },
        { label: "Worst center", value: "Ravenhaven 351 pending / 149 backlog (42.45%)" },
    ],
    report: {
        talk: "About 60,000 synthetic claims flow through a medallion pipeline into three gold tables; the processing centers are invented. The backlog share climbs through FY24 into FY25 after an eligibility change, then recovers by FY26.",
        click: ["Show the live KPI strip on the hub VA page (4,619 pending).", "Open the report and walk the backlog trend."],
        caution: "4,619 pending and 979 backlog (21.2%) are the latest month; 55K completed is all months. Backlog is pending more than 125 days, a month-end snapshot, never a sum across months.",
    },
    agent: {
        talk: "The agent answers the current backlog by center and which centers take longest to complete a claim.",
        questions: [
            {
                target: "Claims backlog data agent",
                text: "How many claims are pending and how many are in the backlog right now, by processing center?",
                answer: "Worst: Ravenhaven 351 pending / 149 backlog (42.45%); Maplevale 824 / 293.",
            },
            {
                target: "Claims backlog data agent",
                text: "Which processing centers take the longest to complete a claim?",
                answer: "Ravenhaven (PA) 215.4 days, Maplevale (MD) 192.6, Oakford (WI) 145.0, Ravenford (NY) 144.6, Dunecrest (NC) 143.8.",
            },
        ],
        fallback: "Avoid trend questions (\"how did X trend by month\"): the agent answers with a chart file and no text. " + FALLBACK_AGENT,
    },
});

const giBill = flagship({
    demo: "va-gi-bill-education",
    title: "GI Bill Education",
    keyNumbers: [
        { label: "Terms", value: "12, Fall FY24 to Summer FY26" },
        { label: "Peak term", value: "Spring FY26: 8,731 students, $109.2M" },
        { label: "Institutions", value: "150 invented, five types" },
    ],
    report: {
        talk: "150 invented institutions in five types and about 80,000 synthetic student-term enrollments. Online enrollment more than triples across the period while completion differs sharply by institution type. A scatter finds expensive, low-completion schools.",
        caution: "\"80K Enrolled Students\" is student-term enrollments across 12 terms (peak single term 8,731), and \"$13K Avg Payment per Student\" is per student-term. Say \"enrollments\", not \"students\".",
    },
    agent: {
        talk: "The agent ranks the lowest-completion institutions with at least 10 students.",
        questions: [
            {
                target: "GI Bill data agent",
                text: "How many students were enrolled each term and what was paid out?",
                answer: "12 terms, Fall FY24 to Summer FY26; peak Spring FY26 8,731 students / $109.2M; Summer FY26 7,831 / $97.9M.",
            },
            {
                target: "GI Bill data agent",
                text: "Which 10 institutions have the lowest completion rates among those with at least 10 students?",
                answer: "Oakfield Career Institute (SC) 60.4%, Pinewood (ID) 65.38%, Riverwood (VT) 66.5% ... Westton (VA) 79.71%; all for-profit.",
            },
        ],
    },
});

const healthAccess = flagship({
    demo: "va-health-access-wait-times",
    title: "Health Access: Wait Times",
    keyNumbers: [
        { label: "Lowest access share", value: "Ashview VA Medical Center (ID) 21.1% (Sep 2026)" },
        { label: "New-patient wait", value: "Specialty 26.46 d, Primary 18.99 d, Mental Health 17.65 d" },
        { label: "Standards", value: "20 / 20 / 28 days" },
    ],
    report: {
        talk: "About 60,000 synthetic appointments across roughly 170 fictional facilities in 18 fictional networks, FY24 to FY26. Waits split by clinic type and new versus established patients, against a demo standard. Toggle the map to show struggling facilities.",
    },
    agent: {
        talk: "The agent lists the ten facilities with the lowest share within the standard, and averages waits by clinic type.",
        questions: [
            {
                target: "Wait times data agent",
                text: "Which 10 facilities have the lowest share of appointments within the access standard right now?",
                answer: "Sep 2026: Ashview VA Medical Center (ID) 21.1%, Brighthollow Vet Center (TN) 27.3%, Greenhollow Community Clinic (MI) 27.8% ... Birchhill Community Clinic (MS) 68.8%.",
            },
            {
                target: "Wait times data agent",
                text: "What is the average new-patient wait in days by clinic type?",
                answer: "Specialty Care 26.46 days, Primary Care 18.99, Mental Health 17.65 (standards: 20 / 20 / 28 days).",
            },
        ],
    },
});

const communityCare = flagship({
    demo: "va-community-care",
    title: "Health Access: Community Care",
    keyNumbers: [
        { label: "Top eligibility reason", value: "Drive Time 34.4% (13,752)" },
        { label: "Slowest network", value: "Cobalt Community Care 20.9 days" },
        { label: "Cobalt paid within 30 days", value: "75.5%" },
    ],
    report: {
        talk: "About 40,000 synthetic referrals to about 420 fictional community providers in five fictional networks. Each referral carries its eligibility reason, days to appointment, episode cost and claim payment timing. This pairs with the wait-times demo you just showed.",
    },
    agent: {
        talk: "Ask for the eligibility mix, then the slowest provider networks. Slow payment and slow scheduling reinforce each other.",
        questions: [
            {
                target: "Community care data agent",
                text: "What share of referrals does each eligibility reason account for?",
                answer: "Drive Time 34.4% (13,752), Wait Time 29.5% (11,801), Best Medical Interest 20.0% (7,990), Service Not Available 16.1% (6,457).",
            },
            {
                target: "Community care data agent",
                text: "Which provider networks are slowest from referral to appointment?",
                answer: "Cobalt Community Care 20.9 days (and only 75.5% paid within 30 days), then Summit Provider Alliance 12.6, Meridian Care Network 12.3, Harbor Health Collective 11.5, Atlas Health Partners 11.2.",
            },
        ],
    },
});

const pactAct = flagship({
    demo: "va-pact-act-toxic-exposure",
    title: "PACT Act Toxic Exposure Screening",
    keyNumbers: [
        { label: "Post-9/11 positive screens", value: "46.3%" },
        { label: "Vietnam / Gulf War", value: "42.0% / 37.5%" },
        { label: "Top Post-9/11 exposure", value: "burn pits / airborne hazards 2,269 (37.32%)" },
    ],
    report: {
        talk: "A seeded synthetic screening stream across 170 fictional facilities in 18 networks, FY24 to FY26. Positive-screen patterns follow service era by construction. The follow-up gap shows where a positive screen does not lead to care or to a claim.",
    },
    agent: {
        talk: "The agent compares positive-screen rates by era and exposure type.",
        questions: [
            {
                target: "PACT Act data agent",
                text: "What is the positive-screen rate for each service era?",
                answer: "Post-9/11 46.3%, Vietnam 42.0%, Gulf War 37.5%, Peacetime 11.6%, Korea 7.7%.",
            },
            {
                target: "PACT Act data agent",
                text: "Which exposure types drive positive screens for Post-9/11 veterans?",
                answer: "Burn pits / airborne hazards 2,269 (37.32%), Gulf War illness 314, contaminated water 131, radiation 101.",
            },
        ],
        fallback: "If Post-9/11 shows about 11%, the agent has regressed (it once summed a repeated era total): say 46.3% from the report. " + FALLBACK_AGENT,
    },
});

const homelessness = flagship({
    demo: "va-homelessness-hud-vash",
    title: "Homelessness and HUD-VASH Housing",
    keyNumbers: [
        { label: "Lowest voucher utilization", value: "Network 14 65.5%, Network 03 66.0%, Network 09 66.4%" },
        { label: "Other networks", value: "about 90%" },
        { label: "12-month retention", value: "lowest Network 14 69.1%; highest Network 02 93.6%" },
    ],
    report: {
        talk: "The full chain from allocation to 12-month retention, with three strained networks that hold vouchers but struggle to use them. The cohort matrix is blank for recent cohorts because 12 months have not passed.",
        caution: "\"14K Vouchers Allocated\" is the latest month.",
    },
    agent: {
        talk: "The agent ranks networks by voucher utilization and by retention.",
        questions: [
            {
                target: "HUD-VASH data agent",
                text: "Which networks have the lowest voucher utilization?",
                answer: "Network 14 65.5%, Network 03 66.0%, Network 09 66.4% (all others about 90%).",
            },
            {
                target: "HUD-VASH data agent",
                text: "What is the 12-month housing retention rate by network?",
                answer: "Lowest Network 14 69.1%, Network 09 73.9%, Network 03 75.3%; highest Network 02 93.6%.",
            },
        ],
        fallback: "One run of five came back \"failed\" with no answer: just ask again. " + FALLBACK_AGENT,
    },
});

const populationHealth = flagship({
    demo: "va-population-health-synthea",
    title: "Population Health on Synthea",
    keyNumbers: [
        { label: "Patients", value: "2,000 synthetic (746 with a condition)" },
        { label: "HbA1c care gap", value: "38 of 198 living diabetics (19.2%)" },
        { label: "Encounters", value: "112K" },
    ],
    report: {
        talk: "Synthea simulates whole synthetic lives; the converter drops SSN, name and address anyway. The cards show 746 patients with a condition, 38 HbA1c gap patients, a 19.2% HbA1c gap rate and 112K encounters. The chart is one Diabetes bar.",
        wow: "The care-gap worklist: 38 diabetics with no HbA1c test in the last 12 months.",
    },
    agent: {
        talk: "Say it this way: the encounter gap is near zero because Synthea patients are seen about 13 times a year; the HbA1c gap is the worklist.",
        questions: [
            {
                target: "Population health data agent",
                text: "What is the prevalence of each chronic condition group?",
                answer: "Hypertension 19.8%, Diabetes 13.85%, COPD 3.25%, Depression 0.25%, PTSD 0.15% (2,000 synthetic patients).",
            },
            {
                target: "Population health data agent",
                text: "How many diabetic patients have a care gap?",
                answer: "38 diabetics with no HbA1c test in 12 months (38 of 198 living diabetics, 19.2%).",
            },
        ],
    },
});

const cemetery = flagship({
    demo: "va-cemetery-operations",
    title: "Cemetery Operations",
    keyNumbers: [
        { label: "Interments by type", value: "Casketed 4,403, Cremated 3,020, Columbarium 2,952, Memorial Wall 1,625" },
        { label: "Longest lead time", value: "Jademeadow (SC) 11.92 days" },
    ],
    report: {
        talk: "Four operational streams in one lakehouse: interments, markers, grounds audits and capacity, across about 150 invented cemeteries. A mid-FY25 supply surge slows markers everywhere. The 60-day marker target is a demo parameter, not an official standard.",
    },
    agent: {
        talk: "Lead with the interment mix: the lead-time spread is narrow.",
        questions: [
            {
                target: "Cemetery data agent",
                text: "How many interments were there by type?",
                answer: "Casketed 4,403, Cremated 3,020, Columbarium 2,952, Memorial Wall 1,625.",
            },
            {
                target: "Cemetery data agent",
                text: "Which cemeteries have the longest average burial scheduling lead time?",
                answer: "Jademeadow (SC) 11.92 days, Eastwood (RI) 11.87, Northdale (GA) 11.72 ... Grayview (SD) 11.58. The spread is narrow.",
            },
        ],
    },
});

const budget = flagship({
    demo: "va-budget-execution",
    title: "Budget Execution",
    keyNumbers: [
        { label: "Lowest obligated (FY25)", value: "Facilities Construction and Renovation 60.9%" },
        { label: "Largest unobligated (all years)", value: "Facilities Construction and Renovation, about $4.65B" },
        { label: "Enacted", value: "$884bn across FY24-FY26, about $295bn a year" },
    ],
    report: {
        talk: "Seven invented accounts and 2,000 invented contract awards, FY24 to FY26. Obligations are legal commitments; outlays are payments, and the gap between them is the story. The construction account shows Q4 bunching and an outlay lag.",
        caution: "\"$884bn Enacted\" is three fiscal years (FY24-FY26) across all accounts, about $295bn a year.",
    },
    agent: {
        talk: "Keep the word \"summed\" in the second question, or the agent may pick the largest single year.",
        questions: [
            {
                target: "Budget data agent",
                text: "What percent of the enacted budget has been obligated by account for FY25?",
                answer: "Facilities Construction and Renovation 60.9% (lowest), IT Systems 91.2%, Readjustment and Education 92.7%, General Administration 96.8%, Veteran Health Care 98.0%, Community Care 99.5%, Disability Compensation 99.9%.",
            },
            {
                target: "Budget data agent",
                text: "Which account has the largest unobligated balance, summed across all years?",
                answer: "Facilities Construction and Renovation, about $4.65B.",
            },
        ],
        fallback: "If it says \"no FY25 rows\" or shows about 55-60% for most accounts, the agent regressed. " + FALLBACK_AGENT,
    },
});

const itOps: DemoScript = {
    id: "va-it-ops-realtime",
    title: "Real-Time IT Operations",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [
        ...SETUP_COMMON.slice(0, 2),
        "Start the IT-ops producer about 10 minutes before this segment (Entra auth; 30 minutes at 10 events per second). The command and its values are in the private runbook and ids.env.",
        "The Activator rule runs every 5 minutes and the error rate sits around 5-7%, so the Teams card posts within about 5 minutes of starting.",
        "Have the Teams channel va-itops open in a tab.",
    ],
    keyNumbers: [
        { label: "Dashboard refresh", value: "30 seconds" },
        { label: "Alert rule", value: "Error rate above 5%" },
        { label: "Activator cycle", value: "every 5 minutes" },
    ],
    steps: [
        {
            id: "dashboard",
            title: "The live dashboard",
            minutes: 2,
            talk: "Synthetic service-health events flow from an Event Hub through an Eventstream into an Eventhouse. The Real-Time Dashboard refreshes every 30 seconds, and shared KQL functions filter before they aggregate.",
            click: ["Open the Real-Time Dashboard from the button below.", "Point at error rate by service and the degraded services list."],
            open: ["Real-Time Dashboard", "Eventhouse"],
            questions: [
                { target: "KQL / Real-Time Dashboard", text: "Which services are degraded in the last 15 minutes?" },
                { target: "KQL / Real-Time Dashboard", text: "What is the error rate by service per minute?" },
            ],
            fallback: "RTD empty: the producer is not running (see the setup checklist); tiles use the last hour.",
        },
        {
            id: "activator",
            title: "Activator rule",
            minutes: 2,
            talk: "An Activator rule, \"Error rate above 5%\", watches the per-service error rate. When it crosses the line it posts to Teams, with no one watching a screen.",
            click: ["Open the Activator from the button below.", "Show the rule and its condition."],
            open: ["Activator"],
            fallback: "Activator silent: confirm events are flowing (the Events tile rising) and wait one 5-minute cycle. Fallback screenshot: evidence/va-it-ops-realtime/activator_teams_fired.jpg.",
        },
        {
            id: "teams",
            title: "The Teams card",
            minutes: 1,
            talk: "The alert lands in the va-itops channel as a card. The producer is seeded and capped, so a demo run can never stream without bound.",
            click: ["Switch to the Teams tab, channel va-itops.", "Show the card that was posted."],
            wow: "An alert posted to Teams by the data itself.",
            fallback: "Use the fallback screenshot evidence/va-it-ops-realtime/activator_teams_fired.jpg.",
        },
    ],
};

// ---------------- VA platform segments ----------------

const PLATFORM_SETUP = SETUP_COMMON.slice(0, 2);

const actFromReport: DemoScript = {
    id: "va-act-from-the-report",
    title: "Act from the Report",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [
        ...PLATFORM_SETUP,
        "Before the session, reset the worklist: python -m scripts.va_platform.deploy_claims_actions --apply --reseed --data-only (SQL data only; the report and its buttons stay).",
    ],
    keyNumbers: [{ label: "Worklist", value: "600 synthetic claims in a Fabric SQL database" }],
    steps: [
        {
            id: "see",
            title: "See the claim in the report",
            minutes: 2,
            talk: "A claims supervisor is looking at the backlog report and spots a claim that needs attention. Normally that means leaving the report to send an email or open another system.",
            click: ["Open the claims report from the workspace.", "Find a claim on the supervisor page."],
            open: ["Open workspace"],
        },
        {
            id: "act",
            title: "Escalate or reassign with a button",
            minutes: 3,
            talk: "A button on the report runs a Fabric User data function. The function writes the escalation or reassignment to a Fabric SQL database, so the action is stored as data, not as an email.",
            click: ["Click a claim older than 125 days in the worklist.", "Type a reason in Reason or note and press Enter.", "Press Escalate; Request submitted appears.", "Wait about 20 seconds, then Refresh visuals: the claim reads Escalated and Escalated Today is 1."],
            wow: "No one left the report to act.",
            fallback: "If the button does not respond, show the User data function and the SQL table in the workspace and explain the flow from there.",
        },
        {
            id: "update",
            title: "The report updates",
            minutes: 1,
            talk: "The report reads the same SQL database, so the change appears on the page. Analysis and action sit in one governed place on the same capacity.",
            click: ["Refresh the visual.", "Show the claim in its new state."],
        },
    ],
};

const databricksZeroCopy: DemoScript = {
    id: "va-databricks-fabric-zero-copy",
    title: "Databricks + Fabric, Zero Copy",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [
        ...PLATFORM_SETUP,
        "Ask the appeals data agent one question before the session; the first question after a quiet period can fail once.",
    ],
    keyNumbers: [
        { label: "Appeals", value: "24,000 synthetic, engineered in Azure Databricks" },
        { label: "Pending / grant rate", value: "7,506 pending, 35.2% granted" },
        { label: "Slowest offices", value: "Ravenhaven 515.8 days, Maplevale 508.6" },
        { label: "Hearing docket", value: "42.2% granted vs 30.6% direct review" },
    ],
    steps: [
        {
            id: "mirror",
            title: "A catalog mirrored into Fabric",
            minutes: 2,
            talk: "The tables already live in Azure Databricks under Unity Catalog, and they stay there. Mirroring brings the catalog into Fabric as metadata and shortcuts, so nothing is copied. The idea is to keep what you have and add Fabric on top.",
            click: ["Open the mirrored catalog item in the workspace.", "Show the schemas and tables that appeared."],
            open: ["Open workspace"],
        },
        {
            id: "directlake",
            title: "Direct Lake on the same Delta tables",
            minutes: 2,
            talk: "A Direct Lake semantic model and a Power BI report read the same Delta tables in place. There is no import and no second copy to keep in sync.",
            click: ["Open the semantic model.", "Open the report built on it."],
        },
        {
            id: "ask",
            title: "Data agent and Copilot",
            minutes: 2,
            talk: "A data agent and Copilot answer questions over the same tables. Permissions and governance carry through the Fabric item and OneLake security model.",
            click: ["Open the data agent and ask a question.", "Open Copilot on the report and ask for a summary."],
            fallback: "If the agent is slow, stay on the report and show the table lineage instead.",
        },
    ],
};

const knowledgeGraph: DemoScript = {
    id: "va-knowledge-graph",
    title: "VA Knowledge Graph",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [
        ...PLATFORM_SETUP,
        "Before the session, open va_mission_ontology and preview a Facility entity to confirm its binding returns rows.",
    ],
    keyNumbers: [{ label: "Ontology", value: "6 entity types bound to the VA gold tables" }],
    steps: [
        {
            id: "ontology",
            title: "The ontology",
            minutes: 2,
            talk: "The Fabric IQ ontology defines business entities once: facilities, networks, processing centers and programs. It maps onto the existing gold tables as a virtual layer, so no data is copied.",
            click: ["Open the ontology item in the workspace.", "Show the entity types and their relationships."],
            open: ["Open workspace"],
        },
        {
            id: "graph",
            title: "Explore the relationships",
            minutes: 2,
            talk: "Relationships between entities become a graph. Follow a facility to its network and on to the programs it runs.",
            click: ["Open the graph view.", "Select a facility and follow its relationships."],
        },
        {
            id: "agent",
            title: "The ontology agent",
            minutes: 2,
            talk: "The ontology agent answers questions in business terms and uses those relationships to do it.",
            click: ["Open the ontology agent from the ribbon.", "Ask a question about a network and its facilities."],
            fallback: "If the agent is slow, stay on the graph view and walk a relationship by hand.",
        },
    ],
};

const fineGrainedSecurity: DemoScript = {
    id: "va-fine-grained-security",
    title: "Fine-Grained Security",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [
        ...PLATFORM_SETUP,
        "To show enforcement live, add a test user who is not a workspace admin, member or contributor to NetworkAnalystsN14 (row rule) or CareCoordinatorsNoCost (column rule) on VA - Health Access lh_gold. Workspace admins see all rows.",
    ],
    keyNumbers: [
        { label: "Row rule", value: "NetworkAnalystsN14: Network 14 rows only" },
        { label: "Column rule", value: "CareCoordinatorsNoCost: cost columns hidden" },
    ],
    steps: [
        {
            id: "roles",
            title: "Roles defined once on the data",
            minutes: 2,
            talk: "OneLake security roles are defined on the data itself, with row rules and column rules. The security is set once, not once per tool.",
            click: ["Open the lakehouse and choose Manage OneLake security.", "Show a role with a row rule and a column rule."],
            open: ["Open workspace"],
        },
        {
            id: "enforced",
            title: "Enforced in SQL, Spark and Power BI",
            minutes: 3,
            talk: "The same role applies whether the table is read from SQL, from Spark or from Power BI. Two viewers with different roles see different rows and columns from the same table.",
            click: ["Query the table from the SQL endpoint as the restricted user.", "Open the report as the same user.", "Compare with the unrestricted view."],
            wow: "Same table, same role, three engines, three consistent answers.",
            fallback: "If a second identity is not available, show the role definition and a prepared screenshot of both views.",
        },
    ],
};

const redesignedReports: DemoScript = {
    id: "va-redesigned-reports",
    title: "Redesigned Reports",
    authored: true,
    disclaimer: VA_DISCLAIMER,
    setup: [...PLATFORM_SETUP, FALLBACK_REPORT],
    keyNumbers: [{ label: "Reports", value: "10 VA flagships, 3 to 4 pages each, one theme" }],
    steps: [
        {
            id: "theme",
            title: "One theme across the domains",
            minutes: 2,
            talk: "Each report uses one shared theme, so the six domains read as one product family. Layouts lead with the headline measures and then drill into detail.",
            click: ["Open the redesigned report from the workspace.", "Walk the first page, then the detail pages."],
            open: ["Open workspace"],
        },
        {
            id: "nav",
            title: "Navigation and drill-through",
            minutes: 2,
            talk: "Navigation and page structure are consistent from one report to the next: headline cards, a trend, an Azure Map, then why pages with key influencers and a decomposition tree. The reports sit on the same Direct Lake semantic models as before.",
            click: ["Use the page navigator at the top right.", "Click a bar to cross-filter the page, then expand a decomposition tree level."],
        },
    ],
};

export const authoredScripts: Record<string, DemoScript> = Object.fromEntries(
    [
        claimsDocIntel,
        benefitsAssistant,
        executiveCopilot,
        disability,
        giBill,
        healthAccess,
        communityCare,
        pactAct,
        homelessness,
        populationHealth,
        cemetery,
        budget,
        itOps,
        actFromReport,
        databricksZeroCopy,
        knowledgeGraph,
        fineGrainedSecurity,
        redesignedReports,
    ].map((s) => [s.id, s]),
);

// ---------------- Derived scripts ----------------

function truncate(text: string, max: number): string {
    if (text.length <= max) return text;
    const cut = text.slice(0, max).replace(/\s+\S*$/, "");
    return `${cut}…`;
}

/** Builds a usable script from a card's own fields: statusNote, talkingPoints, questions and links. */
export function deriveScript(demo: Demo): DemoScript {
    const primaries = demo.buttons.filter((b) => b.primary).map((b) => b.label);
    const rest = demo.buttons.filter((b) => !b.primary).map((b) => b.label);
    const steps: ScriptStep[] = demo.talkingPoints.map((point, i) => ({
        id: `point-${i + 1}`,
        title: truncate(point.replace(/[.:]$/, ""), 60),
        minutes: 2,
        talk: point,
        click: i === 0 ? ["Open the primary links below.", "Say the point, then show it on screen."] : ["Show this on screen from the links below."],
        open: i === 0 ? (primaries.length ? primaries : rest.slice(0, 2)) : i === demo.talkingPoints.length - 1 ? rest : undefined,
    }));
    if (demo.questions && demo.questions.length > 0) {
        steps.push({
            id: "questions",
            title: "Ask the sample questions",
            minutes: 3,
            talk: "Paste each question into the target below and read the answer out. Show how the answer was produced.",
            click: ["Open the target named on each question.", "Paste the question and wait for the answer."],
            questions: demo.questions.map((q) => ({ target: q.target, text: q.text, answer: q.answer })),
            fallback: "If the answer is slow or off, move on and return to it at the end.",
        });
    }
    if (steps.length === 0) {
        steps.push({ id: "overview", title: "Overview", minutes: 3, talk: demo.pitch, click: ["Open the links below."], open: demo.buttons.map((b) => b.label) });
    }
    const setup = ["Open this demo's links in browser tabs before you start.", ...(demo.status === "ready" ? [] : [demo.statusNote]), ...(demo.tip ? [demo.tip] : [])];
    return {
        id: demo.slug,
        title: demo.title,
        authored: false,
        disclaimer: sections.some((s) => s.disclaimer && s.demos.includes(demo.slug)) ? VA_DISCLAIMER : undefined,
        setup,
        keyNumbers: demo.stats ? [{ label: "Measured", value: demo.stats }] : [],
        steps,
    };
}

/** The script for a demo slug or the VA run of show: the authored one if there is one, else derived. */
export function getScript(id: string): DemoScript | undefined {
    if (id === RUN_OF_SHOW_ID) return runOfShow();
    const authored = authoredScripts[id];
    if (authored) return authored;
    const demo = getDemo(id);
    return demo ? deriveScript(demo) : undefined;
}

// ---------------- VA run of show ----------------

const RUN_SEGMENTS: { label: string; demos: string[] }[] = [
    { label: "Journey 1: A veteran's claim", demos: ["va-claims-document-intelligence", "va-disability-claims-backlog", "va-benefits-assistant"] },
    { label: "Journey 2: A veteran's care", demos: ["va-health-access-wait-times", "va-community-care", "va-pact-act-toxic-exposure", "va-population-health-synthea"] },
    { label: "Real-time IT operations", demos: ["va-it-ops-realtime"] },
    { label: "Executive copilot", demos: ["va-executive-copilot"] },
    {
        label: "The platform underneath (planned until validated)",
        demos: ["va-act-from-the-report", "va-databricks-fabric-zero-copy", "va-knowledge-graph", "va-fine-grained-security", "va-redesigned-reports"],
    },
];

const OPENING: ScriptStep[] = [
    {
        id: "hub",
        title: "The VA page in the hub",
        minutes: 2,
        talk: "Everything today is built on synthetic data. The hub's VA page shows live claims numbers straight from a governed Fabric semantic model, read as the signed-in viewer.",
        click: ["Open the hub on the VA page.", "Point at the live KPI strip: 4,619 pending claims."],
        links: [{ label: "VA Mission page", href: "#/va" }],
        segment: "Opening",
    },
    {
        id: "domains",
        title: "The domain map",
        minutes: 2,
        talk: "Six domains sit under one VA Mission Fabric domain: one workspace per subdomain, each with bronze, silver and gold lakehouses. One OneLake sits underneath all of them.",
        click: ["Scroll to the domain map on the VA page.", "Name the six workspaces."],
        links: [{ label: "Data marketplace", href: "#/va/marketplace" }],
        segment: "Opening",
    },
    {
        id: "governance",
        title: "Governance",
        minutes: 2,
        talk: "Governance is visible in Fabric itself: domains, endorsement and sensitivity labels. The gold lakehouses and semantic models are Certified, and the lakehouses carry a Confidential label.",
        click: ["Open the data marketplace page.", "Show the domain, endorsement and label on a product."],
        links: [{ label: "Data marketplace", href: "#/va/marketplace" }],
        fallback: "Purview is not shown live (the account sits behind a private endpoint): show Fabric domains, endorsement and the domain label instead.",
        segment: "Opening",
    },
];

const CLOSE: ScriptStep = {
    id: "close",
    title: "Close",
    minutes: 2,
    talk: "One governed OneLake, six domains, and every question answered from the data in place. Agents, reports, real-time alerts and actions all sit on the same copy. Everything you saw ran on synthetic data.",
    click: ["Return to the VA page.", "Offer the guided journeys and the data marketplace for follow-up."],
    links: [
        { label: "VA Mission page", href: "#/va" },
        { label: "Data marketplace", href: "#/va/marketplace" },
    ],
    segment: "Close",
};

export function runOfShow(): DemoScript {
    const steps: ScriptStep[] = [...OPENING];
    for (const seg of RUN_SEGMENTS) {
        for (const slug of seg.demos) {
            const sc = authoredScripts[slug];
            for (const st of sc.steps) {
                steps.push({ ...st, id: `${slug}:${st.id}`, title: `${sc.title}: ${st.title}`, demo: slug, segment: seg.label });
            }
        }
    }
    steps.push(CLOSE);
    return {
        id: RUN_OF_SHOW_ID,
        title: "VA Mission: run of show",
        authored: true,
        disclaimer: VA_DISCLAIMER,
        setup: [...SETUP_COMMON, ...itOps.setup.slice(2)],
        keyNumbers: [
            { label: "Pending claims (latest month)", value: "4,619" },
            { label: "Backlog (latest month)", value: "979 (21.2%)" },
            { label: "Field accuracy", value: "96.9% on 200 forms" },
            { label: "Lowest access share", value: "Ashview VA Medical Center (ID) 21.1%" },
        ],
        steps,
    };
}
