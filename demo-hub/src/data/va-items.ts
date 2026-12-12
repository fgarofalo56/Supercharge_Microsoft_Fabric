// Curated display metadata for the VA data marketplace, keyed by workspace + item name.
// Ids and deep links are NOT stored here: they come from the tenant catalog (see catalog.ts),
// so an item that is not deployed in this tenant simply does not appear. Synthetic data only.

import { catalogPrefix, workspaces } from "./catalog";

export type VaItemType = "Lakehouse" | "SemanticModel" | "DataAgent" | "Report" | "Eventhouse" | "KQLDashboard" | "Reflex";

/** Curated metadata for one VA item (no ids). */
export interface VaItemMeta {
    workspace: string;
    type: VaItemType;
    /** Fabric item name (the join key to the catalog). */
    itemName: string;
    /** Marketplace product name. */
    name: string;
    description: string;
}

/** A curated item joined to its catalog entry. */
export interface VaItemRecord extends VaItemMeta {
    workspaceId: string;
    id: string;
    /** The catalog's own deep link for the item, when it has one. */
    url?: string | null;
}

export const vaItemMeta: VaItemMeta[] = [
    { workspace: "VA - AI Agents", type: "Lakehouse", itemName: "lh_gold", name: "VA - AI Agents gold lakehouse", description: "Curated gold Delta tables for document-intelligence scores and the tables behind the executive copilot, shared by the model, report and agent." },
    { workspace: "VA - AI Agents", type: "SemanticModel", itemName: "va-claims-document-intelligence_model", name: "Claims Document Intelligence semantic model", description: "Direct Lake semantic model over field-level extraction accuracy and human-review queue for synthetic claim intake forms." },
    { workspace: "VA - AI Agents", type: "Report", itemName: "va-claims-document-intelligence_report", name: "Claims Document Intelligence report", description: "Power BI report on field-level extraction accuracy and human-review queue for synthetic claim intake forms." },
    { workspace: "VA - AI Agents", type: "DataAgent", itemName: "va-claims-document-intelligence_data_agent", name: "Claims Document Intelligence data agent", description: "Data agent that answers plain-English questions on field-level extraction accuracy and human-review queue for synthetic claim intake forms, over the gold tables." },
    { workspace: "VA - AI Agents", type: "DataAgent", itemName: "va_executive_copilot", name: "Executive copilot", description: "One data agent over four flagship gold lakehouses: claims backlog, health access, budget execution and document intelligence." },
    { workspace: "VA - Benefits", type: "Lakehouse", itemName: "lh_gold", name: "VA - Benefits gold lakehouse", description: "Curated gold Delta tables for disability claims backlog and GI Bill tables, shared by the model, report and agent." },
    { workspace: "VA - Benefits", type: "SemanticModel", itemName: "va-disability-claims-backlog_model", name: "Disability Claims Backlog semantic model", description: "Direct Lake semantic model over pending and backlogged disability claims by invented processing center." },
    { workspace: "VA - Benefits", type: "SemanticModel", itemName: "va-gi-bill-education_model", name: "GI Bill Education semantic model", description: "Direct Lake semantic model over GI Bill enrollment, payments and institution completion rates by term." },
    { workspace: "VA - Benefits", type: "Report", itemName: "va-disability-claims-backlog_report", name: "Disability Claims Backlog report", description: "Power BI report on pending and backlogged disability claims by invented processing center." },
    { workspace: "VA - Benefits", type: "Report", itemName: "va-gi-bill-education_report", name: "GI Bill Education report", description: "Power BI report on GI Bill enrollment, payments and institution completion rates by term." },
    { workspace: "VA - Benefits", type: "DataAgent", itemName: "va-disability-claims-backlog_data_agent", name: "Disability Claims Backlog data agent", description: "Data agent that answers plain-English questions on pending and backlogged disability claims by invented processing center, over the gold tables." },
    { workspace: "VA - Benefits", type: "DataAgent", itemName: "va-gi-bill-education_data_agent", name: "GI Bill Education data agent", description: "Data agent that answers plain-English questions on GI Bill enrollment, payments and institution completion rates by term, over the gold tables." },
    { workspace: "VA - Health Access", type: "Lakehouse", itemName: "lh_gold", name: "VA - Health Access gold lakehouse", description: "Curated gold Delta tables for wait-time and community care tables, shared by the model, report and agent." },
    { workspace: "VA - Health Access", type: "SemanticModel", itemName: "va-community-care_model", name: "Community Care semantic model", description: "Direct Lake semantic model over community care referrals, eligibility reasons and provider-network speed from referral to appointment." },
    { workspace: "VA - Health Access", type: "SemanticModel", itemName: "va-health-access-wait-times_model", name: "Health Access and Wait Times semantic model", description: "Direct Lake semantic model over appointment wait times and the share seen within the access standard, by facility and clinic type." },
    { workspace: "VA - Health Access", type: "Report", itemName: "va-community-care_report", name: "Community Care report", description: "Power BI report on community care referrals, eligibility reasons and provider-network speed from referral to appointment." },
    { workspace: "VA - Health Access", type: "Report", itemName: "va-health-access-wait-times_report", name: "Health Access and Wait Times report", description: "Power BI report on appointment wait times and the share seen within the access standard, by facility and clinic type." },
    { workspace: "VA - Health Access", type: "DataAgent", itemName: "va-community-care_data_agent", name: "Community Care data agent", description: "Data agent that answers plain-English questions on community care referrals, eligibility reasons and provider-network speed from referral to appointment, over the gold tables." },
    { workspace: "VA - Health Access", type: "DataAgent", itemName: "va-health-access-wait-times_data_agent", name: "Health Access and Wait Times data agent", description: "Data agent that answers plain-English questions on appointment wait times and the share seen within the access standard, by facility and clinic type, over the gold tables." },
    { workspace: "VA - Health Programs", type: "Lakehouse", itemName: "lh_gold", name: "VA - Health Programs gold lakehouse", description: "Curated gold Delta tables for PACT Act, HUD-VASH and population health tables, shared by the model, report and agent." },
    { workspace: "VA - Health Programs", type: "SemanticModel", itemName: "va-homelessness-hud-vash_model", name: "Homelessness and HUD-VASH semantic model", description: "Direct Lake semantic model over HUD-VASH voucher utilization and 12-month housing retention by network." },
    { workspace: "VA - Health Programs", type: "SemanticModel", itemName: "va-pact-act-toxic-exposure_model", name: "PACT Act Toxic Exposure semantic model", description: "Direct Lake semantic model over PACT Act toxic-exposure screening results by service era and exposure type." },
    { workspace: "VA - Health Programs", type: "SemanticModel", itemName: "va-population-health-synthea_model", name: "Population Health on Synthea semantic model", description: "Direct Lake semantic model over chronic-condition prevalence and care gaps across 2,000 synthetic patients." },
    { workspace: "VA - Health Programs", type: "Report", itemName: "va-homelessness-hud-vash_report", name: "Homelessness and HUD-VASH report", description: "Power BI report on HUD-VASH voucher utilization and 12-month housing retention by network." },
    { workspace: "VA - Health Programs", type: "Report", itemName: "va-pact-act-toxic-exposure_report", name: "PACT Act Toxic Exposure report", description: "Power BI report on PACT Act toxic-exposure screening results by service era and exposure type." },
    { workspace: "VA - Health Programs", type: "Report", itemName: "va-population-health-synthea_report", name: "Population Health on Synthea report", description: "Power BI report on chronic-condition prevalence and care gaps across 2,000 synthetic patients." },
    { workspace: "VA - Health Programs", type: "DataAgent", itemName: "va-homelessness-hud-vash_data_agent", name: "Homelessness and HUD-VASH data agent", description: "Data agent that answers plain-English questions on HUD-VASH voucher utilization and 12-month housing retention by network, over the gold tables." },
    { workspace: "VA - Health Programs", type: "DataAgent", itemName: "va-pact-act-toxic-exposure_data_agent", name: "PACT Act Toxic Exposure data agent", description: "Data agent that answers plain-English questions on PACT Act toxic-exposure screening results by service era and exposure type, over the gold tables." },
    { workspace: "VA - Health Programs", type: "DataAgent", itemName: "va-population-health-synthea_data_agent", name: "Population Health on Synthea data agent", description: "Data agent that answers plain-English questions on chronic-condition prevalence and care gaps across 2,000 synthetic patients, over the gold tables." },
    { workspace: "VA - Memorial", type: "Lakehouse", itemName: "lh_gold", name: "VA - Memorial gold lakehouse", description: "Curated gold Delta tables for cemetery operations tables, shared by the model, report and agent." },
    { workspace: "VA - Memorial", type: "SemanticModel", itemName: "va-cemetery-operations_model", name: "Cemetery Operations semantic model", description: "Direct Lake semantic model over interments by type and burial scheduling lead time by cemetery." },
    { workspace: "VA - Memorial", type: "Report", itemName: "va-cemetery-operations_report", name: "Cemetery Operations report", description: "Power BI report on interments by type and burial scheduling lead time by cemetery." },
    { workspace: "VA - Memorial", type: "DataAgent", itemName: "va-cemetery-operations_data_agent", name: "Cemetery Operations data agent", description: "Data agent that answers plain-English questions on interments by type and burial scheduling lead time by cemetery, over the gold tables." },
    { workspace: "VA - Enterprise", type: "Lakehouse", itemName: "lh_gold", name: "VA - Enterprise gold lakehouse", description: "Curated gold Delta tables for budget execution tables, shared by the model, report and agent." },
    { workspace: "VA - Enterprise", type: "SemanticModel", itemName: "va-budget-execution_model", name: "Budget Execution semantic model", description: "Direct Lake semantic model over enacted budget, obligations and unobligated balances by account and fiscal year." },
    { workspace: "VA - Enterprise", type: "Report", itemName: "va-budget-execution_report", name: "Budget Execution report", description: "Power BI report on enacted budget, obligations and unobligated balances by account and fiscal year." },
    { workspace: "VA - Enterprise", type: "DataAgent", itemName: "va-budget-execution_data_agent", name: "Budget Execution data agent", description: "Data agent that answers plain-English questions on enacted budget, obligations and unobligated balances by account and fiscal year, over the gold tables." },
    { workspace: "VA - Enterprise", type: "Eventhouse", itemName: "eh_va_itops", name: "IT operations eventhouse", description: "Synthetic service-health events streamed from an Event Hub through an Eventstream, queryable with KQL." },
    { workspace: "VA - Enterprise", type: "KQLDashboard", itemName: "rtd_va_itops", name: "IT operations Real-Time dashboard", description: "Live service health and error rate by service, refreshing every 30 seconds." },
    { workspace: "VA - Enterprise", type: "Reflex", itemName: "act_va_itops", name: "IT operations Activator rule", description: "Posts a Teams card when a service error rate goes above 5%." },
];

/** Joins curated metadata to a catalog; items the catalog does not list are dropped. */
export function buildVaItemRecords(
    workspaces: ReadonlyArray<{ name: string; id: string; items: ReadonlyArray<{ type: string; name: string; id: string; url?: string | null }> }>,
    meta: VaItemMeta[] = vaItemMeta,
    prefix = "",
): VaItemRecord[] {
    const out: VaItemRecord[] = [];
    for (const entry of meta) {
        const ws =
            workspaces.find((w) => w.name === entry.workspace) ??
            (prefix ? workspaces.find((w) => w.name === `${prefix}${entry.workspace}`) : undefined);
        const item = ws?.items.find((i) => i.type === entry.type && i.name === entry.itemName);
        if (ws && item) out.push({ ...entry, workspaceId: ws.id, id: item.id, url: item.url });
    }
    return out;
}

/** The curated items that exist in the bundled tenant catalog. */
export const vaItemRecords: VaItemRecord[] = buildVaItemRecords(workspaces, vaItemMeta, catalogPrefix());
