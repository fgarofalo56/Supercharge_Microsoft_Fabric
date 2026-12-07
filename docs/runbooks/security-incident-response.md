---
hero: assets/heroes/runbooks.svg
hero_alt: Runbook — Security Incident Response Runbook
type: runbook
---
# 🛡️ Security Incident Response Runbook

> **Last Updated**: 2026-05-05 | **Version**: 1.0
> **Audience**: Security operations, on-call SRE, compliance officers, identity administrators
> **Purpose**: Detect unauthorized access, investigate audit logs, rotate compromised credentials, triage Purview alerts, and contain security breaches in Microsoft Fabric.

<div align="center" markdown>

![Category](https://img.shields.io/badge/Category-Security-red)
![Type](https://img.shields.io/badge/Type-Incident%20Response-orange)
![Platform](https://img.shields.io/badge/Platform-Microsoft%20Fabric-purple)
![Severity](https://img.shields.io/badge/Severity-SEV1%E2%80%93SEV2-red)

</div>

---

## Trigger Conditions

Use this runbook when any of the following conditions are observed:

| # | Condition | Detection Source |
|---|-----------|------------------|
| 1 | Unauthorized user accessed a workspace or Lakehouse | Entra ID sign-in logs; Fabric audit log `GetWorkspace` from unknown principal |
| 2 | Anomalous sign-in (impossible travel, unfamiliar location, risky sign-in) | Entra ID Protection → Risky sign-ins |
| 3 | Bulk data export or download from OneLake | Fabric audit log `ExportData`, `DownloadReport` in high volume |
| 4 | Service principal or Workspace Identity secret exposed | Secret scanning alert (GitHub Advanced Security, Defender for Cloud) |
| 5 | Purview sensitivity label violation — highly sensitive data accessed by unauthorized role | Purview alert → Data Loss Prevention policy match |
| 6 | RBAC change on production workspace by non-admin | Fabric audit log `AddWorkspaceMember`, `UpdateWorkspaceAccess` |
| 7 | SQL Audit Log shows `ALTER`, `DROP`, or `GRANT` from unexpected principal | SQL audit logs in Lakehouse |
| 8 | Data exfiltration pattern — large query results sent to external email or storage | Microsoft Defender for Cloud Apps alert |

---

## Severity Classification

| Severity | Condition | Example | Response SLA |
|----------|-----------|---------|--------------|
| **SEV1** | Confirmed data breach; PII / PHI / PCI data accessed by unauthorized party; credential compromise confirmed | SSN data exported from Gold Lakehouse by unknown service principal; admin credential found in public GitHub repo | **5 min** page |
| **SEV2** | Suspicious access detected; no confirmed exfiltration yet; RBAC change on prod workspace | Impossible travel sign-in to Fabric admin portal; new member added to prod workspace by non-admin | **15 min** page |
| **SEV3** | Purview DLP policy informational match; minor RBAC anomaly in non-prod | Sensitivity label mismatch on dev dataset; service principal granted Viewer on staging workspace | **2 hr** ack |
| **SEV4** | Failed authentication attempts; informational alerts | Multiple failed sign-in attempts from known IP range; password spray with no success | **24 hr** ack |

---

## Decision Flowchart

```mermaid
flowchart TD
    A([Security Alert Received]) --> B{Alert source?}
    B -->|"Entra ID<br/>risky sign-in"| C{Sign-in<br/>succeeded?}
    C -->|No| D[SEV4 — Log failed attempts,<br/>monitor for escalation]
    C -->|Yes| E{User account<br/>or service principal?}
    E -->|User| F[Revoke sessions<br/>→ Step 5]
    E -->|Service principal| G[Rotate secret<br/>→ Step 7]

    B -->|"Fabric audit log<br/>bulk export"| H{Volume > baseline<br/>or unknown principal?}
    H -->|No| I[SEV3 — Review and close]
    H -->|Yes| J[SEV1 — Contain immediately<br/>→ Step 5]

    B -->|Purview DLP alert| K{Sensitivity level?}
    K -->|"Highly Confidential<br/>or PII/PHI"| L[SEV1/SEV2 — Investigate<br/>→ Step 9]
    K -->|General or Internal| I

    B -->|RBAC change| M{Production<br/>workspace?}
    M -->|Yes| N[SEV2 — Revert change,<br/>investigate → Step 8]
    M -->|No| I

    B -->|Secret exposure| O[SEV1 — Rotate immediately<br/>→ Step 7]
```

---

## Step-by-Step Procedure

### Phase 1 — Detect and Contain (0–15 min)

**Step 1.** Receive the security alert and identify the alert source (Entra ID, Fabric audit log, Purview, Defender for Cloud, secret scanning).

**Step 2.** Classify severity using the table above. For SEV1 or SEV2, immediately open a secure incident channel (do not discuss details in general channels).

**Step 3.** Determine the compromised principal (user account, service principal, or Workspace Identity).

**Step 4.** Assess the blast radius:
   - Which workspaces did the principal have access to?
   - What data sensitivity levels are in those workspaces?
   - Was any data exported or modified?

**Step 5.** **Contain the threat** — revoke access immediately:

   For **user accounts**:
   ```powershell
   # Revoke all active sessions
   Revoke-MgUserSignInSession -UserId "<user-object-id>"

   # Disable the account (if confirmed compromise)
   Update-MgUser -UserId "<user-object-id>" -AccountEnabled:$false
   ```

   For **service principals**:
   ```powershell
   # Remove service principal credentials
   Remove-MgServicePrincipalPassword -ServicePrincipalId "<sp-id>" -KeyId "<key-id>"
   ```

   For **Fabric workspace access**:
   ```powershell
   # Remove user from workspace via Fabric REST API
   Invoke-RestMethod -Method Delete `
     -Uri "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/roleAssignments/$principalId" `
     -Headers @{ Authorization = "Bearer $token" }
   ```

### Phase 2 — Investigate (15–60 min)

**Step 6.** Query the **Fabric unified audit log** to determine what the compromised principal accessed:

```powershell
# Search Office 365 audit log for Fabric activities
Search-UnifiedAuditLog -StartDate (Get-Date).AddDays(-7) -EndDate (Get-Date) `
  -UserIds "<compromised-principal>" `
  -RecordType PowerBIAudit `
  -ResultSize 5000 | Export-Csv -Path "audit_export.csv"
```

**Step 7.** If a **service principal secret or Workspace Identity** was exposed, rotate credentials:

   1. Generate a new secret in Entra ID → App registrations → Certificates & secrets.
   2. Update the secret in all Fabric connections and pipelines that reference it.
   3. Delete the old secret.
   4. Verify all dependent workloads still function.

   > **Workspace identity has no secret to rotate.** A [workspace identity](https://learn.microsoft.com/fabric/security/workspace-identity) is a service principal whose credentials Fabric manages. If it is suspected of misuse, limit who can configure it in connections (Admin, Member and Contributor can), review the resources it was granted access to and remove those role assignments, and review create/delete events in Microsoft Purview Audit. Deleting it is a last resort: it cannot be restored, and every item relying on it for authentication or trusted workspace access (firewalled ADLS Gen2 shortcuts, pipelines, semantic models) stops working.

   ```powershell
   # Generate new secret
   $newSecret = Add-MgApplicationPassword -ApplicationId "<app-id>" `
     -PasswordCredential @{ displayName = "rotated-$(Get-Date -Format yyyyMMdd)" }

   # Remove old secret
   Remove-MgApplicationPassword -ApplicationId "<app-id>" -KeyId "<old-key-id>"
   ```

**Step 8.** If an **unauthorized RBAC change** was detected, revert it:

   1. Query the audit log for the original RBAC state.
   2. Remove the unauthorized role assignment.
   3. Investigate who made the change and whether their account is compromised.

**Step 9.** For **Purview DLP alert triage**:

   1. Open the alert in the Microsoft Purview compliance portal.
   2. Review the matched policy and the data that triggered the alert.
   3. Determine whether the access was legitimate (false positive) or unauthorized.
   4. If unauthorized, identify all copies of the sensitive data and revoke access.
   5. If a false positive, tune the DLP policy to reduce noise.

### Phase 2b — OneLake Data Access and Network Containment (verified 2026-12-04)

Use when the exposure is a **data-plane** question (who could read which table, row or column?) or an **exfiltration path** question (could the workspace send data out?). Sources: [OneLake security](https://learn.microsoft.com/fabric/onelake/security/get-started-security), [Workspace outbound access protection](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview). Not executed in Fabric; run read-only steps first and obtain approval before any change. Canonical pages: [OneLake security](../features/onelake-security.md), [Network isolation, OAP and keys](../features/network-isolation-oap-and-keys.md); walkthroughs: [OneLake data security](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md), [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md).

**Step 7a. Establish effective data access (read-only).** Fabric access is evaluated at three levels (Entra, Fabric workspace and item, then data). For the compromised principal, record:
   - Workspace role: Admin, Member and Contributor are **not restricted** by OneLake security roles; a Viewer reads through the SQL endpoint (ReadData) but not OneLake files (ReadAll) unless a OneLake security role grants it.
   - OneLake security roles (GA): in the OneLake catalog **Secure** tab, or the lakehouse Manage OneLake security, list the data access roles that include the principal, their scope (tables, folders, schemas), and any row-level or column-level rules. Roles combine as a union (SQL endpoint CLS intersects).
   - SQL analytics endpoint mode: in **user identity mode** OneLake roles govern and SQL `GRANT/REVOKE` is ignored; in **delegated mode** SQL-native permissions govern and the item owner's identity is used. Record which mode the endpoint was in at the time of the incident because it changes who could read what.
   - Third parties: authorized third-party engines are **public preview**; an engine not registered as authorized is blocked from RLS/CLS tables. List any registered engines.

**Step 7b. Contain at the data plane, narrowly.** Prefer the smallest change that closes the exposure: remove the principal from the specific data access role, or tighten the role scope or its RLS/CLS rule, rather than deleting the workspace role assignment of unrelated people. Roles can take a short time to propagate, so re-test rather than assume.

**Step 7c. Check the outbound path (read-only first).**
   - List the workspace's network communication policy (tenant admins can use the **List Networking Communication Policies** admin API, `Tenant.Read.All`) to see whether outbound public access is blocked.
   - If outbound access protection (OAP) is on, review the managed private endpoints and data connection rules; any allowed connector or endpoint is a possible exfiltration route. Eventstream, Activator, data agent, operations agent, mirrored catalog and Data Science OAP support is **public preview**, so do not assume those item types are covered.
   - If OAP is off and containment is warranted, the change is: Workspace settings > Network Security > **Block outbound public access** (or the communication policy API with `outbound.publicAccessRules.defaultAction` of `Deny`; send the inbound value as well). It takes up to **15 minutes**, blocks every outbound connection that is not allow-listed, and cannot be enabled while unsupported items exist, so it can break legitimate pipelines. Treat it as a deliberate, approved containment step with the incident commander.
   - OAP does not cover everything: it is incompatible with OneLake Diagnostics (unless the lakehouse is in the same workspace) and Fabric external data sharing, and it is not available in GCC High.

**Step 7d. Verify with negative tests.** As a test principal with the same role as the compromised one, confirm the restricted table, rows and columns are not returned in Spark and on the SQL endpoint (`SELECT *` over a table with hidden columns errors, which is expected). From an item in the contained workspace, attempt a connection to a destination that is not allow-listed and confirm it fails.

**Rollback for 7b-7c:** restore the previous role membership and scope, or PUT back the saved communication policy (allow 15 minutes). Never restore access for a principal whose compromise is unresolved (see Rollback below). **Escalate** to the data owner and compliance officer when the exposed table carries PHI, CUI or other regulated data, and to the tenant admin if the Secure tab or admin API is unavailable. These steps are controls, not a compliance determination.

Coverage rows: `ops-onelake-security-data-access-roles`, `ops-onelake-security-rls-cls`, `ops-onelake-security-sql-endpoint-modes`, `ops-onelake-security-authorized-third-party-engines`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science`.


### Phase 3 — Remediate (1–4 hr)

**Step 10.** Based on the investigation, implement permanent fixes:

   - **Compromised user**: Force password reset, require MFA re-registration, review Conditional Access policies.
   - **Compromised service principal**: Rotate to certificate-based authentication, restrict IP ranges.
   - **RBAC gap**: Implement Privileged Identity Management (PIM) for workspace admin roles.
   - **DLP gap**: Tighten sensitivity labels, enable auto-labeling, restrict external sharing.

**Step 11.** Verify containment by confirming the compromised principal can no longer authenticate:

```powershell
# Verify user is disabled and sessions revoked
Get-MgUser -UserId "<user-object-id>" | Select-Object AccountEnabled, SignInSessionsValidFromDateTime
```

### Phase 4 — Close

**Step 12.** Notify affected stakeholders per the communication plan (see [Escalation Path](#escalation-path)).

**Step 13.** Preserve forensic evidence:
   - Export audit logs for the incident timeframe.
   - Screenshot Purview alert details.
   - Document the timeline of compromise and containment.

**Step 14.** Complete the [Post-Incident Review Checklist](#post-incident-review-checklist) and schedule a blameless postmortem within 48 hours.

## Verification

Before closing the incident, confirm the compromised principal can no longer authenticate, affected credentials have been rotated or revoked, unauthorized role assignments are removed, and audit monitoring shows no further suspicious activity. The security incident commander and compliance owner must record their approval and any unresolved exposure.

## Rollback

Do not undo containment while the investigation is active. In particular, never restore a compromised secret or re-enable a principal solely to return a workload to service. After the incident commander approves recovery, restore only the minimum required access using new credentials, verify dependent workloads, and continue enhanced monitoring. If access must remain disabled, keep affected jobs paused and escalate to the service owner.

---

## Audit Log Investigation

### Key Fabric Audit Events

| Event | Description | Investigation Value |
|-------|-------------|---------------------|
| `GetWorkspace` | User opened a workspace | Access scope |
| `ExportReport` | Report exported to file | Data exfiltration risk |
| `GetDatasource` | Connection string accessed | Credential exposure risk |
| `UpdateWorkspaceAccess` | RBAC changed | Unauthorized privilege escalation |
| `CreateDataflow` | New dataflow created | Potential data movement |
| `ExecuteQuery` | SQL/KQL query executed | Data access scope |
| `DeleteWorkspace` | Workspace deleted | Destructive action |

### Useful KQL Queries

```kql
// All actions by a specific user in the last 24 hours
FabricAuditLogs
| where Timestamp > ago(24h)
| where UserId == "<principal>"
| summarize count() by Operation
| order by count_ desc

// Bulk data exports in the last 7 days
FabricAuditLogs
| where Timestamp > ago(7d)
| where Operation in ("ExportReport", "ExportData", "DownloadReport")
| summarize ExportCount = count() by UserId, bin(Timestamp, 1h)
| where ExportCount > 10
| order by ExportCount desc

// RBAC changes on production workspaces
FabricAuditLogs
| where Timestamp > ago(30d)
| where Operation in ("AddWorkspaceMember", "UpdateWorkspaceAccess", "RemoveWorkspaceMember")
| where WorkspaceName contains "prod"
| project Timestamp, UserId, Operation, WorkspaceName, TargetPrincipal
```

---

## Credential Rotation Procedures

| Credential Type | Rotation Steps | Downstream Impact |
|----------------|----------------|-------------------|
| **User password** | Entra ID → Users → Reset password → Require change at next sign-in | User must re-authenticate everywhere |
| **Service principal secret** | Entra ID → App registrations → New secret → Update connections → Delete old | All pipelines using old secret will fail until updated |
| **Workspace Identity** | Regenerate managed identity credential → Update RBAC assignments | Connections using WI may need re-authorization |
| **On-premises gateway key** | Gateway app → Regenerate key → Re-register gateway | Gateway goes offline during re-registration |
| **Connection string / API key** | Rotate at source → Update in Fabric connection manager | Dependent refreshes fail until updated |

---

## Purview Alert Triage

```mermaid
flowchart TD
    PA([Purview Alert Received]) --> PB{Alert type?}
    PB -->|DLP policy match| PC{Data sensitivity?}
    PC -->|Highly Confidential / PII / PHI| PD[SEV1/SEV2 — Investigate access<br/>and revoke if unauthorized]
    PC -->|General / Internal| PE[SEV3 — Review, tune policy<br/>if false positive]

    PB -->|"Sensitivity label<br/>mismatch"| PF{Production<br/>dataset?}
    PF -->|Yes| PG[Apply correct label,<br/>review who removed it]
    PF -->|No| PH[Apply correct label,<br/>log for awareness]

    PB -->|"Auto-labeling<br/>conflict"| PI[Review conflicting rules,<br/>resolve priority]
```

---

## Escalation Path

| Time Elapsed | Action | Contact |
|--------------|--------|---------|
| **0 min** | Security on-call begins triage; contain compromised principal | Security on-call (PagerDuty) |
| **5 min** | If SEV1 confirmed, page CISO and VP Engineering | CISO + VP Engineering |
| **15 min** | If PII/PHI breach confirmed, notify Legal and Compliance | Legal Counsel + Compliance Officer |
| **30 min** | If data exfiltration confirmed, engage Microsoft DART (Detection and Response Team) | Microsoft Unified Support (Sev A) |
| **1 hr** | If regulatory notification required (HIPAA, GDPR, state breach laws), begin notification process | Legal + Privacy Officer |
| **4 hr** | Executive briefing if breach is customer-impacting | CTO / CEO |

> **Regulatory notification deadlines**: HIPAA requires notification within 60 days. GDPR requires notification within 72 hours. State breach notification laws vary. Engage Legal immediately for SEV1 breaches.

---

## Post-Incident Review Checklist

- [ ] Compromised principal identified and contained
- [ ] Scope of access determined (workspaces, datasets, reports)
- [ ] Data accessed or exfiltrated quantified
- [ ] Credentials rotated for all affected service principals and connections
- [ ] Unauthorized RBAC changes reverted
- [ ] Audit log evidence preserved and exported
- [ ] Root cause identified (phishing, leaked secret, insider, misconfiguration)
- [ ] Conditional Access policies reviewed and hardened
- [ ] MFA enforcement verified for all admin accounts
- [ ] Purview DLP policies tuned (if false positive triggered investigation)
- [ ] Regulatory notification obligations assessed with Legal
- [ ] Blameless postmortem completed within 48 hours
- [ ] Lessons learned applied (new alerts, tighter RBAC, PIM enforcement)

---

## Related Documents

| Document | Description |
|----------|-------------|
| [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md) | RBAC design and Entra ID integration |
| [OneLake Security](../features/onelake-security.md) | OneLake access control and encryption |
| [Network Security](../best-practices/network-security.md) | Private endpoints and network isolation |
| [SQL Audit Logs Compliance](../best-practices/sql-audit-logs-compliance.md) | SQL-level audit logging |
| [Monitoring & Observability](../best-practices/monitoring-observability.md) | Alert setup and dashboards |
| [Auth Failure Playbook](auth-failure-playbook.md) | Authentication failure diagnosis |
| [Incident Response Template](incident-response-template.md) | Master incident response structure |

---

[⬆️ Back to Top](#security-incident-response-runbook) | [📋 Runbook Index](index.md) | [🏠 Home](../index.md)
