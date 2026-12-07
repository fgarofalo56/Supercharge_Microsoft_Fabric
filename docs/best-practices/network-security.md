---
hero: assets/heroes/best-practices.svg
hero_alt: Best practice — Network Security for Microsoft Fabric
type: deep-dive
---
# 🔒 Network Security for Microsoft Fabric

<div align="center" markdown>

**Defense-in-Depth Network Architecture for Enterprise Analytics**

![Category](https://img.shields.io/badge/Category-Security-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-04-13` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 🎯 Overview

Microsoft Fabric operates as a SaaS platform with multiple network security layers to control data access, protect data in transit, and isolate workloads. A defense-in-depth strategy combines Private Endpoints, Managed VNet, IP Firewall rules, and on-premises connectivity to meet enterprise and government security requirements.

### Defense-in-Depth Layers

| Layer | Control | Purpose |
|-------|---------|---------|
| **Identity** | Entra ID + Conditional Access | Authenticate and authorize users |
| **Perimeter** | IP Firewall + Conditional Access policies | Restrict access by network location |
| **Network** | Private Endpoints + Managed VNet | Isolate traffic from public internet |
| **Transport** | TLS 1.2+ encryption | Protect data in transit |
| **Application** | Workspace roles + item permissions | Fine-grained access control |
| **Data** | RLS, OLS, CMK encryption | Protect data at rest and in query |
| **Monitoring** | Audit logs, NSG flow logs | Detect and respond to threats |

### Network Security Maturity Model

| Level | Description | Controls |
|-------|-------------|----------|
| **Level 1: Basic** | Default SaaS access | Entra ID auth, HTTPS only |
| **Level 2: Controlled** | IP-restricted access | IP Firewall rules, Conditional Access |
| **Level 3: Isolated** | Private network access | Private Endpoints, Managed VNet |
| **Level 4: Hardened** | Zero-trust network | All Level 3 + NSG + UDR + IDPS + TIC 3.0 |

```mermaid
graph TB
    subgraph Maturity["Network Security Maturity"]
        L1["Level 1: Basic<br/>Default SaaS"]
        L2["Level 2: Controlled<br/>IP Firewall"]
        L3["Level 3: Isolated<br/>Private Endpoints"]
        L4["Level 4: Hardened<br/>Zero Trust / FedRAMP"]
    end

    L1 --> L2 --> L3 --> L4

    style L1 fill:#ea4335,color:#fff
    style L2 fill:#fbbc04,color:#000
    style L3 fill:#34a853,color:#fff
    style L4 fill:#1a73e8,color:#fff
```

---

## 🏗️ Network Architecture

### Hub-Spoke Topology

```mermaid
flowchart TB
    subgraph Internet["Public Internet"]
        Users[Remote Users<br/>VPN / Conditional Access]
        ExtAPI[External APIs<br/>Federal Open Data]
    end

    subgraph HubVNet["Hub VNet (10.0.0.0/16)"]
        FW[Azure Firewall<br/>10.0.1.0/24]
        VPNGw[VPN Gateway<br/>10.0.2.0/24]
        ERGw[ExpressRoute Gateway<br/>10.0.3.0/24]
        Bastion[Azure Bastion<br/>10.0.4.0/26]
        DNS[Private DNS Zones<br/>privatelink.*.core.windows.net]
    end

    subgraph FabricSpoke["Fabric Spoke VNet (10.1.0.0/16)"]
        subgraph PESubnet["Private Endpoint Subnet (10.1.1.0/24)"]
            PE_ADLS[PE: ADLS Gen2]
            PE_KV[PE: Key Vault]
            PE_SQL[PE: SQL Database]
            PE_EH[PE: Event Hubs]
        end
        subgraph ManagedVNet["Managed VNet (Fabric-managed)"]
            Spark[Spark Compute]
            Pipeline[Pipeline Activities]
            Dataflow[Dataflow Gen2]
        end
    end

    subgraph OnPrem["On-Premises Network"]
        DC[Data Center]
        SHIR[Self-Hosted IR]
        Oracle[Oracle DB]
        SAP[SAP Systems]
    end

    Users -->|HTTPS + Conditional Access| FW
    ExtAPI -->|HTTPS| FW
    FW --> PESubnet
    FW --> ManagedVNet
    VPNGw <-->|S2S VPN| OnPrem
    ERGw <-->|ExpressRoute| OnPrem
    SHIR -->|Outbound HTTPS| FW
    PE_ADLS --> ManagedVNet

    style HubVNet fill:#e3f2fd
    style FabricSpoke fill:#e8f5e9
    style OnPrem fill:#fff3e0
```

### Network Flow Matrix

| Source | Destination | Protocol | Port | NSG Rule | Purpose |
|--------|------------|----------|------|----------|---------|
| User (VPN) | Fabric Portal | HTTPS | 443 | Allow | Dashboard access |
| User (VPN) | ADLS Gen2 PE | HTTPS | 443 | Allow | Direct data access |
| Spark (Managed VNet) | ADLS Gen2 PE | HTTPS | 443 | Allow | Data read/write |
| Spark (Managed VNet) | Key Vault PE | HTTPS | 443 | Allow | Secret retrieval |
| Pipeline | Event Hubs PE | AMQP | 5671 | Allow | Stream ingestion |
| SHIR (On-Prem) | Azure Firewall | HTTPS | 443 | Allow | On-prem data movement |
| SHIR (On-Prem) | Service Bus Relay | HTTPS | 443 | Allow | IR communication |
| Any | Any | Any | Any | Deny | Default deny |

---

## 🔐 Private Endpoints

### Overview

Private Endpoints bring Azure services into your VNet through a private IP address, eliminating exposure to the public internet. For Fabric, Private Endpoints protect the data layer (ADLS Gen2, Key Vault, Event Hubs, SQL Database) that Fabric workloads access.

### Private Endpoint Architecture

```mermaid
flowchart LR
    subgraph VNet["Corporate VNet"]
        subgraph PESubnet["Private Endpoint Subnet"]
            PE1["PE: stfabriclz<br/>10.1.1.4"]
            PE2["PE: kvfabric<br/>10.1.1.5"]
            PE3["PE: ehfabric<br/>10.1.1.6"]
        end
    end

    subgraph DNS["Private DNS Zones"]
        DNS1["stfabriclz.privatelink<br/>.dfs.core.windows.net"]
        DNS2["kvfabric.privatelink<br/>.vaultcore.azure.net"]
        DNS3["ehfabric.privatelink<br/>.servicebus.windows.net"]
    end

    subgraph Azure["Azure Services"]
        ADLS["ADLS Gen2<br/>stfabriclz"]
        KV["Key Vault<br/>kvfabric"]
        EH["Event Hubs<br/>ehfabric"]
    end

    PE1 -.->|Private Link| ADLS
    PE2 -.->|Private Link| KV
    PE3 -.->|Private Link| EH
    DNS1 -.->|Resolves to 10.1.1.4| PE1
    DNS2 -.->|Resolves to 10.1.1.5| PE2
    DNS3 -.->|Resolves to 10.1.1.6| PE3
```

### Bicep Deployment

```bicep
// Private Endpoint for ADLS Gen2 Storage Account
resource adlsPrivateEndpoint 'Microsoft.Network/privateEndpoints@2023-09-01' = {
  name: 'pe-adls-fabric-${environment}'
  location: location
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-adls-dfs'
        properties: {
          privateLinkServiceId: storageAccountId
          groupIds: ['dfs']  // Data Lake Storage endpoint
        }
      }
    ]
  }
}

// Private DNS Zone for ADLS
resource adlsDnsZone 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  name: 'privatelink.dfs.core.windows.net'
  location: 'global'
}

// DNS Zone Group (auto-register DNS records)
resource adlsDnsZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-09-01' = {
  parent: adlsPrivateEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'config-dfs'
        properties: {
          privateDnsZoneId: adlsDnsZone.id
        }
      }
    ]
  }
}

// Link DNS Zone to VNet
resource adlsDnsVNetLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: adlsDnsZone
  name: 'link-${vnetName}'
  location: 'global'
  properties: {
    virtualNetwork: {
      id: vnetId
    }
    registrationEnabled: false
  }
}
```

### Private Endpoint for Key Vault

```bicep
resource kvPrivateEndpoint 'Microsoft.Network/privateEndpoints@2023-09-01' = {
  name: 'pe-kv-fabric-${environment}'
  location: location
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-kv'
        properties: {
          privateLinkServiceId: keyVaultId
          groupIds: ['vault']
        }
      }
    ]
  }
}

resource kvDnsZone 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  name: 'privatelink.vaultcore.azure.net'
  location: 'global'
}
```

### Private Endpoint for Event Hubs

```bicep
resource ehPrivateEndpoint 'Microsoft.Network/privateEndpoints@2023-09-01' = {
  name: 'pe-eh-fabric-${environment}'
  location: location
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-eh'
        properties: {
          privateLinkServiceId: eventHubNamespaceId
          groupIds: ['namespace']
        }
      }
    ]
  }
}

resource ehDnsZone 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  name: 'privatelink.servicebus.windows.net'
  location: 'global'
}
```

### NSG Rules for Private Endpoint Subnet

```bicep
resource peNsg 'Microsoft.Network/networkSecurityGroups@2023-09-01' = {
  name: 'nsg-pe-fabric-${environment}'
  location: location
  properties: {
    securityRules: [
      {
        name: 'AllowFabricManagedVNetInbound'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourceAddressPrefix: '10.1.2.0/24'  // Managed VNet range
          destinationAddressPrefix: '10.1.1.0/24'
          destinationPortRange: '443'
          sourcePortRange: '*'
        }
      }
      {
        name: 'AllowHubInbound'
        properties: {
          priority: 200
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourceAddressPrefix: '10.0.0.0/16'  // Hub VNet
          destinationAddressPrefix: '10.1.1.0/24'
          destinationPortRange: '443'
          sourcePortRange: '*'
        }
      }
      {
        name: 'DenyAllInbound'
        properties: {
          priority: 4096
          direction: 'Inbound'
          access: 'Deny'
          protocol: '*'
          sourceAddressPrefix: '*'
          destinationAddressPrefix: '*'
          destinationPortRange: '*'
          sourcePortRange: '*'
        }
      }
    ]
  }
}
```

### DNS Resolution Verification

```powershell
# Verify Private Endpoint DNS resolution
nslookup stfabriclz.dfs.core.windows.net
# Expected: Returns private IP (10.1.1.4), NOT public IP

nslookup kvfabric.vault.azure.net
# Expected: Returns private IP (10.1.1.5)

# Verify from within VNet (Azure Bastion or VM)
Resolve-DnsName stfabriclz.privatelink.dfs.core.windows.net
# Expected: A record pointing to 10.1.1.4
```

---

## 🌐 Managed VNet

### Workspace-Level Network Isolation

Fabric Managed VNet provides network isolation for Spark compute, pipelines, and dataflows at the workspace level. When enabled, all outbound traffic from these workloads traverses the Managed VNet, and you can control egress through managed private endpoints.

```mermaid
flowchart TB
    subgraph FabricWorkspace["Fabric Workspace (Managed VNet Enabled)"]
        subgraph ManagedVNet["Managed VNet (Fabric-Managed)"]
            Spark["Spark Sessions"]
            Pipeline["Pipeline Activities"]
            DF["Dataflow Gen2"]
        end
        subgraph ManagedPE["Managed Private Endpoints"]
            MPE1["→ ADLS Gen2"]
            MPE2["→ Key Vault"]
            MPE3["→ Event Hubs"]
            MPE4["→ SQL Server (on-prem)"]
        end
    end

    ManagedVNet -->|Outbound via| ManagedPE
    ManagedPE -->|Private connectivity| AzureServices["Azure Services"]

    style ManagedVNet fill:#e8f5e9
    style ManagedPE fill:#e3f2fd
```

### Enabling Managed VNet

```python
# Enable Managed VNet on a Fabric workspace via REST API
import requests
from azure.identity import DefaultAzureCredential

def enable_managed_vnet(workspace_id: str):
    """Enable Managed VNet for a Fabric workspace."""
    credential = DefaultAzureCredential()
    token = credential.get_token("https://api.fabric.microsoft.com/.default")

    url = f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}"

    payload = {
        "properties": {
            "managedVirtualNetworkEnabled": True
        }
    }

    response = requests.patch(
        url,
        json=payload,
        headers={
            "Authorization": f"Bearer {token.token}",
            "Content-Type": "application/json"
        }
    )
    response.raise_for_status()
    return response.json()
```

### Creating Managed Private Endpoints

```python
def create_managed_private_endpoint(
    workspace_id: str,
    name: str,
    target_resource_id: str,
    group_id: str,
):
    """Create a managed private endpoint in a Fabric workspace."""
    credential = DefaultAzureCredential()
    token = credential.get_token("https://api.fabric.microsoft.com/.default")

    url = (
        f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}"
        f"/managedPrivateEndpoints"
    )

    payload = {
        "name": name,
        "properties": {
            "privateLinkResourceId": target_resource_id,
            "groupId": group_id,
        }
    }

    response = requests.post(
        url,
        json=payload,
        headers={
            "Authorization": f"Bearer {token.token}",
            "Content-Type": "application/json"
        }
    )
    response.raise_for_status()
    return response.json()

# Create managed PE for ADLS Gen2
create_managed_private_endpoint(
    workspace_id="workspace-guid",
    name="mpe-adls-landing",
    target_resource_id="/subscriptions/.../Microsoft.Storage/storageAccounts/stfabriclz",
    group_id="dfs"
)
```

### Managed VNet Considerations

| Aspect | Detail |
|--------|--------|
| Scope | Workspace-level (all Spark/Pipeline/Dataflow workloads) |
| Outbound traffic | All outbound routed through Managed VNet |
| Managed PE approval | Target resource owner must approve the PE connection |
| Performance | Minimal latency impact (~1-2ms additional) |
| Internet access | Blocked by default; must use managed PE for external connectivity |
| Supported workloads | Spark, Data Pipeline, Dataflow Gen2 |
| Not supported | Power BI, Eventhouse (use tenant-level controls) |

---

## 🛡️ IP Firewall

### Overview

Corrected 2026-12-04. An earlier version of this section said the IP firewall was GA since March 2026, operated at tenant and workspace levels, and showed Python that called `PATCH /v1/admin/tenantsettings` with a `firewallRules` payload and `POST /v1/workspaces/{id}/firewallRules`. Those endpoints and payloads are not in the Fabric REST API reference or the Learn articles and were removed.

What Microsoft Learn documents is a **workspace IP firewall** (see [Set up workspace IP firewall rules](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up)) that restricts inbound access to one workspace from approved public IP addresses. The capability matrix records its stage as **unconfirmed** (2026-12-05): an earlier preview reading came from a tenant-setting label ( *Configure workspace IP firewall rules (preview)* and *Allow inbound trusted resources (preview)*. There is **no tenant-level IP allow-list** in Fabric; tenant-wide network control is **tenant-level Private Link plus Block Public Internet Access** (below) and Microsoft Entra Conditional Access (location conditions).

### Choosing the inbound control

| Need | Control | Status | Notes |
|---|---|---|---|
| Whole tenant reachable only from your virtual networks | Tenant-level Private Link and **Block Public Internet Access** | GA | Two tenant settings (Azure Private Links, Block Public Internet Access) under OneLake catalog > Govern > Configurations > Tenant settings; takes about 10-20 minutes to apply; some scenarios are unsupported and are blocked when public access is blocked; tenant migration is blocked while Private Link is on |
| One sensitive workspace reachable only from your virtual networks | Workspace-level Private Link, plus workspace inbound access protection (deny public access) | GA | F SKUs only; tenant setting *Configure workspace-level inbound network rules*; re-register the `Microsoft.Fabric` resource provider; about 30 minutes to apply; one private link service per workspace; not available in GCC High; the Capacity Metrics app is not supported on workspaces with workspace-level private links |
| One workspace reachable only from approved public IPs | Workspace IP firewall rules | **Stage unconfirmed** (no stage label in current Learn text) | Workspace admin; workspace on a Fabric or trial capacity; configured in Workspace settings > Inbound networking, or with the REST API |
| Partner tenants reach a workspace privately | Cross-tenant connections using workspace-level private links | GA | `Microsoft.Fabric` resource provider registered in both tenants |
| Spark or other workloads reach private data sources | Managed private endpoints | GA (Eventstream managed private endpoints are preview) | See the next sections |

**Tenant-level Private Link resource.** Create the Azure private link service with type `Microsoft.PowerBI/privateLinkServicesForPowerBI` (use that type even though it is created for Fabric) and connect private endpoints to it with target sub-resource `Tenant`.

**Workspace-level Private Link resource.** Create the private link service with type `Microsoft.Fabric/privateLinkServicesForFabric`, scoped to the workspace, and connect private endpoints with target sub-resource `workspace`. The workspace GUID is the value after `group=` in the workspace URL. Workspace private links secure supported ingestion, querying, monitoring and Eventhouse reuse; extensibility workloads are blocked under workspace private link.

**Workspace IP firewall (stage unconfirmed), documented REST calls.** All use `https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/networking/...` with a Microsoft Entra token for the Fabric API:

```python
# Documented shape (not executed in Fabric). Placeholders only; use real rule names and
# addresses for your site and do not apply to a production workspace without approval.
import requests
from azure.identity import DefaultAzureCredential

BASE = "https://api.fabric.microsoft.com/v1/workspaces/<workspace-id>/networking"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Read current IP rules
requests.get(f"{BASE}/communicationpolicy/inbound/firewall", headers=headers, timeout=30).raise_for_status()

# Set IP rules (replaces the rule list)
body = {"rules": [{"displayName": "analyst-vpn", "value": "<ip-or-cidr>"}]}
requests.put(f"{BASE}/communicationpolicy/inbound/firewall", json=body, headers=headers, timeout=30).raise_for_status()

# Deny public access by default for the workspace (the policy API)
policy = {"inbound": {"publicAccessRules": {"defaultAction": "Deny"}}}
requests.put(f"{BASE}/communicationPolicy", json=policy, headers=headers, timeout=30).raise_for_status()
```

**Verify:** from an allowed address, open the workspace and read an item; from a disallowed address the same request is refused. Perform the denial check as a role-negative test before relying on the rule. **Roll back:** set the workspace connection setting back to allow public access (or `defaultAction` to `Allow`) and remove the rules. A misconfigured firewall can lock out the people who must fix it, so keep one approved address or a workspace-level private link available to the workspace admins first.

Walkthrough: [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md); feature page: [Network isolation, OAP and keys](../features/network-isolation-oap-and-keys.md). Coverage rows: `ops-tenant-private-link`, `ops-workspace-private-link`, `ops-workspace-inbound-access-protection`, `ops-cross-tenant-workspace-private-link`, `ops-workspace-ip-firewall`, `ops-managed-private-endpoints`, `ops-managed-private-endpoints-eventstream`, `ops-conditional-access`.


### IP Firewall Rules Matrix

| Rule Name | IP Range | Scope | Purpose |
|-----------|----------|-------|---------|
| Corporate HQ | 203.0.113.0/24 | Tenant | Office access |
| VPN Gateway | 198.51.100.1 | Tenant | Remote workers |
| GitHub Actions | 20.42.0.0/24 | Workspace (CI) | CI/CD pipelines |
| Gaming Commission | 192.168.50.0/24 | Workspace (Compliance) | Regulatory access |
| Analyst VPN | 10.100.0.0/24 | Workspace (Analytics) | BI team |
| Federal VPN | 10.200.0.0/16 | Workspace (Federal) | Agency analysts |

### Conditional Access Integration

Combine IP Firewall with Entra ID Conditional Access for defense-in-depth:

```mermaid
flowchart LR
    User[User Request] --> CA{Conditional Access}
    CA -->|Pass| IPFw{IP Firewall}
    CA -->|Fail| Block1[❌ Blocked<br/>Non-compliant device]
    IPFw -->|Allowed IP| Auth{Fabric Auth}
    IPFw -->|Blocked IP| Block2[❌ Blocked<br/>Unknown network]
    Auth -->|Authorized| Access[✅ Fabric Access]
    Auth -->|Unauthorized| Block3[❌ Blocked<br/>No permission]

    style Block1 fill:#ea4335,color:#fff
    style Block2 fill:#ea4335,color:#fff
    style Block3 fill:#ea4335,color:#fff
    style Access fill:#34a853,color:#fff
```

---

## 🏢 On-Premises Connectivity

### Self-Hosted Integration Runtime (SHIR)

SHIR enables Fabric pipelines to access on-premises data sources through an outbound HTTPS connection (no inbound ports required).

```mermaid
flowchart LR
    subgraph OnPrem["On-Premises Network"]
        Oracle[(Oracle DB)]
        SAP[(SAP HANA)]
        FileShare[(File Shares)]
        SHIR[Self-Hosted IR<br/>Windows VM]
    end

    subgraph Azure["Azure Cloud"]
        ServiceBus[Service Bus Relay<br/>*.servicebus.windows.net]
        Fabric[Microsoft Fabric<br/>Pipeline Activities]
    end

    Oracle -->|JDBC| SHIR
    SAP -->|ODBC| SHIR
    FileShare -->|SMB/CIFS| SHIR
    SHIR -->|Outbound HTTPS :443| ServiceBus
    ServiceBus <-->|Relay| Fabric

    style SHIR fill:#fbbc04,color:#000
```

### SHIR Network Requirements

| Endpoint | Port | Protocol | Direction | Purpose |
|----------|------|----------|-----------|---------|
| `*.servicebus.windows.net` | 443 | HTTPS | Outbound | IR communication channel |
| `login.microsoftonline.com` | 443 | HTTPS | Outbound | Entra ID authentication |
| `*.core.windows.net` | 443 | HTTPS | Outbound | Data transfer to Azure Storage |
| `download.microsoft.com` | 443 | HTTPS | Outbound | IR auto-update |
| On-prem data source | Varies | TCP | Inbound (to source) | Data extraction |

### ExpressRoute Configuration

For high-bandwidth, low-latency connectivity between on-premises data centers and Azure:

```bicep
// ExpressRoute Gateway in Hub VNet
resource expressRouteGateway 'Microsoft.Network/virtualNetworkGateways@2023-09-01' = {
  name: 'ergw-fabric-hub'
  location: location
  properties: {
    gatewayType: 'ExpressRoute'
    sku: {
      name: 'ErGw1AZ'  // Zone-redundant
      tier: 'ErGw1AZ'
    }
    ipConfigurations: [
      {
        name: 'default'
        properties: {
          publicIPAddress: {
            id: erGatewayPublicIp.id
          }
          subnet: {
            id: gatewaySubnetId
          }
        }
      }
    ]
  }
}

// Connection to ExpressRoute circuit
resource expressRouteConnection 'Microsoft.Network/connections@2023-09-01' = {
  name: 'con-er-onprem'
  location: location
  properties: {
    connectionType: 'ExpressRoute'
    virtualNetworkGateway1: {
      id: expressRouteGateway.id
    }
    peer: {
      id: expressRouteCircuitId
    }
    authorizationKey: expressRouteAuthKey
    routingWeight: 0
  }
}
```

### Site-to-Site VPN (Alternative)

```bicep
// VPN Gateway (for environments without ExpressRoute)
resource vpnGateway 'Microsoft.Network/virtualNetworkGateways@2023-09-01' = {
  name: 'vpngw-fabric-hub'
  location: location
  properties: {
    gatewayType: 'Vpn'
    vpnType: 'RouteBased'
    sku: {
      name: 'VpnGw2AZ'
      tier: 'VpnGw2AZ'
    }
    ipConfigurations: [
      {
        name: 'default'
        properties: {
          publicIPAddress: {
            id: vpnGatewayPublicIp.id
          }
          subnet: {
            id: gatewaySubnetId
          }
        }
      }
    ]
  }
}

// Local Network Gateway (on-premises)
resource localNetworkGateway 'Microsoft.Network/localNetworkGateways@2023-09-01' = {
  name: 'lgw-onprem-dc'
  location: location
  properties: {
    gatewayIpAddress: onPremPublicIp
    localNetworkAddressSpace: {
      addressPrefixes: [
        '172.16.0.0/12'  // On-premises CIDR
      ]
    }
  }
}
```

---

## 🎰 Casino Network Requirements

### Gaming Commission Network Compliance

Casino network architectures must satisfy gaming commission requirements for data isolation, monitoring access, and regulatory reporting connectivity.

```mermaid
flowchart TB
    subgraph CasinoFloor["Casino Floor Network (Isolated VLAN)"]
        Slots[Slot Machines<br/>5,000+ devices]
        Tables[Table Game Systems]
        Surv[Surveillance System]
        IoTGw[IoT Gateway<br/>Edge Device]
    end

    subgraph CasinoBack["Casino Back Office"]
        CMS[Casino Management System]
        Compliance[Compliance Server]
        SHIR_C[Self-Hosted IR]
    end

    subgraph GamingComm["Gaming Commission"]
        RegAccess[Regulatory Access<br/>Dedicated VPN Tunnel]
        Audit[Audit Portal]
    end

    subgraph Azure["Azure (Fabric)"]
        PE_Casino[Private Endpoints]
        Fabric_Casino[Fabric Workspace<br/>Casino Analytics]
    end

    Slots --> IoTGw
    Tables --> IoTGw
    IoTGw -->|HTTPS| CMS
    CMS --> SHIR_C
    SHIR_C -->|Outbound HTTPS| PE_Casino
    PE_Casino --> Fabric_Casino
    RegAccess -->|Dedicated S2S VPN| Fabric_Casino
    Compliance -->|FinCEN BSA| Audit

    style CasinoFloor fill:#fff3e0
    style GamingComm fill:#fce4ec
```

### Casino Network Security Controls

| Requirement | Standard | Implementation |
|-------------|----------|----------------|
| Floor network isolation | NIGC MICS §542.17 | Separate VLAN, no internet access |
| Regulatory access | State gaming commission | Dedicated VPN tunnel with IP whitelist |
| Data encryption in transit | PCI DSS 4.0 §4.1 | TLS 1.2+ on all connections |
| Network monitoring | PCI DSS 4.0 §10.6 | NSG flow logs + Azure Firewall logs |
| Segmentation testing | PCI DSS 4.0 §11.4 | Quarterly network penetration tests |
| Secure remote access | PCI DSS 4.0 §8.4 | MFA + Conditional Access + VPN |
| Wireless security | PCI DSS 4.0 §11.2 | No wireless on gaming floor VLAN |

### Casino IP Firewall Rules

Illustrative workspace IP firewall (stage unconfirmed) rules in the documented `rules` body shape (`displayName`, `value` as a single IP or CIDR). All addresses are documentation placeholders from private or reserved ranges; the regulator and FinCEN rows are examples of the kind of entry a security team would obtain from the agency, not published ranges. The earlier `startIpAddress`/`endIpAddress` shape is not part of the documented API.

```python
CASINO_FIREWALL_RULES = {
    "rules": [
        {"displayName": "CasinoHQ-BackOffice", "value": "10.50.0.0/24"},
        {"displayName": "GamingCommission-NV-example", "value": "192.0.2.0/28"},
        {"displayName": "GamingCommission-NJ-example", "value": "198.51.100.0/28"},
        {"displayName": "CICD-runner-example", "value": "203.0.113.0/25"},
    ]
}
```


---

## 🏛️ Federal Network Requirements

### FedRAMP Network Controls

| Control ID | Control Name | Implementation |
|-----------|-------------|----------------|
| **AC-17** | Remote Access | VPN + Conditional Access + MFA for all remote users |
| **AC-17(1)** | Automated Monitoring/Control | Azure Firewall logging + NSG flow logs |
| **AC-17(2)** | Protection of Confidentiality/Integrity | TLS 1.2+ + Private Endpoints |
| **CA-3** | Information Exchange | Managed PE for cross-boundary data flows |
| **SC-7** | Boundary Protection | Azure Firewall + NSG + IP Firewall |
| **SC-7(3)** | Access Points | Limited to Private Endpoints + VPN gateway |
| **SC-7(4)** | External Telecommunications Services | ExpressRoute with Microsoft peering |
| **SC-7(5)** | Deny by Default / Allow by Exception | NSG default deny + explicit allow rules |
| **SC-7(8)** | Route Traffic to Proxy | Azure Firewall for egress inspection |
| **SC-7(18)** | Fail Secure | NSG default deny ensures fail-closed |
| **SC-8** | Transmission Confidentiality | TLS 1.2+ minimum on all connections |
| **SC-8(1)** | Cryptographic Protection | TLS 1.2+ with approved cipher suites |

### TIC 3.0 Compliance

Trusted Internet Connections (TIC) 3.0 requires federal agencies to protect the boundary between agency networks and external services, including cloud.

```mermaid
flowchart TB
    subgraph Agency["Federal Agency Network"]
        Users_Fed[Agency Users]
        TIC[TIC 3.0 Gateway<br/>MTIPS/EIS]
    end

    subgraph Azure["Azure (GCC High: US Gov Virginia / Texas)"]
        subgraph HubGov["Hub VNet (Gov)"]
            FW_Gov[Azure Firewall<br/>IDPS Enabled]
            VPN_Gov[VPN Gateway]
        end
        subgraph FabricGov["Fabric Spoke (Gov)"]
            PE_Gov[Tenant-level Private Link]
        end
    end

    Users_Fed --> TIC
    TIC -->|ExpressRoute / VPN| VPN_Gov
    VPN_Gov --> FW_Gov
    FW_Gov --> PE_Gov

    style Agency fill:#fff3e0
    style Azure fill:#e3f2fd
```

!!! warning "GCC High network controls"
    In Fabric for GCC High, **tenant-level Private Link** is supported, but **workspace-level Private Link** and outbound access protection are not (as of December 2026; [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). Managed private endpoints and workspace-scoped isolation patterns elsewhere on this page apply to Commercial Fabric. See [Microsoft Fabric for US Government](../features/fabric-us-government.md).

### TIC 3.0 Use Case Mapping

| TIC 3.0 Use Case | Description | Fabric Implementation |
|-------------------|-------------|----------------------|
| **Traditional TIC** | Traffic through agency TIC access point | ExpressRoute from MTIPS to Azure |
| **Cloud with TIC** | Cloud workloads behind TIC | Azure Firewall in Hub VNet as TICAP |
| **Branch Office** | Remote offices accessing cloud | S2S VPN to Hub VNet |
| **Remote User** | Telework accessing cloud | Conditional Access + VPN + IP Firewall |

### Environment Network Requirements

| Environment | Network Isolation | Encryption | Monitoring |
|-------------|-------------------|------------|------------|
| **Commercial Fabric (incl. GCC customers)** | Workspace or tenant Private Link, managed private endpoints | TLS 1.2+ | Enhanced logging + SIEM |
| **GCC High** | Tenant-level Private Link only (no workspace Private Link) | TLS 1.2+ | Enhanced logging + SIEM |

Microsoft has not announced DoD IL4/IL5/IL6 or IC support for Fabric as of December 2026, so this page makes no impact-level claims.

### Federal Multi-Agency Network Isolation

```mermaid
flowchart TB
    subgraph SharedHub["Shared Hub VNet (10.200.0.0/16)"]
        FW_Fed[Azure Firewall<br/>Central Egress]
        VPN_Fed[VPN Gateway]
    end

    subgraph USDA_Spoke["USDA Spoke (10.201.0.0/24)"]
        PE_USDA[Private Endpoints]
        WS_USDA[USDA Workspace<br/>Managed VNet]
    end

    subgraph SBA_Spoke["SBA Spoke (10.202.0.0/24)"]
        PE_SBA[Private Endpoints]
        WS_SBA[SBA Workspace<br/>Managed VNet]
    end

    subgraph NOAA_Spoke["NOAA Spoke (10.203.0.0/24)"]
        PE_NOAA[Private Endpoints]
        WS_NOAA[NOAA Workspace<br/>Managed VNet]
    end

    SharedHub --> USDA_Spoke
    SharedHub --> SBA_Spoke
    SharedHub --> NOAA_Spoke

    USDA_Spoke -.-x SBA_Spoke
    SBA_Spoke -.-x NOAA_Spoke

    style SharedHub fill:#e3f2fd
    style USDA_Spoke fill:#e8f5e9
    style SBA_Spoke fill:#fff3e0
    style NOAA_Spoke fill:#fce4ec
```

> **Note:** Spokes are peered to the Hub only, not to each other. This prevents cross-agency network access while sharing central egress through Azure Firewall.

---

## 🔍 Troubleshooting

### Common Network Issues

#### Issue 1: Private Endpoint DNS Resolution Failure

**Symptom:** Spark notebooks fail with "Could not resolve host" when accessing ADLS Gen2.

**Cause:** Private DNS zone not linked to the Managed VNet or Hub VNet.

**Resolution:**

```powershell
# Check DNS zone VNet links
az network private-dns link vnet list \
  --zone-name privatelink.dfs.core.windows.net \
  --resource-group rg-dns-zones \
  --output table

# Add missing VNet link
az network private-dns link vnet create \
  --name "link-fabric-spoke" \
  --zone-name privatelink.dfs.core.windows.net \
  --resource-group rg-dns-zones \
  --virtual-network /subscriptions/.../virtualNetworks/vnet-fabric-spoke \
  --registration-enabled false
```

#### Issue 2: SHIR Cannot Connect to Service Bus

**Symptom:** Self-Hosted Integration Runtime shows "Offline" status.

**Cause:** Corporate firewall blocking outbound HTTPS to `*.servicebus.windows.net`.

**Resolution:**

```powershell
# Test connectivity from SHIR machine
Test-NetConnection -ComputerName "ir-relay.servicebus.windows.net" -Port 443

# If blocked, add firewall exception for:
# *.servicebus.windows.net:443 (HTTPS)
# *.frontend.clouddatahub.net:443 (HTTPS)
```

#### Issue 3: IP Firewall Blocking Legitimate Users

**Symptom:** Users receive "403 Forbidden" when accessing Fabric portal.

**Cause:** User's IP not in the allowed IP ranges, or VPN assigns a different IP.

**Resolution:**

```python
# Check current IP against firewall rules
import requests

def check_my_ip():
    """Get current public IP to verify against firewall rules."""
    response = requests.get("https://api.ipify.org?format=json")
    return response.json()["ip"]

# Add the IP to firewall rules if legitimate
current_ip = check_my_ip()
print(f"Current IP: {current_ip}")
# Then add it through Workspace settings > Inbound networking, or the documented
# PUT .../networking/communicationpolicy/inbound/firewall call (workspace IP firewall stage is unconfirmed)
```

#### Issue 4: Managed Private Endpoint Pending Approval

**Symptom:** Managed PE status shows "Pending" indefinitely.

**Cause:** The target resource owner has not approved the PE connection.

**Resolution:**

```bash
# List pending PE connections on the target resource
az network private-endpoint-connection list \
  --name stfabriclz \
  --resource-group rg-fabric-prod \
  --type Microsoft.Storage/storageAccounts \
  --output table

# Approve the pending connection
az network private-endpoint-connection approve \
  --name <connection-name> \
  --resource-name stfabriclz \
  --resource-group rg-fabric-prod \
  --type Microsoft.Storage/storageAccounts
```

#### Issue 5: ExpressRoute Latency Spikes

**Symptom:** Data pipeline performance degrades during business hours.

**Cause:** ExpressRoute circuit bandwidth saturation.

**Resolution:**

```kql
// Monitor ExpressRoute circuit utilization
AzureMetrics
| where ResourceProvider == "MICROSOFT.NETWORK"
| where ResourceType == "EXPRESSROUTECIRCUITS"
| where MetricName == "BitsInPerSecond" or MetricName == "BitsOutPerSecond"
| summarize AvgBits = avg(Average), MaxBits = max(Maximum)
    by bin(TimeGenerated, 5m), MetricName
| extend AvgMbps = AvgBits / 1_000_000
| render timechart
```

### Network Diagnostic Commands

```powershell
# Comprehensive network diagnostic checklist
# 1. Verify Private Endpoint resolution
nslookup stfabriclz.dfs.core.windows.net

# 2. Test HTTPS connectivity to Fabric
Test-NetConnection -ComputerName "api.fabric.microsoft.com" -Port 443

# 3. Test HTTPS connectivity to ADLS
Test-NetConnection -ComputerName "stfabriclz.dfs.core.windows.net" -Port 443

# 4. Check NSG flow logs for blocked traffic
az network watcher flow-log show \
  --nsg nsg-pe-fabric-prod \
  --resource-group rg-fabric-prod

# 5. Verify Azure Firewall rules
az network firewall rule-collection-group list \
  --firewall-name fw-fabric-hub \
  --resource-group rg-hub
```

---

## ⚠️ Limitations

| Limitation | Details | Workaround |
|-----------|---------|------------|
| **Private Link scope and exceptions** | Tenant-level Private Link with Block Public Internet Access routes the portal, OneLake and SQL endpoints privately, but some scenarios are unsupported and blocked (for example Eventhouse direct-ingestion destinations, Activator destinations, email subscriptions, Warehouse visual query, some mirroring types) | Check the [security feature availability matrix](https://learn.microsoft.com/fabric/security/security-feature-availability) per item type before enabling |
| **Managed VNet not for Power BI** | Power BI datasets/reports do not use Managed VNet | Use tenant-level Private Link + Conditional Access, or the workspace IP firewall (preview) |
| **Eventhouse networking** | Eventhouse does not support Managed VNet | Use tenant-level controls; encrypt data in transit |
| **IP Firewall stage unconfirmed** | Learn carries no stage label for the workspace IP firewall (unconfirmed 2026-12-05); changes can take minutes to propagate and VPN reconnects change the source address | Use CIDR ranges, keep a break-glass path (private link or approved address), do not make it the only control for regulated data |
| **Managed PE approval** | Each PE requires manual approval on the target resource | Automate approval via Azure Policy or scripting |
| **SHIR single-VNet** | SHIR can only be in one VNet at a time | Deploy multiple SHIR nodes in different VNets if needed |
| **Cross-region Private Endpoints** | Private Endpoints must be in the same region as the VNet | Deploy PEs in each region's VNet |
| **DNS complexity** | Private DNS zones require careful planning for split-horizon DNS | Use Azure Private DNS Resolver for hybrid scenarios |

---

## 📚 References

### Microsoft Documentation

- [Fabric network security overview](https://learn.microsoft.com/fabric/security/security-overview)
- [Private endpoints for Fabric](https://learn.microsoft.com/fabric/security/security-private-links-overview)
- [Managed VNet for Fabric](https://learn.microsoft.com/fabric/security/security-managed-vnets-fabric-overview)
- [Workspace IP firewall rules (stage unconfirmed)](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up)
- [Self-Hosted Integration Runtime](https://learn.microsoft.com/azure/data-factory/create-self-hosted-integration-runtime)
- [Azure Private Link](https://learn.microsoft.com/azure/private-link/private-link-overview)
- [Azure Private DNS zones](https://learn.microsoft.com/azure/dns/private-dns-overview)
- [Azure ExpressRoute](https://learn.microsoft.com/azure/expressroute/expressroute-introduction)

### Network Design

- [Azure hub-spoke network topology](https://learn.microsoft.com/azure/architecture/networking/architecture/hub-spoke)
- [Azure Firewall architecture](https://learn.microsoft.com/azure/firewall/overview)
- [NSG best practices](https://learn.microsoft.com/azure/virtual-network/network-security-group-how-it-works)

### Compliance

- [FedRAMP SC control family](https://www.fedramp.gov/assets/resources/documents/FedRAMP_Security_Controls_Baseline.xlsx)
- [TIC 3.0 reference architecture](https://www.cisa.gov/sites/default/files/publications/CISA_TIC%203.0_Vol.%203_Cloud_Use_Case.pdf)
- [PCI DSS v4.0 network requirements](https://www.pcisecuritystandards.org/)
- [NIGC MICS §542.17 IT standards](https://www.nigc.gov/compliance/minimum-internal-control-standards)
- [NIST SP 800-53 SC controls](https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final)

---

## Related Documents

- [Customer-Managed Keys](./customer-managed-keys.md) -- Key Vault network configuration for CMK
- [Outbound Access Protection](./outbound-access-protection.md) -- Tenant-level outbound network controls
- [OneLake Security](../features/onelake-security.md) -- Data-level security within OneLake
- [Data Governance Deep Dive](./data-governance-deep-dive.md) -- Access controls and compliance
- [Disaster Recovery & BCDR](./disaster-recovery-bcdr.md) -- DR network configuration

---

[Back to Best Practices Index](./index.md) | [Back to Documentation](../index.md)
