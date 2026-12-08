import query from "./kpis.dax?raw";
import type { ColumnMetadataMap } from "@/lib/to-data-table";

/** The VA model the KPI strip reads, as named by the use-case manifest deploy. */
export const VA_KPI_SOURCE = {
    workspace: "VA - Benefits",
    model: "va-disability-claims-backlog_model",
} as const;

export const vaKpisColumnMetadata: ColumnMetadataMap = {
    "[Pending Claims]": { name: "PendingClaims", displayName: "Pending claims", format: "#,0" },
    "[Backlog Claims]": { name: "BacklogClaims", displayName: "Backlog (over 125 days)", format: "#,0" },
    "[Backlog %]": { name: "BacklogPct", displayName: "Backlog share", format: "0.0%" },
    "[Claims Completed]": { name: "ClaimsCompleted", displayName: "Claims completed", format: "#,0" },
    "[Avg Days to Complete]": { name: "AvgDaysToComplete", displayName: "Avg days to complete", format: "0.0" },
};

/** Synthetic disability-claims headline numbers, live from va-disability-claims-backlog_model. */
export function vaKpisQuery() {
    return { connection: "va", query, columnMetadata: vaKpisColumnMetadata };
}
