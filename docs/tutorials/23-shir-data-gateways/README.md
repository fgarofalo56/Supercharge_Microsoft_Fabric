[Home](../../index.md) > [Tutorials](../index.md) > SHIR & Data Gateways

# 🔌 Tutorial 23: Self-Hosted Integration Runtime & Data Gateways {#tutorial-23-self-hosted-integration-runtime--data-gateways}

> **Last Updated**: 2026-04-15 | **Version**: 2.0
> **Status**: ✅ Final | **Maintainer**: Documentation Team

<div align="center" markdown>

![Difficulty](https://img.shields.io/badge/Difficulty-Advanced-red?style=for-the-badge)
![Category](https://img.shields.io/badge/Category-Data_Gateway-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Capability refresh note (2026-12-04): SHIR is not a Fabric component"
    Microsoft Learn's [Fabric Data Factory vs Azure Data Factory comparison](https://learn.microsoft.com/fabric/data-factory/compare-fabric-data-factory-and-azure-data-factory) maps the **self-hosted integration runtime to the on-premises data gateway** in Fabric: the SHIR supports Data Factory, Azure Synapse Analytics, Azure Machine Learning studio and Azure Purview, while the on-premises data gateway (OPDG) supports Fabric dataflow Gen2, Fabric pipeline, Fabric copy job and Fabric mirroring (plus Power BI and other Microsoft services). **Part 1 (SHIR) therefore applies to your source Azure Data Factory or Synapse estate** (for example while migrating with [Tutorial 41](../41-synapse-to-fabric/README.md)); it is retained for that reason and cannot be registered as a Fabric item. Fabric pipelines need OPDG version 3000.214.2 or later; mirroring Oracle needs 3000.282.5 or later. For private-network sources you can also use a **virtual network (VNet) data gateway**, currently available for P, F and A4+ SKUs (F8 and above recommended, though all F SKUs work). MDF transforms in Dataflow Gen2 do **not** support OPDG or VNet gateways. See the [capability-refresh gateway walkthrough](../capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md) and [VNet data gateway feature page](../../features/vnet-data-gateway.md). Nothing here was executed in Fabric.

## 🎯 Overview

This tutorial provides comprehensive guidance on implementing Self-Hosted Integration Runtime (SHIR) and On-Premises Data Gateways for Microsoft Fabric. Essential for connecting to on-premises data sources, private networks, and legacy systems.

![Fabric Data Engineering](https://learn.microsoft.com/en-us/fabric/data-engineering/media/lakehouse-overview/lakehouse-overview.gif)

*Source: [Lakehouse Overview](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-overview)*

**Duration:** 2-3 hours
**Level:** Intermediate to Advanced
**Prerequisites:**
- Windows Server 2016+ or Windows 10/11 machine
- .NET Framework 4.7.2+
- Network access to on-premises data sources
- Fabric workspace admin access

---

## 📚 Learning Objectives

By the end of this tutorial, you will be able to:

- Install and configure Self-Hosted Integration Runtime
- Set up On-Premises Data Gateway
- Configure high availability clustering
- Connect to various on-premises data sources
- Monitor and troubleshoot gateway connections
- Implement security best practices

---

## 🛠️ Part 1: Self-Hosted Integration Runtime (SHIR) (Azure Data Factory / Synapse source side)

> **Scope:** the SHIR is an Azure Data Factory and Synapse component. Use Part 2 (on-premises data gateway) for Fabric workloads.

### Understanding SHIR vs Data Gateway

| Feature | SHIR | On-Premises Data Gateway |
|---------|------|--------------------------|
| **Primary Use** | Azure Data Factory / Synapse pipelines | Power BI, Fabric pipelines, Copy jobs, Dataflows Gen2 and mirroring |
| **Fabric support** | Not a Fabric item (Fabric maps it to the gateway) | Supported by Fabric pipeline, Copy job, Dataflow Gen2 and mirroring |
| **Credential storage** | Stored locally on SHIR nodes; Azure Key Vault supported | Stored centrally in the gateway cloud service; no Key Vault integration |
| **Best For** | ADF/Synapse ETL/ELT pipelines | Fabric and Power BI on-premises connectivity |

### Step 1.1: Download and Install SHIR

**System Requirements:**
- Windows Server 2016/2019/2022 or Windows 10/11
- 4 cores, 8 GB RAM minimum (8 cores, 16 GB recommended)
- .NET Framework 4.7.2+
- 100 GB disk space

```powershell
# Download SHIR installer
$downloadUrl = "https://go.microsoft.com/fwlink/?linkid=839822"
$installerPath = "C:\Temp\IntegrationRuntime.msi"

# Create directory if not exists
New-Item -ItemType Directory -Path "C:\Temp" -Force

# Download installer
Invoke-WebRequest -Uri $downloadUrl -OutFile $installerPath

# Install silently
Start-Process msiexec.exe -Wait -ArgumentList "/i $installerPath /quiet"

Write-Host "SHIR installation complete"
```

### Step 1.2: Register SHIR with Azure Data Factory / Synapse

1. **Get the registration key from the Azure Data Factory or Synapse workspace** (not from Fabric):
   - Open the factory or workspace that owns the integration runtime (Manage > Integration runtimes)
   - Create a self-hosted integration runtime and copy its authentication key
   - Fabric's **Manage connections and gateways** page registers on-premises data gateways, not integration runtimes (see Part 2)

2. **Register via Configuration Manager:**

```powershell
# Open SHIR Configuration Manager
$configManager = "C:\Program Files\Microsoft Integration Runtime\5.0\Shared\IntegrationRuntimeConfigurationManager.exe"

# Register with key (interactive)
Start-Process $configManager

# Or register via PowerShell
$registrationKey = "YOUR_REGISTRATION_KEY_HERE"

# Using dmgcmd.exe for registration
$dmgcmd = "C:\Program Files\Microsoft Integration Runtime\5.0\Shared\dmgcmd.exe"
& $dmgcmd -RegisterNewNode $registrationKey
```

### Step 1.3: Configure SHIR Settings

```powershell
# Configure concurrent jobs (adjust based on your hardware)
# Default is 20, increase for high-throughput scenarios
$dmgcmd = "C:\Program Files\Microsoft Integration Runtime\5.0\Shared\dmgcmd.exe"

# Set concurrent jobs limit
& $dmgcmd -SetConcurrentJobsLimit 40

# Enable auto-update
& $dmgcmd -EnableAutoUpdate

# Configure custom logging
& $dmgcmd -SetDiagnosticLevel "Verbose"
```

### Step 1.4: Configure Network Settings

```powershell
# Configure proxy (if required)
# Open Configuration Manager > Settings > Network

# Or via command line
$dmgcmd = "C:\Program Files\Microsoft Integration Runtime\5.0\Shared\dmgcmd.exe"

# Set proxy
& $dmgcmd -SetProxySettings "http://proxy.contoso.com:8080" "domain\username" "password"

# Configure firewall rules
New-NetFirewallRule -DisplayName "SHIR Outbound HTTPS" `
    -Direction Outbound `
    -Protocol TCP `
    -LocalPort 443 `
    -Action Allow

New-NetFirewallRule -DisplayName "SHIR Outbound Service Bus" `
    -Direction Outbound `
    -Protocol TCP `
    -LocalPort 9350-9354 `
    -Action Allow
```

### Step 1.5: Create SHIR High Availability Cluster

```powershell
# On primary node (already registered)
# Get Node Name from Configuration Manager

# On secondary node - install SHIR first, then:
$dmgcmd = "C:\Program Files\Microsoft Integration Runtime\5.0\Shared\dmgcmd.exe"

# Join existing cluster using the same registration key
$registrationKey = "YOUR_REGISTRATION_KEY_HERE"
& $dmgcmd -RegisterNewNode $registrationKey

# The node will automatically join the cluster
# Verify in Fabric portal: Settings > Manage connections and gateways
```

---

## 🔌 Part 2: On-Premises Data Gateway

### Step 2.1: Download and Install Gateway

```powershell
# Download On-Premises Data Gateway
$gatewayUrl = "https://go.microsoft.com/fwlink/?LinkId=2116849"
$installerPath = "C:\Temp\GatewayInstall.exe"

Invoke-WebRequest -Uri $gatewayUrl -OutFile $installerPath

# Run installer (interactive)
Start-Process $installerPath

# Or silent install
Start-Process $installerPath -ArgumentList "/quiet" -Wait
```

### Step 2.2: Gateway Configuration Wizard

1. **Launch Gateway Configuration:**
   - Start menu > **On-premises data gateway**
   - Sign in with your Microsoft Entra ID account

2. **Register Gateway:**
   - Enter gateway name: `GW-Casino-Analytics-01`
   - Enter recovery key (save securely!)
   - Select region: Same as your Fabric capacity

3. **Configure Gateway:**
   - Add to existing cluster or create new
   - Configure network settings if needed

### Step 2.3: Add Data Sources to Gateway

**Via Fabric Portal:**

1. Navigate to **Settings** > **Manage connections and gateways**
2. Select your gateway
3. Click **+ New connection**

**SQL Server Connection:**

```json
{
  "connectionType": "Sql",
  "connectionDetails": {
    "server": "sql-casino-onprem.contoso.local",
    "database": "CasinoOperations",
    "authenticationType": "Windows"
  },
  "privacyLevel": "Organizational",
  "gateway": "GW-Casino-Analytics-01"
}
```

**Oracle Connection:**

```json
{
  "connectionType": "Oracle",
  "connectionDetails": {
    "server": "oracle-casino.contoso.local:1521/CASINO",
    "authenticationType": "Basic"
  },
  "credentials": {
    "username": "fabric_reader",
    "password": "****"
  },
  "gateway": "GW-Casino-Analytics-01"
}
```

### Step 2.4: Gateway Cluster Configuration

```powershell
# Primary Gateway is already installed
# On secondary server:

# 1. Install gateway software
# 2. During configuration, select "Add to an existing gateway cluster"
# 3. Enter the same recovery key used for primary

# Verify cluster status
# In Fabric Portal: Settings > Manage connections and gateways
# Select gateway > View cluster members
```

### Step 2.5: Load Balancing Configuration

```powershell
# Configure load balancing in gateway cluster
# Option 1: Round-robin (default)
# Option 2: Weighted routing based on CPU/memory

# Via PowerShell Gateway Management
# Note: These settings are typically configured via the portal

# Check gateway health
$gatewayCmd = "C:\Program Files\On-premises data gateway\enterprisegatewayconfigurator.exe"
& $gatewayCmd -diagnose
```

---

## 🗄️ Part 3: Connecting On-Premises Data Sources

### Step 3.1: SQL Server Connection

**Prerequisites:**
- SQL Server accessible from gateway server
- User with appropriate read permissions

**Create Connection in Fabric:** in Fabric Data Factory you create a *connection* (Settings > Manage connections and gateways > **+ New connection**), choose the on-premises data gateway from Part 2 and the SQL Server connection details. Linked services and integration-runtime references are Azure Data Factory and Synapse concepts; the JSON below is shown only as the ADF/Synapse equivalent, for comparison with a migration source. It is not a Fabric artifact.

```python
# Example: Azure Data Factory / Synapse linked service routed through a SHIR
# (ADF/Synapse equivalent for comparison; not a Fabric item)

# 1. Linked service definition
linked_service = {
    "name": "ls_sqlserver_onprem",
    "type": "SqlServer",
    "typeProperties": {
        "connectionString": "integrated security=True;data source=sql-casino.contoso.local;initial catalog=CasinoOps",
        "userName": "fabric_service",
        "password": {
            "type": "AzureKeyVaultSecret",
            "store": {
                "referenceName": "ls_keyvault",
                "type": "LinkedServiceReference"
            },
            "secretName": "sql-onprem-password"
        }
    },
    "connectVia": {
        "referenceName": "ir-onpremises",
        "type": "IntegrationRuntimeReference"
    }
}
```

### Step 3.2: File System Connection

```python
# Connect to on-premises file shares
linked_service = {
    "name": "ls_fileshare_onprem",
    "type": "FileServer",
    "typeProperties": {
        "host": "\\\\fileserver.contoso.local\\casino-data",
        "userId": "domain\\fabric_service",
        "password": {
            "type": "AzureKeyVaultSecret",
            "store": {
                "referenceName": "ls_keyvault",
                "type": "LinkedServiceReference"
            },
            "secretName": "fileshare-password"
        }
    },
    "connectVia": {
        "referenceName": "ir-onpremises",
        "type": "IntegrationRuntimeReference"
    }
}
```

### Step 3.3: Oracle Database Connection

**Prerequisites:**
- Oracle client installed on gateway server
- TNS names configured

```powershell
# Install Oracle Client on gateway server
# Download from Oracle website

# Configure tnsnames.ora
# Location: C:\app\oracle\product\19.0.0\client_1\network\admin\tnsnames.ora

$tnsContent = @"
CASINO_PROD =
  (DESCRIPTION =
    (ADDRESS = (PROTOCOL = TCP)(HOST = oracle-prod.contoso.local)(PORT = 1521))
    (CONNECT_DATA =
      (SERVER = DEDICATED)
      (SERVICE_NAME = CASINO)
    )
  )
"@

$tnsContent | Out-File "C:\app\oracle\product\19.0.0\client_1\network\admin\tnsnames.ora" -Encoding ASCII
```

### Step 3.4: SAP HANA Connection

```python
# SAP HANA requires HANA ODBC driver
# Install on gateway server first

linked_service = {
    "name": "ls_saphana_onprem",
    "type": "SapHana",
    "typeProperties": {
        "connectionString": "servernode=hana.contoso.local:30015;uid=FABRIC_USER",
        "password": {
            "type": "AzureKeyVaultSecret",
            "store": {
                "referenceName": "ls_keyvault",
                "type": "LinkedServiceReference"
            },
            "secretName": "saphana-password"
        }
    },
    "connectVia": {
        "referenceName": "ir-onpremises",
        "type": "IntegrationRuntimeReference"
    }
}
```

---

## 🚀 Part 4: Data Pipeline Examples

### Step 4.1: Copy On-Premises SQL to Fabric Lakehouse

```python
# Notebook: nb_copy_onprem_sql

# This notebook copies data from on-premises SQL Server to Bronze lakehouse
# NOTE: a direct Spark JDBC read needs its own network path to the SQL Server.
# Learn documents the on-premises data gateway for Fabric pipelines, Copy jobs,
# Dataflows Gen2 and mirroring, not for notebook JDBC; verify reachability in your tenant.

from pyspark.sql import SparkSession

# Connection parameters (use linked service in production)
jdbc_url = "jdbc:sqlserver://sql-casino.contoso.local:1433;databaseName=CasinoOps"
jdbc_properties = {
    "user": "fabric_reader",
    "password": mssparkutils.credentials.getSecret("keyvault", "sql-password"),
    "driver": "com.microsoft.sqlserver.jdbc.SQLServerDriver"
}

# Read from on-premises SQL Server
df_slots = spark.read.jdbc(
    url=jdbc_url,
    table="dbo.SlotMachineActivity",
    properties=jdbc_properties
)

# Write to Bronze lakehouse
df_slots.write.format("delta") \
    .mode("append") \
    .option("mergeSchema", "true") \
    .saveAsTable("bronze_slot_activity_onprem")

print(f"Copied {df_slots.count()} records from on-premises SQL Server")
```

### Step 4.2: Data Factory Pipeline

> **Note:** the JSON below uses Azure Data Factory / Synapse dataset and linked-service references (`DatasetReference`, `LinkedServiceReference`). Fabric pipelines reference *connections* instead and have no dataset or linked-service objects, so treat this as a migration-source illustration. For a Fabric-native on-premises copy, create a pipeline or [Copy job](../../features/copy-job-cdc.md) that uses a gateway connection.

```json
{
  "name": "pl_copy_onprem_to_bronze",
  "properties": {
    "activities": [
      {
        "name": "Copy_SQLServer_to_Lakehouse",
        "type": "Copy",
        "inputs": [
          {
            "referenceName": "ds_sqlserver_slots",
            "type": "DatasetReference"
          }
        ],
        "outputs": [
          {
            "referenceName": "ds_lakehouse_bronze",
            "type": "DatasetReference"
          }
        ],
        "typeProperties": {
          "source": {
            "type": "SqlServerSource",
            "sqlReaderQuery": "SELECT * FROM SlotActivity WHERE ActivityDate >= DATEADD(day, -1, GETDATE())"
          },
          "sink": {
            "type": "ParquetSink",
            "storeSettings": {
              "type": "LakehouseWriteSettings"
            },
            "formatSettings": {
              "type": "ParquetWriteSettings"
            }
          },
          "enableStaging": true,
          "stagingSettings": {
            "linkedServiceName": {
              "referenceName": "ls_staging_storage",
              "type": "LinkedServiceReference"
            }
          }
        }
      }
    ]
  }
}
```

### Step 4.3: Incremental Data Copy

```python
# Incremental copy pattern using watermark

# Get last watermark
last_watermark = spark.sql("""
    SELECT MAX(ingestion_timestamp) as watermark
    FROM bronze_slot_activity_onprem
""").collect()[0]["watermark"]

# If no data exists, use a default date
if last_watermark is None:
    last_watermark = "2020-01-01 00:00:00"

# Read only new records
query = f"""
(SELECT * FROM dbo.SlotMachineActivity
 WHERE ModifiedDate > '{last_watermark}') AS incremental_data
"""

df_incremental = spark.read.jdbc(
    url=jdbc_url,
    table=query,
    properties=jdbc_properties
)

# Add ingestion metadata
from pyspark.sql.functions import current_timestamp, lit

df_incremental = df_incremental.withColumn("ingestion_timestamp", current_timestamp()) \
                               .withColumn("source_system", lit("SQL_ONPREM"))

# Merge into existing table
df_incremental.write.format("delta") \
    .mode("append") \
    .saveAsTable("bronze_slot_activity_onprem")

print(f"Incrementally loaded {df_incremental.count()} new records")
```

---

## 📊 Part 5: Monitoring and Troubleshooting

### Step 5.1: Gateway Diagnostics

```powershell
# Run gateway diagnostics
$gatewayPath = "C:\Program Files\On-premises data gateway"
Set-Location $gatewayPath

# Run diagnostic tool
.\GatewayDiagnostics.exe

# Check gateway logs
$logPath = "$env:LOCALAPPDATA\Microsoft\On-premises data gateway\*.log"
Get-ChildItem $logPath | Sort-Object LastWriteTime -Descending | Select-Object -First 5

# View recent errors
Get-Content "$env:LOCALAPPDATA\Microsoft\On-premises data gateway\Gateway*.log" -Tail 100 |
    Select-String -Pattern "Error|Exception"
```

### Step 5.2: SHIR Monitoring

```powershell
# Check SHIR status
$dmgcmd = "C:\Program Files\Microsoft Integration Runtime\5.0\Shared\dmgcmd.exe"

# Get node status
& $dmgcmd -Status

# Get diagnostic information
& $dmgcmd -Diagnose

# View SHIR logs
$logPath = "$env:LOCALAPPDATA\Microsoft\Integration Runtime\5.0\Shared\*.log"
Get-ChildItem $logPath | Sort-Object LastWriteTime -Descending | Select-Object -First 5
```

### Step 5.3: Performance Monitoring Script

```powershell
# Monitor gateway performance
function Get-GatewayPerformance {
    $metrics = @{
        Timestamp = Get-Date
        CPU = (Get-Counter '\Processor(_Total)\% Processor Time').CounterSamples.CookedValue
        Memory = (Get-Counter '\Memory\Available MBytes').CounterSamples.CookedValue
        NetworkIn = (Get-Counter '\Network Interface(*)\Bytes Received/sec' |
                     Select-Object -ExpandProperty CounterSamples |
                     Measure-Object -Property CookedValue -Sum).Sum
        NetworkOut = (Get-Counter '\Network Interface(*)\Bytes Sent/sec' |
                      Select-Object -ExpandProperty CounterSamples |
                      Measure-Object -Property CookedValue -Sum).Sum
    }

    return [PSCustomObject]$metrics
}

# Collect metrics every 30 seconds for 10 minutes
$metrics = @()
for ($i = 0; $i -lt 20; $i++) {
    $metrics += Get-GatewayPerformance
    Start-Sleep -Seconds 30
}

# Export to CSV
$metrics | Export-Csv "C:\Temp\gateway_performance.csv" -NoTypeInformation
```

### Step 5.4: Common Issues and Solutions

| Issue | Symptoms | Solution |
|-------|----------|----------|
| Gateway offline | Connection refused | Check Windows service, restart gateway |
| Authentication failure | 401 errors | Verify credentials, check AD connectivity |
| Timeout errors | Slow queries timeout | Increase timeout settings, optimize queries |
| Memory exhaustion | OOM errors | Add more RAM, reduce concurrent jobs |
| Network issues | Intermittent failures | Check firewall, verify DNS resolution |

```powershell
# Quick troubleshooting commands

# 1. Check Windows service status
Get-Service -Name "PBIEgwService"
Get-Service -Name "DIAHostService"

# 2. Restart gateway service
Restart-Service -Name "PBIEgwService" -Force

# 3. Check network connectivity
Test-NetConnection -ComputerName "sql-casino.contoso.local" -Port 1433
Test-NetConnection -ComputerName "login.microsoftonline.com" -Port 443

# 4. Check DNS resolution
Resolve-DnsName "sql-casino.contoso.local"

# 5. Verify SSL certificate
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$request = [System.Net.WebRequest]::Create("https://login.microsoftonline.com")
$request.GetResponse()
```

---

## 🔒 Part 6: Security Best Practices

### Step 6.1: Service Account Configuration

```powershell
# Create dedicated service account for gateway
# In Active Directory:

# 1. Create service account
$securePassword = ConvertTo-SecureString "ComplexPassword123!" -AsPlainText -Force
New-ADUser -Name "svc-fabric-gateway" `
    -UserPrincipalName "svc-fabric-gateway@contoso.local" `
    -AccountPassword $securePassword `
    -Enabled $true `
    -PasswordNeverExpires $true `
    -CannotChangePassword $true `
    -Description "Service account for Fabric Gateway"

# 2. Grant minimal permissions
# - Read access to data sources
# - Log on as a service right
# - No interactive logon

# Grant Log on as Service right
$sidstr = (Get-ADUser "svc-fabric-gateway").SID.Value
secedit /export /cfg c:\temp\secpol.cfg
(Get-Content c:\temp\secpol.cfg) -replace "SeServiceLogonRight = ", "SeServiceLogonRight = $sidstr," |
    Set-Content c:\temp\secpol.cfg
secedit /configure /db c:\windows\security\local.sdb /cfg c:\temp\secpol.cfg /areas USER_RIGHTS
```

### Step 6.2: Network Security

```powershell
# Configure Windows Firewall for gateway

# Inbound rules - none required (outbound only)

# Outbound rules
$outboundPorts = @(
    @{Name="HTTPS"; Port=443; Protocol="TCP"},
    @{Name="Service Bus"; Port="9350-9354"; Protocol="TCP"},
    @{Name="Azure Relay"; Port=5671; Protocol="TCP"}
)

foreach ($rule in $outboundPorts) {
    New-NetFirewallRule -DisplayName "Gateway - $($rule.Name)" `
        -Direction Outbound `
        -Protocol $rule.Protocol `
        -LocalPort $rule.Port `
        -Action Allow `
        -Profile Domain
}

# Block all other outbound (if strict security required)
# New-NetFirewallRule -DisplayName "Block All Other Outbound" `
#     -Direction Outbound `
#     -Action Block `
#     -Profile Domain `
#     -Priority 4096
```

### Step 6.3: Credential Management

```powershell
# Use Azure Key Vault for credential management

# 1. Create Key Vault
az keyvault create --name "kv-fabric-gateway" `
    --resource-group "rg-fabric-networking" `
    --location "eastus2"

# 2. Store credentials
az keyvault secret set --vault-name "kv-fabric-gateway" `
    --name "sql-onprem-password" `
    --value "YourSecurePassword"

# 3. Grant access to Key Vault
# This applies to a SHIR (ADF/Synapse) or to your own scripts. Learn states the on-premises
# data gateway stores credentials centrally in the gateway cloud service with no Key Vault integration.
az keyvault set-policy --name "kv-fabric-gateway" `
    --object-id "gateway-service-principal-id" `
    --secret-permissions get list
```

---

## ✅ Summary Checklist

### SHIR Setup
- [ ] Downloaded and installed SHIR
- [ ] Registered with Fabric
- [ ] Configured network settings
- [ ] Set up HA cluster (optional)
- [ ] Tested data source connectivity

### Data Gateway Setup
- [ ] Downloaded and installed gateway
- [ ] Registered with Microsoft Entra ID
- [ ] Added to gateway cluster
- [ ] Configured data sources
- [ ] Tested connections

### Security
- [ ] Created dedicated service account
- [ ] Configured firewall rules
- [ ] Set up Key Vault for credentials
- [ ] Enabled audit logging

### Monitoring
- [ ] Set up diagnostic logging
- [ ] Created performance monitoring
- [ ] Documented troubleshooting procedures

---

## 📖 Additional Resources

- [Networking Documentation](../../networking.md)
- [Self-Hosted IR Documentation](https://learn.microsoft.com/en-us/azure/data-factory/create-self-hosted-integration-runtime)
- [On-Premises Data Gateway](https://learn.microsoft.com/en-us/data-integration/gateway/service-gateway-onprem)
- [How to access on-premises data sources in Data Factory for Microsoft Fabric](https://learn.microsoft.com/en-us/fabric/data-factory/how-to-access-on-premises-data)
- [Virtual network data gateway overview](https://learn.microsoft.com/en-us/data-integration/vnet/overview)
- [Data connection policies (authentication and tenant allowlists)](https://learn.microsoft.com/en-us/fabric/data-factory/data-connection-policies): a tenant admin control for **cloud connections**; the Learn article labels it preview, while the release tracker records it GA (unresolved documentation conflict). It does not govern gateway connections.
- Capability refresh: [pipelines, Airflow, dbt, gateways and connection governance](../capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md)

---

## 🧭 Navigation

| Previous | Up | Next |
|----------|-----|------|
| [⬅️ 22-Networking & Connectivity](../22-networking-connectivity/README.md) | [📖 Tutorials Index](../index.md) | [24-Snowflake to Fabric](../24-snowflake-to-fabric/README.md) ➡️ |

---

> 💬 **Questions or issues?** Open an issue in the [GitHub repository](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues).

---

[⬆️ Back to Top](#tutorial-23-self-hosted-integration-runtime--data-gateways) | [📚 Tutorials](../index.md) | [🏠 Home](../../index.md)
