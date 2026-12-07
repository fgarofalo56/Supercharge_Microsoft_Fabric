---
hero: assets/heroes/best-practices.svg
hero_alt: "Best practice — SQL Audit Logs & Compliance"
type: deep-dive
---
# 🔒 SQL Audit Logs & Compliance

<div align="center" markdown>

**Immutable Audit Trails for Regulated Workloads**

![Category](https://img.shields.io/badge/Category-Compliance-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.1.0 (audit flow corrected against Microsoft Learn)

---

## 🎯 Overview

> **Correction (2026-12-04).** Earlier versions of this page described a flow in which diagnostic settings on the Fabric capacity route SQL audit events to Azure Log Analytics (`FabricSQLAuditLogs` table, capacity-level enablement, 2-5 minute latency, 730-day native retention). That flow is not documented. Microsoft Learn describes SQL audit logs as **encrypted files stored in OneLake**, turned **off by default** and enabled **per item**, queried with T-SQL. The sections below were rewritten to the documented flow. The KQL examples are retained as patterns over an **Eventhouse table that you load yourself** from the audit files; they no longer claim a built-in Log Analytics table.

SQL audit logs are generally available for the Fabric Data Warehouse and its SQL analytics endpoint ([SQL audit logs in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/sql-audit-logs)) and for SQL database in Fabric ([Auditing for SQL database in Fabric](https://learn.microsoft.com/fabric/database/sql/auditing)). They record database events such as authentication attempts, access-control and permission changes, data access and modification, and schema changes, so compliance teams can answer **who did what, when, and how**.

### What Gets Captured

Audit records are written for the **action groups you select**, not for every statement by default. The Warehouse portal maps friendly names to SQL audit action groups, for example Object Was Accessed (`DATABASE_OBJECT_ACCESS_GROUP`), Object Was Changed (`DATABASE_OBJECT_CHANGE_GROUP`), Object Permission Was Changed (`DATABASE_OBJECT_PERMISSION_CHANGE_GROUP`), User Failed To Log In (`FAILED_DATABASE_AUTHENTICATION_GROUP`), User Logged In (`SUCCESSFUL_DATABASE_AUTHENTICATION_GROUP`), Batch Was Completed (`BATCH_COMPLETED_GROUP`) and Audit Was Changed (`AUDIT_CHANGE_GROUP`). SQL database in Fabric offers *Audit everything* (the default), preconfigured scenarios (Permission Changes and Login Attempts, Data Reads and Writes, Schema Changes), custom action groups, and a T-SQL predicate to exclude events (for example `WHERE statement NOT LIKE '%select%'`).

| Field returned by `sys.fn_get_audit_file_v2` (selection) | Meaning |
|---|---|
| `event_time` | UTC time of the event |
| `action_id`, `succeeded` | What happened and whether it succeeded |
| `server_principal_name`, `database_principal_name` | Who did it |
| `schema_name`, `object_name`, `statement` | What it touched, with the statement text |
| `client_ip`, `application_name` | Where it came from |
| `affected_rows`, `duration_milliseconds` | Size and cost of the operation |

Statement text can contain sensitive literals when dynamic SQL concatenates values into the statement; avoid building sensitive statements that way, and restrict access to the audit files.

### Why It Matters

Regulated industries face strict audit requirements. Casino gaming operations must demonstrate who accessed CTR, SAR, and W-2G data and when. Federal agencies operating under FISMA and FedRAMP need continuous audit logging with defined retention periods. Healthcare workloads governed by HIPAA require six-year log retention with PHI access tracking. SQL audit logs supply the telemetry; you still own retention beyond the item lifecycle, review procedures and access control.

> **Note:** SQL audit logs complement, but do not replace, Microsoft Purview governance and sensitivity labels. Use both together for defense-in-depth compliance. This page describes controls, not a compliance certification.

---

## 🏗️ Architecture

Warehouse and SQL analytics endpoint audit events are written as `.XEL` files to the **Audit folder of the item in OneLake**; SQL database in Fabric writes to `Audit/sqldbauditlogs/` under the item. You can read them with T-SQL, open or copy them with SSMS, OneLake file explorer or Azure Storage Explorer, and (by your own pipeline) load them into an Eventhouse or lakehouse for KQL, alerting and dashboards.

```mermaid
flowchart LR
    subgraph Fabric["Microsoft Fabric"]
        A[Warehouse]
        B[SQL database]
        C[Lakehouse SQL endpoint]
    end

    subgraph Store["OneLake Audit folder (.XEL)"]
        D[Encrypted audit files]
    end

    subgraph Analysis["Your monitoring layer"]
        E[sys.fn_get_audit_file_v2 T-SQL]
        F[Scheduled load to Eventhouse table]
        G[KQL queries and Activator alerts]
        H[Power BI dashboards]
    end

    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
```

### Log Flow Detail

1. **Enable** -- Auditing is **off by default** and is turned on per item by someone with the **Audit queries** permission (Warehouse; workspace Admins have it by default and others can be granted it in the share dialog) or the workspace Contributor role or `ALTER ANY DATABASE AUDIT` (SQL database).
2. **Generation and storage** -- Events for the selected action groups are written to the item's Audit folder in OneLake, encrypted at rest. For the SQL analytics endpoint, DML statements are not captured and the folder is not accessible; audit is not available for the default workspace item or warehouse snapshots. Under very high load the feature may let transactions proceed without recording every event.
3. **Access** -- Workspace Admins, Members, Contributors and Viewers with Read All can browse the Warehouse Audit folder. Grant `VIEW DATABASE SECURITY AUDIT` to let a person query the logs with T-SQL without workspace admin roles; it does not give file access or the ability to change the audit configuration.
4. **Retention** -- SQL database audit data is retained indefinitely unless you set a retention period, and it is scoped to the item lifecycle: deleting the item deletes its audit logs. Copy the files (AzCopy, SSDT, a pipeline) to a separate lakehouse or storage account when you need retention independent of the item. After a restore the settings remain but auditing must be re-enabled (Manage SQL auditing > Save).
5. **Cost** -- Warehouse audit logging can increase storage cost depending on the events recorded, so enable only the required action groups. Writing SQL database audit logs to OneLake currently carries no extra charge and counts toward the capacity's OneLake storage.

---

## ⚙️ Configuration

Walkthrough (not executed in Fabric): [Monitoring and audit](../tutorials/capability-refresh/operations/05-monitoring-and-audit/README.md). Coverage rows: `ops-sql-audit-logs-warehouse`, `ops-sql-database-auditing`.

### Step 1: Enable auditing on the item

- **Warehouse or SQL analytics endpoint:** follow [How to configure SQL audit logs in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/configure-sql-audit-logs) with a user who has the Audit queries permission; pick only the action groups the control requires.
- **SQL database in Fabric:** open the database, **Security** tab > **Manage SQL auditing** > **Save Events to SQL Audit Logs**, choose *Audit everything* or a narrower scenario, optionally set retention and a predicate, then **Save**. The REST API can manage the same settings across a workspace.

### Step 2: Plan retention outside the item

| Tier | Retention | Purpose | Where it lives |
|------|-----------|---------|----------------|
| **Hot** | 90 days | Active investigation, alerting | Audit folder plus an Eventhouse table you load |
| **Warm** | 365 days | Quarterly compliance reviews, trend analysis | Lakehouse or Eventhouse copy |
| **Cold** | 7-10 years | Regulatory archive (CTR/SAR/HIPAA) | Copy to a Storage Account (Cool/Archive tier) that outlives the item |

The retention periods are design targets taken from the regulatory references below; Fabric itself offers only an optional retention period on the audit configuration (Warehouse: years, months and days, default unlimited; SQL database: retained indefinitely by default) and keeps the logs for the life of the item.

### Step 3: Verify auditing is active

Run a test statement as a non-admin test user, then query the Audit folder:

```sql
-- Warehouse and SQL database in Fabric both use this folder shape
-- (workspace and item GUIDs come from the portal URL).
SELECT TOP 10 event_time, server_principal_name, action_id, succeeded, object_name, statement
FROM sys.fn_get_audit_file_v2(
    'https://onelake.blob.fabric.microsoft.com/<workspace-id>/<item-id>/Audit/sqldbauditlogs/',
    DEFAULT, DEFAULT, DEFAULT, DEFAULT)
ORDER BY event_time DESC;
```

Role-negative checks: a user **without** the Audit queries permission cannot enable or query audit logs; a user with only `VIEW DATABASE SECURITY AUDIT` can query but cannot open the files or change the configuration.

### Optional: shape audit rows for KQL

To reuse the KQL patterns below, load the T-SQL result into an Eventhouse table (here `SqlAuditRaw`, a name you choose) with a scheduled pipeline, then expose it through a function that renames the columns and derives an action type:

```kql
.create-or-alter function SqlAuditEvents() {
    SqlAuditRaw
    | extend TimeGenerated = event_time,
             UserName = server_principal_name,
             ObjectName = object_name,
             Statement = statement,
             ClientIp = client_ip,
             ApplicationName = application_name,
             RowsAffected = affected_rows,
             DurationMs = duration_milliseconds,
             ActionType = case(
                 action_id == "LGIF", "LOGIN_FAILED",
                 toupper(extract(@"^\s*(\w+)", 1, statement)))
}
```

`LGIF` is the SQL Server audit code for a failed login; confirm the codes your audit groups emit in your own tenant before relying on the classification. The queries that follow use `SqlAuditEvents()`.

---

## 🔍 KQL Audit Queries

These patterns run against the `SqlAuditEvents()` function defined in the Configuration section, which sits over an Eventhouse table that you load from the OneLake audit files. Column names (`TimeGenerated`, `UserName`, `ActionType`, ...) come from that function, not from a built-in Fabric table.

### Failed Login Attempts

Detect brute-force attempts or misconfigured service principals by monitoring failed authentication events.

```kql
// Failed logins in the last 24 hours, grouped by user and source IP
SqlAuditEvents()
| where TimeGenerated > ago(24h)
| where ActionType == "LOGIN_FAILED"
| summarize
    failure_count = count(),
    first_attempt = min(TimeGenerated),
    last_attempt = max(TimeGenerated),
    distinct_ips = dcount(ClientIp)
    by UserName
| where failure_count > 5
| order by failure_count desc
```

### DDL Changes (Schema Modifications)

Track all structural changes to tables, views, and stored procedures for change management compliance.

```kql
// All DDL statements in the last 7 days
SqlAuditEvents()
| where TimeGenerated > ago(7d)
| where ActionType in ("CREATE", "ALTER", "DROP", "RENAME")
| project
    TimeGenerated,
    UserName,
    ActionType,
    ObjectName,
    Statement = substring(Statement, 0, 500),
    ClientIp,
    ApplicationName
| order by TimeGenerated desc
```

### Bulk Data Export Detection

Identify large SELECT queries that may indicate unauthorized data exfiltration.

```kql
// Queries returning more than 10,000 rows in the last 24 hours
SqlAuditEvents()
| where TimeGenerated > ago(24h)
| where ActionType == "SELECT"
| where RowsAffected > 10000
| project
    TimeGenerated,
    UserName,
    ObjectName,
    RowsAffected,
    DurationMs,
    Statement = substring(Statement, 0, 300),
    ClientIp,
    ApplicationName
| order by RowsAffected desc
```

### Permission Changes

Monitor GRANT, REVOKE, and DENY statements that alter access control.

```kql
// Permission modifications in the last 30 days
SqlAuditEvents()
| where TimeGenerated > ago(30d)
| where ActionType in ("GRANT", "REVOKE", "DENY")
| project
    TimeGenerated,
    UserName,
    ActionType,
    Statement = substring(Statement, 0, 500),
    ObjectName,
    ClientIp
| order by TimeGenerated desc
```

### Off-Hours Access Detection

Flag queries executed outside normal business hours, which may indicate unauthorized access or compromised credentials.

```kql
// Queries executed between 10 PM and 6 AM UTC on weekdays, or anytime on weekends
SqlAuditEvents()
| where TimeGenerated > ago(7d)
| extend HourOfDay = datetime_part("hour", TimeGenerated)
| extend DayOfWeek = dayofweek(TimeGenerated) / 1d
| where (HourOfDay < 6 or HourOfDay >= 22)        // Off-hours
    or (DayOfWeek == 0 or DayOfWeek == 6)          // Weekends
| where ActionType in ("SELECT", "INSERT", "UPDATE", "DELETE")
| summarize
    query_count = count(),
    tables_accessed = dcount(ObjectName),
    total_rows = sum(RowsAffected)
    by UserName, ClientIp
| where query_count > 3
| order by query_count desc
```

---

## 🎰 Casino Compliance Monitoring

### CTR/SAR Table Access Auditing

Currency Transaction Reports and Suspicious Activity Reports contain highly sensitive financial data. Every access to these tables must be logged and reviewed.

```kql
// All access to CTR and SAR tables in the last 24 hours
SqlAuditEvents()
| where TimeGenerated > ago(24h)
| where ObjectName has_any ("ctr_", "sar_", "currency_transaction", "suspicious_activity")
| project
    TimeGenerated,
    UserName,
    ActionType,
    ObjectName,
    RowsAffected,
    Statement = substring(Statement, 0, 300),
    ClientIp,
    ApplicationName
| order by TimeGenerated desc
```

### W-2G Data Access Tracking

W-2G forms contain player SSN and payout information. Track who accesses this data and flag non-compliance personnel.

```kql
// W-2G table access by non-compliance users
let compliance_users = dynamic(["svc-compliance@", "compliance-analyst@", "bsa-officer@"]);
SqlAuditEvents()
| where TimeGenerated > ago(7d)
| where ObjectName has_any ("w2g", "jackpot_report", "tax_form")
| where not(UserName has_any (compliance_users))
| project
    TimeGenerated,
    UserName,
    ActionType,
    ObjectName,
    RowsAffected,
    Statement = substring(Statement, 0, 300),
    ClientIp
| order by TimeGenerated desc
```

### PII Query Detection

Detect queries that SELECT columns containing personally identifiable information such as SSN, date of birth, or full name from player tables.

```kql
// Queries accessing PII columns in the last 7 days
SqlAuditEvents()
| where TimeGenerated > ago(7d)
| where ActionType == "SELECT"
| where Statement has_any ("ssn", "social_security", "date_of_birth", "dob", "full_name", "player_name", "card_number")
| where ObjectName has_any ("player", "patron", "customer", "w2g", "ctr")
| project
    TimeGenerated,
    UserName,
    ObjectName,
    Statement = substring(Statement, 0, 400),
    RowsAffected,
    ClientIp,
    ApplicationName
| order by TimeGenerated desc
```

### Compliance Officer Dashboard Summary

Aggregate query for a daily compliance review dashboard.

```kql
// Daily compliance access summary
SqlAuditEvents()
| where TimeGenerated > ago(24h)
| where ObjectName has_any ("ctr_", "sar_", "w2g", "player_exclusion", "mics_audit")
| summarize
    total_queries = count(),
    distinct_users = dcount(UserName),
    total_rows_accessed = sum(RowsAffected),
    select_count = countif(ActionType == "SELECT"),
    modify_count = countif(ActionType in ("INSERT", "UPDATE", "DELETE")),
    ddl_count = countif(ActionType in ("CREATE", "ALTER", "DROP"))
    by ObjectName
| order by total_queries desc
```

---

## 🏛️ Federal Agency Audit Requirements

### HIPAA Audit Requirements (Tribal Healthcare)

HIPAA requires covered entities to maintain audit logs for **six years** with complete PHI access tracking.

| HIPAA Control | Requirement | SQL Audit Log Coverage |
|---------------|-------------|----------------------|
| §164.312(b) | Audit controls -- record and examine activity | Full T-SQL statement capture |
| §164.308(a)(1)(ii)(D) | Review audit logs regularly | KQL scheduled queries + dashboards |
| §164.312(c)(1) | Integrity -- protect data from improper alteration | DDL change tracking, DML audit |
| §164.312(d) | Person or entity authentication | User identity captured per event |
| §164.530(j) | Retain documentation for 6 years | Archive copy with 6-year retention outside the item lifecycle |

```kql
// PHI access audit for HIPAA compliance
SqlAuditEvents()
| where TimeGenerated > ago(24h)
| where ObjectName has_any ("patient", "clinical", "diagnosis", "prescription", "phi_", "healthcare")
| extend AccessCategory = case(
    ActionType == "SELECT", "Read",
    ActionType in ("INSERT", "UPDATE"), "Write",
    ActionType == "DELETE", "Delete",
    ActionType in ("CREATE", "ALTER", "DROP"), "Schema Change",
    "Other"
)
| project
    TimeGenerated,
    UserName,
    AccessCategory,
    ObjectName,
    RowsAffected,
    Statement = substring(Statement, 0, 300),
    ClientIp,
    ApplicationName
| order by TimeGenerated desc
```

### FedRAMP AU Controls

FedRAMP Moderate and High baselines define specific audit logging requirements under the AU (Audit and Accountability) control family.

| FedRAMP Control | Description | Implementation |
|----------------|-------------|----------------|
| **AU-2** | Auditable events defined | All T-SQL actions captured by default |
| **AU-3** | Content of audit records | Timestamp, user, action, object, statement, IP |
| **AU-4** | Audit storage capacity | Audit folder size in OneLake + cold-tier archive copy for capacity planning |
| **AU-5** | Response to audit processing failures | Data Activator alert on log ingestion gaps |
| **AU-6** | Audit review, analysis, reporting | Scheduled KQL queries + Power BI dashboards |
| **AU-7** | Audit reduction and report generation | KQL summarize/project for focused reports |
| **AU-9** | Protection of audit information | OneLake permissions on the Audit folder, immutable storage for the archive copy |
| **AU-11** | Audit record retention | Minimum 90 days hot, 1 year total, 3+ years archive |
| **AU-12** | Audit generation | Automatic, non-suppressible at the capacity level |

### FISMA Audit Logging

FISMA requires federal information systems to generate, protect, and retain audit records sufficient to reconstruct security-relevant events.

```kql
// FISMA-compliant security event summary (weekly report)
SqlAuditEvents()
| where TimeGenerated > ago(7d)
| extend EventCategory = case(
    ActionType == "LOGIN_FAILED", "Authentication Failure",
    ActionType in ("GRANT", "REVOKE", "DENY"), "Access Control Change",
    ActionType in ("CREATE", "ALTER", "DROP"), "Configuration Change",
    ActionType == "DELETE", "Data Deletion",
    ActionType in ("SELECT", "INSERT", "UPDATE"), "Data Access",
    "Other"
)
| summarize
    event_count = count(),
    distinct_users = dcount(UserName),
    distinct_objects = dcount(ObjectName)
    by EventCategory
| order by event_count desc
```

---

## 📊 Retention Policies

### Retention Matrix

| Data Type | Hot Retention | Warm Retention | Cold Archive | Regulatory Basis | Storage Tier |
|-----------|--------------|----------------|--------------|-----------------|--------------|
| General query logs | 30 days | 90 days | 1 year | Internal policy | Copied archive → Cool |
| Casino compliance (CTR/SAR) | 90 days | 1 year | **10 years** | 31 CFR 1010.306 (BSA) | Copied archive → Archive |
| W-2G tax records | 90 days | 1 year | **7 years** | IRS record retention | Copied archive → Archive |
| Casino gaming (NIGC MICS) | 90 days | 1 year | **5 years** | NIGC MICS standards | Copied archive → Cool |
| HIPAA/PHI access | 90 days | 1 year | **6 years** | 45 CFR §164.530(j) | Copied archive → Archive |
| FedRAMP (Moderate) | 90 days | 1 year | **3 years** | FedRAMP AU-11 | Copied archive → Cool |
| FedRAMP (High) | 90 days | 1 year | **7 years** | FedRAMP AU-11 (High) | Copied archive → Archive |
| FISMA (Moderate) | 90 days | 1 year | **3 years** | NIST SP 800-53 AU-11 | Copied archive → Cool |
| 42 CFR Part 2 (SUD) | 90 days | 1 year | **6 years** | 42 CFR Part 2 | Copied archive → Archive |

### Lifecycle Management Policy

```json
{
  "rules": [
    {
      "name": "sql-audit-hot-to-cool",
      "type": "Lifecycle",
      "definition": {
        "actions": {
          "baseBlob": {
            "tierToCool": { "daysAfterCreationGreaterThan": 90 }
          }
        },
        "filters": {
          "blobTypes": ["blockBlob"],
          "prefixMatch": ["sql-audit-logs/"]
        }
      }
    },
    {
      "name": "sql-audit-cool-to-archive",
      "type": "Lifecycle",
      "definition": {
        "actions": {
          "baseBlob": {
            "tierToArchive": { "daysAfterCreationGreaterThan": 365 }
          }
        },
        "filters": {
          "blobTypes": ["blockBlob"],
          "prefixMatch": ["sql-audit-logs/"]
        }
      }
    },
    {
      "name": "sql-audit-delete-after-10-years",
      "type": "Lifecycle",
      "definition": {
        "actions": {
          "baseBlob": {
            "delete": { "daysAfterCreationGreaterThan": 3650 }
          }
        },
        "filters": {
          "blobTypes": ["blockBlob"],
          "prefixMatch": ["sql-audit-logs/compliance/"]
        }
      }
    }
  ]
}
```

> **Tip:** Use separate blob prefixes for compliance-regulated logs (`sql-audit-logs/compliance/`) and general logs (`sql-audit-logs/general/`) so lifecycle policies can apply different retention periods.

---

## 🔔 Alerting Integration

### Data Activator Triggers

Configure Data Activator Reflex items to trigger automated responses when audit log patterns indicate suspicious or non-compliant activity.

```mermaid
flowchart TD
    A[SqlAuditEvents] --> B[Scheduled KQL Query]
    B --> C{Condition Met?}

    C -->|"Failed Logins > 10"| D[Reflex: Account Lockout Warning]
    C -->|"Bulk Export > 50K rows"| E[Reflex: Data Exfiltration Alert]
    C -->|Off-Hours PII Access| F[Reflex: Suspicious Access Alert]
    C -->|DDL on Compliance Tables| G[Reflex: Schema Change Alert]
    C -->|Permission Escalation| H[Reflex: Privilege Alert]

    D --> I[Teams + Email to Security]
    E --> J[Teams + Email + PagerDuty]
    F --> K[Teams + Compliance Officer]
    G --> L[Teams + DBA Team]
    H --> I
```

### Alert Definitions

| Alert Name | KQL Condition | Frequency | Severity | Action |
|-----------|--------------|-----------|----------|--------|
| Failed Login Spike | `LOGIN_FAILED` count > 10 in 1 hour per user | Every 15 min | HIGH | Teams + Email to Security |
| Bulk Data Export | SELECT with `RowsAffected` > 50,000 from compliance tables | Every 15 min | CRITICAL | Teams + Email + PagerDuty |
| Off-Hours PII Access | PII column access outside 6 AM - 10 PM UTC | Every 30 min | HIGH | Teams + Compliance Officer |
| DDL on Compliance Tables | CREATE/ALTER/DROP on CTR, SAR, W-2G, PHI tables | Real-time | CRITICAL | Teams + DBA + Compliance |
| Permission Escalation | GRANT of sysadmin or db_owner roles | Real-time | CRITICAL | Teams + Email + Security |
| Audit Log Gap | No events received for > 30 minutes during business hours | Every 15 min | HIGH | Teams + Platform Team |

### Email Alert Template

```
Subject: [CRITICAL] SQL Audit Alert: {alert_name} - {workspace_name}

Alert Details:
  - Alert: {alert_name}
  - Workspace: {workspace_name}
  - Time: {event_time_utc}
  - User: {user_name}
  - Action: {action_type}
  - Object: {object_name}
  - Rows Affected: {rows_affected}
  - Source IP: {client_ip}

Statement (truncated):
  {statement_preview}

Recommended Action:
  {runbook_link}

Dashboard:
  {audit_dashboard_url}
```

### Teams Notification via Power Automate

For complex multi-step workflows, route audit alerts through Power Automate:

1. **Trigger:** Scheduled KQL query detects condition in the Eventhouse audit table
2. **Parse:** Extract alert fields from query results
3. **Route:** Send Teams Adaptive Card to the appropriate channel based on domain (casino, federal, healthcare)
4. **Ticket:** Create incident in ServiceNow or Jira for CRITICAL alerts
5. **Log:** Write alert record back to the `audit_alerts` tracking table

---

## 📈 Audit Dashboards

### Power BI Report Structure

Build a dedicated Power BI report over the Eventhouse audit table you load (or a Direct Lake model on the same data) for near-real-time audit visibility.

| Page | Visuals | Audience |
|------|---------|----------|
| **Audit Overview** | Total queries (card), queries by action type (bar), unique users (card), trend line by hour | Platform Team |
| **Compliance Access** | CTR/SAR/W-2G access heatmap, PII query count, compliance table access by user | Compliance Officers |
| **Security Events** | Failed logins trend, permission changes timeline, off-hours access scatter plot | Security Team |
| **Federal Audit** | PHI access log, FISMA event categories, FedRAMP control mapping matrix | Federal Liaison |
| **Retention Status** | Data volume by retention tier, upcoming archive transitions, storage cost projection | IT Operations |

### Key DAX Measures

```dax
// Total Audit Events (Last 24 Hours)
Audit Events 24h =
CALCULATE(
    COUNTROWS(SqlAuditEvents),
    SqlAuditEvents[TimeGenerated] >= NOW() - 1
)

// Compliance Table Access Rate
Compliance Access Pct =
DIVIDE(
    CALCULATE(
        COUNTROWS(SqlAuditEvents),
        CONTAINSSTRING(SqlAuditEvents[ObjectName], "ctr_")
            || CONTAINSSTRING(SqlAuditEvents[ObjectName], "sar_")
            || CONTAINSSTRING(SqlAuditEvents[ObjectName], "w2g")
            || CONTAINSSTRING(SqlAuditEvents[ObjectName], "phi_")
    ),
    COUNTROWS(SqlAuditEvents),
    0
)

// Off-Hours Query Percentage
Off Hours Pct =
VAR OffHoursCount =
    CALCULATE(
        COUNTROWS(SqlAuditEvents),
        HOUR(SqlAuditEvents[TimeGenerated]) < 6
            || HOUR(SqlAuditEvents[TimeGenerated]) >= 22
    )
RETURN
    DIVIDE(OffHoursCount, COUNTROWS(SqlAuditEvents), 0)
```

### KQL Dashboard Queries (Real-Time Dashboard)

```kql
// Audit activity heatmap: hour of day vs. day of week
SqlAuditEvents()
| where TimeGenerated > ago(30d)
| extend HourOfDay = datetime_part("hour", TimeGenerated)
| extend DayOfWeek = dayofweek(TimeGenerated) / 1d
| summarize query_count = count() by HourOfDay, DayOfWeek
| render heatmap
```

```kql
// Top 10 users by query volume (last 7 days)
SqlAuditEvents()
| where TimeGenerated > ago(7d)
| summarize
    query_count = count(),
    tables_accessed = dcount(ObjectName),
    total_rows = sum(RowsAffected)
    by UserName
| top 10 by query_count desc
```

---

## ⚠️ Limitations

| Limitation | Impact | Workaround |
|-----------|--------|------------|
| **Off by default, per item** | Auditing is off until someone with the Audit queries permission enables it on each Warehouse or SQL database | Include enabling and verifying audit in the workspace provisioning checklist |
| **Possible dropped events** | Under very high activity or network load the feature may let transactions proceed without recording every event | Do not treat the audit files as a lossless guarantee for forensic completeness |
| **SQL analytics endpoint scope** | DML is not captured for the SQL analytics endpoint and the audit folder is not accessible there; not supported for the default workspace item or warehouse snapshots | Audit the Warehouse or the underlying lakehouse access path separately |
| **Item lifecycle** | Deleting the item deletes its audit logs; after a restore, SQL database auditing must be re-enabled | Copy audit files to separate storage on a schedule |
| **No built-in stream** | This guide documents no built-in Eventstream or Log Analytics feed; you load the files yourself | Use a scheduled load and scheduled KQL at 5-15 minute intervals |
| **Storage costs** | Warehouse audit logging can raise storage cost with the action groups chosen | Enable only the required action groups; archive cold copies |
| **Spark/notebook queries** | Spark SQL queries via notebooks are not captured in SQL audit logs | Use Spark event logs and notebook activity logs separately |
| **No masking in logs** | Sensitive values in WHERE clauses appear in the statement text | Use parameterized queries; avoid literals with PII in predicates |

> **Best Practice:** Parameterize all queries that reference PII values. Instead of `WHERE ssn = '123-45-6789'`, use `WHERE ssn = @ssn` with parameter binding so the literal value does not appear in the audit log statement text.

---

## 📚 References

| Resource | URL |
|----------|-----|
| SQL audit logs in Fabric Data Warehouse | [Microsoft Learn](https://learn.microsoft.com/fabric/data-warehouse/sql-audit-logs) |
| Configure SQL audit logs in Fabric Data Warehouse | [Microsoft Learn](https://learn.microsoft.com/fabric/data-warehouse/configure-sql-audit-logs) |
| Auditing for SQL database in Fabric | [Microsoft Learn](https://learn.microsoft.com/fabric/database/sql/auditing) |
| KQL Query Language Reference | [Microsoft Learn](https://learn.microsoft.com/en-us/kusto/query/) |
| HIPAA Security Rule - §164.312 | [HHS.gov](https://www.hhs.gov/hipaa/for-professionals/security/) |
| BSA/AML Record Retention (31 CFR 1010.306) | [FinCEN](https://www.fincen.gov/) |
| FedRAMP AU Controls | [FedRAMP.gov](https://www.fedramp.gov/) |
| NIST SP 800-53 Rev 5 - AU Family | [NIST CSRC](https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final) |
| NIGC MICS Standards | [NIGC.gov](https://www.nigc.gov/compliance/minimum-internal-control-standards) |
| Data Activator Documentation | [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/data-activator/) |

---

## Related Documents

- [Error Handling & Monitoring](./error-handling-monitoring.md) -- Pipeline error architecture and classification
- [Alerting & Data Activator](./alerting-data-activator.md) -- Detailed alerting setup and reflex patterns
- [Data Governance Deep Dive](./data-governance-deep-dive.md) -- Purview integration and sensitivity labels
- [Security Guide](../security.md) -- Compliance frameworks and access controls

---

[Back to Best Practices Index](./index.md) | [Back to Documentation](../index.md)
