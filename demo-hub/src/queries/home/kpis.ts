import query from "./kpis.dax?raw";
import type { ColumnMetadataMap } from "@/lib/to-data-table";

export const homeKpisColumnMetadata: ColumnMetadataMap = {
    "[Row Count]": { name: "RowCount", displayName: "Prescriber-drug rows", format: "#,0" },
    "[Total Drug Cost]": { name: "TotalDrugCost", displayName: "Total drug cost", format: "$#,0" },
    "[Total Claims]": { name: "TotalClaims", displayName: "Total claims", format: "#,0" },
    "[Cost per Claim]": { name: "CostPerClaim", displayName: "Cost per claim", format: "$#,0.00" },
    "[Total Beneficiaries]": { name: "TotalBeneficiaries", displayName: "Beneficiaries", format: "#,0" },
};

/** Headline CMS Part D numbers across all years, live from cms_semantic_model. */
export function homeKpisQuery() {
    return { connection: "cms", query, columnMetadata: homeKpisColumnMetadata };
}
