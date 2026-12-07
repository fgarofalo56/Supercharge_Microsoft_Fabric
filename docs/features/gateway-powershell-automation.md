---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — PowerShell Gateway Management — Automate On-Premises Data Gateways
type: feature
---
# ⚙️ PowerShell Gateway Management — Automate On-Premises Data Gateways

<div align="center" markdown>

**Script Gateway Cluster Lifecycle, Health Checks, and DR with the Gateway PowerShell Module**

![Category](https://img.shields.io/badge/Category-Connectivity_%26_Security-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-GA_Mar_2026-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA_(updates_Preview)-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.


## 🏷️ Availability (as of 2026-12-04)

The **Status** badge above is this page's authoring status, not product availability.

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| On-premises data gateway (install, clusters, PowerShell management) | **GA** | [On-premises data gateway](https://learn.microsoft.com/data-integration/gateway/service-gateway-onprem) | 2026-12-04 | Mirroring for Oracle needs gateway version 3000.282.5 or later |
| Gateway update and soft delete | **Public preview** | [Data source management](https://learn.microsoft.com/fabric/data-factory/data-source-management) | 2026-12-04 | Soft delete retains deleted gateways for 30 days by default |
| Connections and gateways REST APIs | **Public preview** | [Data source management](https://learn.microsoft.com/fabric/data-factory/data-source-management) | 2026-12-04 | This page documents the PowerShell cmdlets; use the REST reference linked from the article for API calls (no endpoints are reproduced here) |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability.

> 🧪 **Hands-on walkthrough:** [Pipelines, orchestration and gateways](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md)

---

## 🎯 Overview

The **on-premises data gateway PowerShell module** (GA March 2026) brings gateway cluster management into the same automation model as the rest of your Fabric estate. Instead of clicking through the portal to check cluster health, drain a node, or add a gateway member, you script it — enabling repeatable provisioning, health monitoring, and disaster-recovery runbooks.

This closes a long-standing gap: gateways were the one piece of the connectivity story that resisted infrastructure-as-code. Now cluster inventory, member status, enable/disable operations, and deletion are all scriptable.

### What You Can Automate

| Operation | Use Case |
|-----------|----------|
| **List gateway clusters** | Inventory across the tenant; audit drift |
| **List cluster members + online/offline status** | Health dashboards, alerting on degraded clusters |
| **Enable/disable a gateway instance** | Drain a node before patching; blue/green gateway upgrades |
| **Modify gateway properties** | Standardize configuration across environments |
| **Delete a gateway** | Decommission cleanly in teardown runbooks |

---

## 🚀 Getting Started

### Install the Module

```powershell
# Elevated session
Install-Module -Name OnPremisesDataGatewayHAMgmt

# List available cmdlets
Get-Command -Module OnPremisesDataGateway*

# Built-in help with examples
Get-Help <cmdlet-name> -Examples
```

!!! note "PowerShell versions"
    The original scripts target **PowerShell 5**. On **PowerShell 7**, use the [PowerShell cmdlets for on-premises data gateway management](https://learn.microsoft.com/powershell/gateway/overview) instead.

### Example: Cluster Health Check

```powershell
# Authenticate
Connect-OnPremisesDataGatewayServiceAccount

# Inventory all clusters and member status
$clusters = Get-OnPremisesDataGatewayCluster
foreach ($cluster in $clusters) {
    $members = Get-OnPremisesDataGatewayClusterMember -ClusterId $cluster.Id
    $offline = $members | Where-Object { $_.Status -ne 'Online' }
    if ($offline) {
        Write-Warning "Cluster $($cluster.Name): $($offline.Count) member(s) offline"
        # → pipe to alerting (Teams webhook, Event Grid, Activator)
    }
}
```

### Example: Drain a Node for Patching

```powershell
# Disable the instance (stops new work routing to it)
Set-OnPremisesDataGatewayClusterMember `
    -ClusterId $clusterId `
    -MemberId $memberId `
    -Enabled $false

# ... patch, reboot, verify ...

# Re-enable
Set-OnPremisesDataGatewayClusterMember `
    -ClusterId $clusterId `
    -MemberId $memberId `
    -Enabled $true
```

---

## 🏗️ Where It Fits

```mermaid
flowchart TB
    subgraph OnPrem["🏢 On-Premises / VNet"]
        GW1["Gateway Node 1"]
        GW2["Gateway Node 2"]
        SRC["(SQL Server · Oracle ·<br/>file shares · SAP)"]
        GW1 --- SRC
        GW2 --- SRC
    end

    subgraph Cloud["☁️ Fabric"]
        DF["Dataflow Gen2"]
        PIPE["Pipelines / Copy Job"]
        MIR["Mirroring"]
    end

    subgraph Ops["⚙️ Automation"]
        PS["PowerShell module<br/>health checks · drain · DR"]
        CI["CI/CD runner<br/>scheduled runbooks"]
        CI --> PS
    end

    GW1 & GW2 --> Cloud
    PS -->|"manage cluster"| GW1
    PS -->|"manage cluster"| GW2

    style PS fill:#6C3483,stroke:#4A235A,color:#fff
    style GW1 fill:#2E86C1,stroke:#1B4F72,color:#fff
    style GW2 fill:#2E86C1,stroke:#1B4F72,color:#fff
```

For cloud-native VNet-isolated sources without on-prem infrastructure, see [VNet Data Gateway](vnet-data-gateway.md) — the PowerShell module manages the **on-premises** gateway; VNet gateways are managed via ARM/REST.

---

## 🎰 Casino POC Use Cases

1. **Migration runbooks** — the Teradata/SAS migration tutorials assume on-prem sources; scripted gateway provisioning makes the connectivity step reproducible across dev/test/prod.
2. **Patching without downtime** — drain one cluster member, patch, re-enable, repeat. Scripted instead of manual portal clicks.
3. **DR drills** — the [BCDR best-practice doc](../best-practices/disaster-recovery-bcdr.md) calls for tested recovery; a scripted "stand up replacement gateway cluster" runbook turns a manual checklist into an executable.
4. **Compliance evidence** — scheduled inventory scripts produce an auditable record of gateway topology over time.

---

## ⚠️ Considerations

| Consideration | Detail |
|---------------|--------|
| **Two modules** | PowerShell 5 scripts (`OnPremisesDataGatewayHAMgmt`) vs. PowerShell 7 cmdlets — pick per your runner environment |
| **Permissions** | Cmdlets act as the signed-in gateway administrator; use a dedicated service account for automation |
| **Scope** | Manages **on-premises data gateway** clusters only — VNet gateways and personal-mode gateways have different management surfaces |
| **Secrets** | Never hardcode credentials in runbooks; pull from Key Vault (see [Security guidelines](../security.md)) |

---

## 🔗 Related Documents

- [VNet Data Gateway](vnet-data-gateway.md) — Cloud-native gateway for VNet-isolated sources
- [Dataflow Gen2](dataflow-gen2.md) — Low-code ETL that routes through gateways for on-prem sources
- [Mirroring](mirroring.md) — Database replication, including on-prem sources via gateway
- [Network Security](../best-practices/network-security.md) — Firewall, private endpoints, and gateway placement
- [Disaster Recovery & BCDR](../best-practices/disaster-recovery-bcdr.md) — Gateway recovery runbooks

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Platform Engineering, Networking
> - **Classification**: Internal
> - **Next Review**: 2026-11-22
