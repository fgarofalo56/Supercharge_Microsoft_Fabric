---
hero: assets/heroes/compliance-fedramp.svg
hero_alt: "FedRAMP — Fabric authorization status across Commercial, GCC and GCC High"
type: compliance
---
# ☁️ FedRAMP Compliance Mapping for Microsoft Fabric

<div align="center" markdown>

**Federal Risk and Authorization Management Program — Fabric Authorization Status by Environment**

![Framework](https://img.shields.io/badge/Framework-FedRAMP-blue?style=for-the-badge)
![Controls](https://img.shields.io/badge/Controls-14_Mapped-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-Dec_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-02` | **Version:** 1.0.0

---

## 🎯 Overview

The Federal Risk and Authorization Management Program (FedRAMP) provides a standardized approach to security assessment, authorization, and continuous monitoring for cloud products and services used by US federal agencies. FedRAMP is built on NIST 800-53 controls with additional requirements for cloud service providers (CSPs).

### Applicability to Fabric

FedRAMP applies to Microsoft Fabric when:

- A federal agency consumes Fabric services (directly or via system integrator)
- Fabric processes, stores, or transmits federal data
- Fabric is part of a system boundary seeking an Authority to Operate (ATO)
- The deployment handles Controlled Unclassified Information (CUI)

### FedRAMP Impact Levels

Fabric availability depends on the environment, not only on the impact level. The three environments are detailed in [Fabric in US Government clouds](../features/fabric-us-government.md) and compared in the [cloud environment decision guide](../decisions/fabric-cloud-environment.md).

| Impact Level | Data Sensitivity | Cloud Requirement | Fabric Availability (December 2026) |
|-------------|------------------|-------------------|-------------------------------------|
| **Low / Moderate** | Public, CUI, PII, financial | FedRAMP Low / Moderate authorization | Commercial Fabric (FedRAMP High authorized covers these baselines) |
| **High** | Law enforcement, healthcare, critical infrastructure | FedRAMP High authorization | Commercial Fabric, including Commercial Fabric for GCC (authorized). Fabric in GCC High: FedRAMP High **under assessment**, not yet authorized |
| **DoD IL4 / IL5 / IL6, IC** | DoD CUI, national security | DoD Cloud Computing SRG | **Not announced** for Fabric. No DoD impact level is claimed for Fabric |

---

## 📊 Fabric FedRAMP Authorization Status

### Current State (as of December 2026)

Sources: [Fabric for US Government GCC customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium) and [Fabric for US Government GCC High customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high).

| Environment | Fabric FedRAMP High Status | Regions | Notes |
|-------------|---------------------------|---------|-------|
| **Commercial Fabric** | Authorized | Azure public regions | Microsoft states Fabric is FedRAMP High authorized in commercial cloud environments. Full feature set |
| **Commercial Fabric for GCC customers** | Authorized (runs in the Microsoft Commercial cloud) | Azure public regions, not Azure Government | Requires a signed amendment. Power BI stays in GCC (`app.powerbigov.us`); Fabric runs in Commercial (`app.fabric.microsoft.com`). GCC commitments (data residency, personnel screening) do **not** apply, and the offering is not designed to meet CJIS, DFARS or CMMC |
| **Fabric in GCC High** | **Under assessment**: artifacts submitted, not yet authorized | US Gov Virginia and US Gov Texas only | Subset of features (see the [US Government hub](../features/fabric-us-government.md)). Eligibility form and Pro plus capacity required |
| **DoD (IL4 / IL5 / IL6) and IC** | Not announced | n/a | No timeline is stated; do not assume one |

> **Key Point:** Commercial Fabric is FedRAMP High authorized, and eligible GCC organizations can use it through the amendment. If your data falls under CJIS, DFARS or CMMC, or you need US-only sovereign regions, the route is Fabric in GCC High, whose FedRAMP High authorization is still under assessment. Whether a given environment satisfies your agency's laws and policies is your determination to make. An agency-level ATO is still required either way.

### Authorization Path

```mermaid
flowchart LR
    subgraph CSP["Cloud Service Provider (Microsoft)"]
        A[Commercial Fabric: FedRAMP High authorized]
        B[Commercial Fabric for GCC: uses the commercial authorization]
        C[Fabric in GCC High: FedRAMP High under assessment]
        D[DoD IL4/IL5/IL6: not announced]
    end

    subgraph Agency["Federal Agency"]
        E[Agency Security Assessment] --> F[Agency ATO for Fabric Workload]
        F --> G[Continuous Monitoring]
    end

    A --> E
    B --> E
    C -.->|after authorization| E
```

---

## 🗺️ Control Mapping Table

The following maps key FedRAMP Moderate baseline controls to Fabric implementations. FedRAMP uses NIST 800-53 controls with additional cloud-specific requirements. See the [NIST 800-53 mapping](nist-800-53.md) for the full control family breakdown.

| Control ID | Control Name | FedRAMP Requirement | Fabric Implementation | Evidence |
|-----------|-------------|---------------------|----------------------|----------|
| AC-2 | Account Management | Automated account lifecycle; disable inactive accounts within 90 days | Entra ID lifecycle management; Conditional Access policies for inactivity; Fabric workspace role audits | Entra ID access reviews, role audit exports |
| AC-17 | Remote Access | Encrypt all remote access; MFA required | All Fabric access via HTTPS/TLS 1.2+; Conditional Access MFA enforcement | CA policies, TLS audit |
| AU-2 | Audit Events | Log all account/object/management events per FedRAMP audit requirements | Fabric admin audit logs capture user activities, admin operations, data access events | Audit log configuration, sample events |
| AU-6 | Audit Review | Review audit logs at least weekly; automated alerting for anomalies | Microsoft Sentinel integration; Power BI monitoring workspace; custom KQL alert rules | Sentinel workbook, alert rule definitions |
| CA-7 | Continuous Monitoring | ConMon plan with monthly vulnerability scans, annual assessment | Azure Security Center continuous assessment; Fabric admin monitoring; monthly Defender scans | ConMon plan, scan reports, assessment schedule |
| CM-6 | Configuration Settings | Implement DISA STIGs or equivalent hardening benchmarks | Fabric tenant settings hardened per agency baseline; Bicep templates enforce configuration | Tenant settings export, IaC templates |
| IA-2(1) | MFA — Privileged | Phishing-resistant MFA for all privileged access | Conditional Access requiring FIDO2/passkey for Fabric Admin roles | CA policy for privileged roles |
| IA-2(12) | PIV Credentials | Accept and verify PIV/CAC credentials | Entra ID certificate-based authentication (CBA) for PIV/CAC; Conditional Access grant controls | CBA configuration, CA policy |
| IR-6 | Incident Reporting | Report incidents to US-CERT within required timeframes | Microsoft incident response process; customer SOC integration via Sentinel | Incident response plan, Sentinel playbooks |
| RA-5 | Vulnerability Scanning | Monthly authenticated scans; remediate High within 30 days | Defender for Cloud vulnerability assessment; Fabric infrastructure scanned by Microsoft | Defender scan reports, remediation tracking |
| SC-7 | Boundary Protection | Define and enforce authorized connections at managed interfaces | Managed VNet; private endpoints; Outbound Access Protection; tenant IP allowlist | Network configuration, OAP settings |
| SC-8 | Transmission Confidentiality | FIPS 140-2 validated encryption for data in transit | TLS 1.2+ for all Fabric communications (Azure infrastructure uses FIPS-validated modules) | TLS configuration, FIPS attestation |
| SC-28 | Protection at Rest | FIPS 140-2 validated encryption for data at rest | AES-256 encryption for OneLake and SQL Database; CMK option via Key Vault | Encryption config, CMK status, FIPS attestation |
| SI-4 | Information System Monitoring | Real-time alerting on security-relevant events | Microsoft Sentinel SIEM; Fabric admin audit stream; Defender for Cloud alerts | Sentinel analytics rules, Defender alerts |

---

## 🤝 Shared Responsibility Model

FedRAMP defines explicit CSP and customer responsibilities. In the Fabric context:

| FedRAMP Domain | Microsoft (CSP) | Customer (Agency) |
|---------------|-----------------|-------------------|
| **Physical & Environmental (PE)** | Full datacenter security, FedRAMP PE controls | N/A |
| **Infrastructure Security** | Azure infrastructure hardening, patching, monitoring | N/A |
| **Platform Services** | Fabric runtime security, OneLake storage, Spark engine | N/A |
| **Identity & Access (AC, IA)** | Entra ID infrastructure, MFA platform, PIV/CBA support | MFA policy enforcement, role assignments, access reviews, PIV integration |
| **Audit & Monitoring (AU, SI)** | Audit event generation, platform monitoring | Log collection, SIEM integration, audit review, ConMon reporting |
| **Configuration (CM)** | Platform baseline, OS hardening, runtime updates | Tenant settings, workspace configuration, IaC pipelines |
| **Incident Response (IR)** | Platform incident detection and Microsoft reporting obligations | Agency-specific IR plan, US-CERT reporting, SOC integration |
| **Risk Assessment (RA)** | Infrastructure vulnerability scanning | Application-layer scanning, POA&M management, annual assessment |
| **System Security Plan** | CSP SSP for Azure/Fabric platform controls | Agency SSP for customer-configured controls and shared responsibilities |

---

## ⚠️ Gap Analysis and Limitations

| Gap | FedRAMP Requirement | Impact | Compensating Control |
|-----|---------------------|--------|---------------------|
| Fabric in GCC High not yet FedRAMP High authorized | FedRAMP High authorization of the service | Artifacts are submitted and under assessment (as of December 2026); the agency cannot inherit an authorization that has not been granted | Track the assessment; run High workloads in Commercial Fabric only where its compliance terms fit; otherwise apply agency-level assessment and compensating controls |
| Commercial Fabric for GCC does not carry GCC commitments | Data residency and personnel screening commitments | Data may leave the GCC environment; not designed to meet CJIS, DFARS or CMMC | Keep such data in Fabric in GCC High; document the determination in the SSP |
| Fabric in GCC High feature subset | Capability needed by the workload | No CMK, outbound access protection, workspace identity, workspace monitoring, Fabric IQ or workspace Private Link; shortcuts and mirroring are partial (see the [hub](../features/fabric-us-government.md)) | Design around the available subset; use tenant Private Link, which is supported |
| DoD IL4 / IL5 / IL6 not announced | DoD CC SRG authorization | No Fabric impact level can be claimed | Do not place DoD workloads in Fabric on the assumption of a future announcement |
| No FIPS 140-2 attestation specific to Fabric | FIPS-validated cryptographic modules | High baseline may require explicit FIPS validation | Request a Microsoft attestation letter; document in the SSP |
| CMK not supported in Fabric in GCC High | SC-28 requires customer key option for High | Lakehouse data uses Microsoft-managed keys in GCC High | Document MMK in SSP; use CMK for SQL Database; accept risk or use alternative storage |
| PIV/CAC authentication | IA-2(12) requires PIV acceptance | Requires Entra CBA configuration | Configure Entra certificate-based authentication for PIV/CAC |
| ConMon automation | CA-7 requires automated continuous monitoring | Manual monitoring gaps | Integrate Sentinel for automated monitoring; build ConMon dashboard |
| FedRAMP inventory requirements | CM-8 requires automated discovery | Fabric item inventory requires API scripting | Use Fabric Admin API and OneLake Catalog for automated inventory |

---

## ✅ Implementation Checklist

### Pre-Authorization

- [ ] Determine FedRAMP impact level (Low/Moderate/High) based on data classification
- [ ] Verify the environment has FedRAMP authorization at the required impact level (Commercial: authorized; GCC High: under assessment)
- [ ] Choose the environment: Commercial Fabric for GCC vs. Fabric in GCC High (see the [decision guide](../decisions/fabric-cloud-environment.md))
- [ ] Identify inherited controls from the Microsoft authorization vs. customer-configured controls
- [ ] Engage 3PAO for Fabric-specific security assessment if required

### Identity & Access

- [ ] Configure Entra ID Conditional Access with MFA for all Fabric users
- [ ] Configure certificate-based authentication (CBA) for PIV/CAC if required
- [ ] Implement privileged access policies (phishing-resistant MFA for admins)
- [ ] Configure workspace RBAC with least privilege roles
- [ ] Enable automated access reviews for quarterly recertification

### Audit & Monitoring

- [ ] Enable Fabric admin audit logging with required event coverage
- [ ] Configure SQL audit logs for all Fabric SQL databases
- [ ] Set up Microsoft Sentinel with Fabric data connector
- [ ] Create ConMon dashboards for weekly audit log review
- [ ] Configure automated alerting for security-relevant events
- [ ] Set audit log retention to meet agency requirements (min 1 year for Moderate)

### Network & Encryption

- [ ] Deploy managed VNet for Fabric workspace
- [ ] Configure private endpoints for data sources
- [ ] Enable Outbound Access Protection (not supported in Fabric in GCC High)
- [ ] Verify TLS 1.2+ enforcement for all connections
- [ ] Configure CMK where the environment supports it (not supported in Fabric in GCC High)
- [ ] Document encryption status for all data stores in SSP

### Configuration & Change Management

- [ ] Implement Bicep templates for all infrastructure (version-controlled)
- [ ] Deploy fabric-cicd pipeline with PR review gates
- [ ] Document tenant settings baseline and hardening rationale
- [ ] Establish Spark runtime migration schedule for patching

### Continuous Monitoring

- [ ] Develop ConMon plan with monthly scan schedule
- [ ] Configure Defender for Cloud vulnerability assessments
- [ ] Schedule annual security assessment with 3PAO
- [ ] Establish POA&M tracking for open findings
- [ ] Set up automated monthly reporting to agency AO

---

## 📚 References

### Internal Best-Practices

| Guide | Relevant FedRAMP Controls |
|-------|--------------------------|
| [Customer-Managed Keys](../best-practices/customer-managed-keys.md) | SC-12, SC-13, SC-28 |
| [SQL Audit Logs Compliance](../best-practices/sql-audit-logs-compliance.md) | AU-2, AU-3, AU-6, AU-11 |
| [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md) | AC-2, AC-3, IA-2, IA-8 |
| [Network Security](../best-practices/network-security.md) | SC-7, SC-8, AC-17 |
| [Outbound Access Protection](../best-practices/outbound-access-protection.md) | SC-7, AC-4 |
| [Monitoring & Observability](../best-practices/monitoring-observability.md) | AU-6, CA-7, SI-4 |
| [fabric-cicd Deployment](../best-practices/fabric-cicd-deployment.md) | CM-2, CM-3, CM-5 |
| [Disaster Recovery & BCDR](../best-practices/disaster-recovery-bcdr.md) | CP-6, CP-7, CP-9, CP-10 |

### External References

- [FedRAMP Marketplace](https://marketplace.fedramp.gov/)
- [FedRAMP Security Assessment Framework](https://www.fedramp.gov/assets/resources/documents/FedRAMP_Security_Assessment_Framework.pdf)
- [Microsoft FedRAMP Documentation](https://learn.microsoft.com/en-us/compliance/regulatory/offering-fedramp)
- [Fabric for US Government GCC customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium)
- [Fabric for US Government GCC High customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)
- [Fabric in US Government clouds (this site)](../features/fabric-us-government.md)
- [Azure compliance documentation](https://learn.microsoft.com/en-us/azure/compliance/)
- [NIST 800-53 Rev. 5](https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final)

---

*This mapping reflects FedRAMP Moderate baseline requirements and Microsoft Fabric capabilities as of December 2026. Federal agencies must conduct their own security assessment and obtain an agency-specific ATO before processing federal data in Fabric.*
