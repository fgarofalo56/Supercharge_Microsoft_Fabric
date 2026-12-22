# 🔐 Tutorial 14: Security & Network Configuration {#tutorial-14-security--network-configuration}

> **Last Updated**: 2026-04-15 | **Version**: 2.0
> **Status**: ✅ Final | **Maintainer**: Documentation Team

<div align="center" markdown>

![Difficulty](https://img.shields.io/badge/⭐_Difficulty-Advanced-red?style=for-the-badge)
![Duration](https://img.shields.io/badge/⏱️_Duration-2--3_hours-blue?style=for-the-badge)
![Prerequisites](https://img.shields.io/badge/📋_Prerequisites-Tutorial_07-orange?style=for-the-badge)

</div>

> 🏠 **[Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > 📖 **[Tutorials](../index.md)** > 🔐 **Security & Network Configuration**

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 🔐 Tutorial 14: Security & Network Configuration

![Microsoft Fabric Security Layers](https://learn.microsoft.com/en-us/fabric/security/media/security-fundamentals/fabric-security-architectural-diagram.svg)

*Source: [Security in Microsoft Fabric](https://learn.microsoft.com/en-us/fabric/security/security-overview)*

| | |
|---|---|
| **Difficulty** | Advanced |
| **Time** | 2-3 hours |
| **Focus** | Security, Networking, Compliance |

---

### 📊 Progress Tracker

<div align="center" markdown>

<table>
<thead>
<tr>
<th align="center" width="5%">Tutorial</th>
<th align="left" width="40%">Name</th>
<th align="center" width="15%">Status</th>
<th align="center" width="15%">Duration</th>
<th align="center" width="15%">Difficulty</th>
</tr>
</thead>
<tbody>
<tr>
<td align="center">00</td>
<td><a href="../00-environment-setup/">Environment Setup</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">45-60 min</td>
<td align="center">Beginner</td>
</tr>
<tr>
<td align="center">01</td>
<td><a href="../01-bronze-layer/">Bronze Layer</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">60-90 min</td>
<td align="center">Beginner</td>
</tr>
<tr>
<td align="center">02</td>
<td><a href="../02-silver-layer/">Silver Layer</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">60-90 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">03</td>
<td><a href="../03-gold-layer/">Gold Layer</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">90-120 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">04</td>
<td><a href="../04-real-time-analytics/">Real-Time Analytics</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">90-120 min</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">05</td>
<td><a href="../05-direct-lake-powerbi/">Direct Lake & Power BI</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">60-90 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">06</td>
<td><a href="../06-data-pipelines/">Data Pipelines</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">60-90 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">07</td>
<td><a href="../07-governance-purview/">Governance & Purview</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">60-90 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">08</td>
<td><a href="../08-database-mirroring/">Database Mirroring</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">60-90 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">09</td>
<td><a href="../09-advanced-ai-ml/">Advanced AI/ML</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">90-120 min</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">10</td>
<td><a href="../10-teradata-migration/">Teradata Migration</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">2-3 hours</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">11</td>
<td><a href="../11-sas-connectivity/">SAS Connectivity</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">90 min</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">12</td>
<td><a href="../12-cicd-devops/">CI/CD DevOps</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">2-3 hours</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">13</td>
<td><a href="../13-migration-planning/">Migration Planning</a></td>
<td align="center"><img src="https://img.shields.io/badge/DONE-brightgreen?style=flat-square" alt="Done"></td>
<td align="center">4 hours</td>
<td align="center">Expert</td>
</tr>
<tr style="background-color: #e3f2fd;">
<td align="center"><strong>14</strong></td>
<td><strong>Security & Network Configuration</strong></td>
<td align="center"><img src="https://img.shields.io/badge/CURRENT-blue?style=flat-square" alt="Current"></td>
<td align="center">2-3 hours</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">15</td>
<td><a href="../15-cost-optimization/">Cost Management</a></td>
<td align="center"><img src="https://img.shields.io/badge/TODO-lightgrey?style=flat-square" alt="Todo"></td>
<td align="center">1-2 hours</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">16</td>
<td><a href="../17-monitoring-alerting/">Monitoring & Alerting</a></td>
<td align="center"><img src="https://img.shields.io/badge/TODO-lightgrey?style=flat-square" alt="Todo"></td>
<td align="center">1-2 hours</td>
<td align="center">Intermediate</td>
</tr>
<tr>
<td align="center">17</td>
<td><a href="../../runbooks/disaster-recovery-execution/">Disaster Recovery</a></td>
<td align="center"><img src="https://img.shields.io/badge/TODO-lightgrey?style=flat-square" alt="Todo"></td>
<td align="center">2 hours</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">18</td>
<td><a href="../16-performance-tuning/">Performance Optimization</a></td>
<td align="center"><img src="https://img.shields.io/badge/TODO-lightgrey?style=flat-square" alt="Todo"></td>
<td align="center">2-3 hours</td>
<td align="center">Advanced</td>
</tr>
<tr>
<td align="center">19</td>
<td><a href="../">Capstone Project</a></td>
<td align="center"><img src="https://img.shields.io/badge/TODO-lightgrey?style=flat-square" alt="Todo"></td>
<td align="center">4-6 hours</td>
<td align="center">Expert</td>
</tr>
</tbody>
</table>

</div>

| Navigation | |
|---|---|
| **Previous** | [13-Migration Planning](../13-migration-planning/README.md) |
| **Next** | [15-Cost Management](../15-cost-optimization/README.md) |

---

## 📖 Overview

This tutorial provides comprehensive guidance on implementing enterprise-grade security and network configuration for Microsoft Fabric in a casino/gaming environment. You will learn how to protect sensitive player data, implement row-level and object-level security, configure private connectivity, and ensure compliance with gaming industry regulations including PCI-DSS and NIGC MICS.

```mermaid
flowchart TB
    subgraph Identity["Identity & Access Management"]
        ENTRA[Microsoft<br/>Entra ID]
        COND[Conditional<br/>Access]
        PIM[Privileged Identity<br/>Management]
        MFA[Multi-Factor<br/>Authentication]
    end

    subgraph DataSecurity["Data Security"]
        RLS[Row-Level<br/>Security]
        OLS[Object-Level<br/>Security]
        DDM[Dynamic Data<br/>Masking]
        ENCRYPT[Encryption<br/>At Rest/Transit]
    end

    subgraph NetworkSecurity["Network Security"]
        PLINK[Private<br/>Link]
        MVNET[Managed<br/>VNet]
        FW[Firewall<br/>Rules]
        IP[IP<br/>Restrictions]
    end

    subgraph Compliance["Governance & Compliance"]
        PURVIEW[Microsoft<br/>Purview]
        LABELS[Sensitivity<br/>Labels]
        AUDIT[Audit<br/>Logging]
        DLP[Data Loss<br/>Prevention]
    end

    ENTRA --> COND --> MFA
    COND --> PIM

    RLS --> OLS --> DDM
    DDM --> ENCRYPT

    PLINK --> MVNET --> FW
    FW --> IP

    PURVIEW --> LABELS --> AUDIT
    AUDIT --> DLP

    Identity --> DataSecurity
    DataSecurity --> NetworkSecurity
    NetworkSecurity --> Compliance

    style Identity fill:#3498db,color:#fff
    style DataSecurity fill:#27ae60,color:#fff
    style NetworkSecurity fill:#e74c3c,color:#fff
    style Compliance fill:#9b59b6,color:#fff
```

---

## 🎯 Learning Objectives

By the end of this tutorial, you will be able to:

- [ ] Implement Row-Level Security (RLS) for casino player data segmentation
- [ ] Configure Object-Level Security (OLS) to protect sensitive columns
- [ ] Apply Dynamic Data Masking for PII protection
- [ ] Set up sensitivity labels with Microsoft Purview integration
- [ ] Configure Private Endpoints and Private Link for secure connectivity
- [ ] Configure workspace outbound access protection (managed private endpoints, data connection rules)
- [ ] Configure network restrictions (tenant Private Link, workspace IP firewall rules, stage unconfirmed)
- [ ] Establish Service Principal security with least-privilege access
- [ ] Implement Conditional Access policies for Fabric
- [ ] Configure encryption at rest and in transit
- [ ] Set up comprehensive audit logging for compliance
- [ ] Address casino/gaming compliance requirements (PCI-DSS, NIGC MICS)

---

## 🎰 Casino/Gaming Compliance Context

Casino and gaming operations handle highly regulated data requiring strict security controls:

| Regulation | Scope | Key Requirements |
|------------|-------|------------------|
| **PCI-DSS** | Payment card data | Encryption, access controls, network segmentation |
| **NIGC MICS** | Gaming operations | Audit trails, data retention, access controls |
| **FinCEN/BSA** | Financial transactions | CTR/SAR reporting, AML monitoring |
| **State Gaming** | Varies by jurisdiction | Specific reporting, retention requirements |
| **GDPR/CCPA** | Player PII | Consent, data minimization, right to erasure |
| **IRS W-2G** | Gambling winnings | Reporting for wins > $1,200 (slots) |

> **Warning:** Failure to properly secure casino data can result in regulatory fines, license revocation, and criminal penalties. This tutorial provides foundational guidance; always consult your compliance and legal teams.

---

## 🏗️ Security Architecture Overview

```mermaid
flowchart TB
    subgraph External["External Access"]
        USERS[Business<br/>Users]
        ANALYSTS[Data<br/>Analysts]
        ADMINS[Platform<br/>Admins]
        APPS[Applications]
    end

    subgraph Identity["Identity Layer"]
        ENTRA[Microsoft Entra ID]
        CA[Conditional Access]
        PIM[Privileged Identity Management]
    end

    subgraph Network["Network Layer"]
        direction TB
        subgraph PublicPath["Public Path (Restricted)"]
            FIREWALL[Azure Firewall]
            WAF[Web Application Firewall]
        end
        subgraph PrivatePath["Private Path (Preferred)"]
            ER[ExpressRoute]
            PLINK[Private Link]
            MVNET[Outbound Access Protection]
        end
    end

    subgraph Fabric["Microsoft Fabric"]
        subgraph Workspace["Secure Workspace"]
            LH[(Lakehouse)]
            WH[(Warehouse)]
            SM[Semantic Model]
            PBI[Power BI]
        end
        subgraph Security["Security Controls"]
            RLS[Row-Level Security]
            OLS[Object-Level Security]
            DDM[Dynamic Masking]
        end
    end

    subgraph Data["Data Protection"]
        ENC_REST[Encryption at Rest<br/>AES-256]
        ENC_TRANSIT[Encryption in Transit<br/>TLS 1.3]
        KEY[Customer-Managed<br/>Keys]
    end

    subgraph Governance["Governance Layer"]
        PURVIEW[Microsoft Purview]
        LABELS[Sensitivity Labels]
        AUDIT[Audit Logs]
    end

    USERS --> ENTRA
    ANALYSTS --> ENTRA
    ADMINS --> ENTRA
    APPS --> ENTRA

    ENTRA --> CA --> PIM
    CA --> PublicPath
    CA --> PrivatePath

    PublicPath --> Workspace
    PrivatePath --> Workspace

    Workspace --> Security
    Security --> Data

    Workspace --> PURVIEW
    Security --> AUDIT
    LABELS --> Workspace

    style External fill:#95a5a6,color:#fff
    style Identity fill:#3498db,color:#fff
    style Network fill:#e74c3c,color:#fff
    style Fabric fill:#9b59b6,color:#fff
    style Data fill:#27ae60,color:#fff
    style Governance fill:#f39c12,color:#fff
```

---

## 📋 Prerequisites

Before starting, ensure you have:

- [ ] Completed [Tutorial 07: Governance & Purview](../07-governance-purview/README.md)
- [ ] Microsoft Fabric capacity (F64 or higher recommended)
- [ ] Fabric Admin or Workspace Admin permissions
- [ ] Microsoft Entra ID Global Administrator or Privileged Role Administrator (for Conditional Access)
- [ ] Azure subscription Owner or Contributor (for Private Link configuration)
- [ ] Understanding of casino data models (players, transactions, compliance tables)
- [ ] Access to Azure Key Vault for secret management

---

## 🛠️ Step 1: Row-Level Security (RLS) Implementation

Row-Level Security restricts data access at the row level based on user identity. This is critical for casino operations where different regions, properties, or player segments require access isolation.

### 1.1 RLS Architecture for Casino Data

```mermaid
flowchart TB
    subgraph Users["User Groups"]
        CORP[Corporate<br/>Analysts]
        REGION[Regional<br/>Managers]
        PROP[Property<br/>Staff]
        COMP[Compliance<br/>Officers]
    end

    subgraph RLS["RLS Filter Logic"]
        CORPF[See All<br/>Properties]
        REGIONF[See Regional<br/>Properties Only]
        PROPF[See Single<br/>Property Only]
        COMPF[See Compliance<br/>Data Only]
    end

    subgraph Data["Player Data"]
        VEGAS[Las Vegas<br/>Players]
        ATLANTIC[Atlantic City<br/>Players]
        BILOXI[Biloxi<br/>Players]
    end

    CORP --> CORPF --> VEGAS
    CORPF --> ATLANTIC
    CORPF --> BILOXI

    REGION --> REGIONF --> VEGAS
    REGIONF --> ATLANTIC

    PROP --> PROPF --> BILOXI

    COMP --> COMPF
```

### 1.2 Create RLS Roles in Semantic Model

In your Power BI Semantic Model, create security roles using DAX.

**Step 1: Open Power BI Desktop and load your semantic model**

**Step 2: Navigate to Modeling > Manage Roles**

**Step 3: Create the following roles:**

#### Role: Property Access

```dax
// Table: DIM_PROPERTY
// Filters data to properties assigned to the user

[property_id] IN
    PATHCONTAINS(
        LOOKUPVALUE(
            'User_Property_Access'[assigned_properties],
            'User_Property_Access'[user_email],
            USERPRINCIPALNAME()
        ),
        [property_id]
    )
```

#### Role: Regional Access

```dax
// Table: DIM_PROPERTY
// Filters data to properties in assigned regions

[region_code] IN
    SELECTCOLUMNS(
        FILTER(
            'User_Region_Access',
            'User_Region_Access'[user_email] = USERPRINCIPALNAME()
        ),
        "Region", 'User_Region_Access'[region_code]
    )
```

#### Role: Player Tier Access

```dax
// Table: DIM_PLAYER
// Restricts access based on player loyalty tier
// High-value players (Diamond/Platinum) visible only to authorized users

IF(
    CONTAINS(
        FILTER(
            'User_Tier_Access',
            'User_Tier_Access'[user_email] = USERPRINCIPALNAME()
        ),
        'User_Tier_Access'[tier_access], "ALL"
    ),
    TRUE(),
    NOT([loyalty_tier] IN {"Diamond", "Platinum", "Seven Stars"})
)
```

#### Role: Compliance Full Access

```dax
// Table: FACT_COMPLIANCE_TRANSACTIONS
// Full access for compliance officers - no filter needed
// But restrict to compliance-related tables only

TRUE()

// Apply this role ONLY to compliance-related tables
// Other tables should have FALSE() to hide them completely
```

### 1.3 Create User-Property Mapping Table

Create a mapping table in your Lakehouse to control property access.

```sql
-- Create user access mapping table in Fabric Warehouse
CREATE TABLE security.user_property_access (
    user_email NVARCHAR(256) NOT NULL,
    property_id NVARCHAR(20) NOT NULL,
    access_level NVARCHAR(50) DEFAULT 'READ',
    granted_date DATE DEFAULT GETDATE(),
    granted_by NVARCHAR(256),
    expiry_date DATE,
    PRIMARY KEY (user_email, property_id)
);

-- Insert sample access mappings
INSERT INTO security.user_property_access VALUES
    ('alice.analyst@casino.com', 'LV001', 'READ', '2024-01-01', 'admin@casino.com', NULL),
    ('alice.analyst@casino.com', 'LV002', 'READ', '2024-01-01', 'admin@casino.com', NULL),
    ('bob.manager@casino.com', 'AC001', 'ADMIN', '2024-01-01', 'admin@casino.com', NULL),
    ('compliance.team@casino.com', '*', 'AUDIT', '2024-01-01', 'admin@casino.com', NULL);

-- Create regional mapping
CREATE TABLE security.user_region_access (
    user_email NVARCHAR(256) NOT NULL,
    region_code NVARCHAR(20) NOT NULL,
    access_level NVARCHAR(50) DEFAULT 'READ',
    PRIMARY KEY (user_email, region_code)
);

INSERT INTO security.user_region_access VALUES
    ('regional.west@casino.com', 'WEST', 'ADMIN'),
    ('regional.west@casino.com', 'SOUTHWEST', 'READ'),
    ('regional.east@casino.com', 'EAST', 'ADMIN'),
    ('regional.east@casino.com', 'SOUTHEAST', 'READ');
```

### 1.4 Dynamic RLS with USERPRINCIPALNAME()

For more complex scenarios, use dynamic RLS with lookup tables.

```python
# Fabric Notebook: Create RLS lookup view
from pyspark.sql.functions import col, lit

# Read user access table
df_access = spark.table("security.user_property_access")

# Create flattened view for Power BI
df_access_flat = df_access.select(
    col("user_email"),
    col("property_id"),
    col("access_level")
).where(
    (col("expiry_date").isNull()) |
    (col("expiry_date") > lit("current_date()"))
)

# Write to Gold layer for semantic model consumption
df_access_flat.write \
    .mode("overwrite") \
    .format("delta") \
    .saveAsTable("gold.v_user_property_access")

print(f"Created access view with {df_access_flat.count()} active mappings")
```

### 1.5 Test RLS Configuration

```dax
// DAX Query to test RLS in Power BI Desktop
// Use "View as Role" feature

EVALUATE
SUMMARIZE(
    FACT_SLOT_TRANSACTIONS,
    DIM_PROPERTY[property_name],
    "Total_Coin_In", SUM(FACT_SLOT_TRANSACTIONS[coin_in]),
    "Transaction_Count", COUNTROWS(FACT_SLOT_TRANSACTIONS)
)

// Expected: Only properties accessible to current user should appear
```

---

## 🛠️ Step 2: Object-Level Security (OLS)

Object-Level Security hides sensitive columns from unauthorized users, even if they can see the row. Critical for protecting PII like SSN, payment card numbers, and addresses.

### 2.1 OLS Architecture

```mermaid
flowchart LR
    subgraph Table["DIM_PLAYER Table"]
        direction TB
        C1[player_id]
        C2[first_name]
        C3[last_name]
        C4[email]
        C5[ssn_hash]
        C6[date_of_birth]
        C7[address]
        C8[phone]
        C9[loyalty_tier]
        C10[total_theo]
    end

    subgraph Roles["Access Roles"]
        BASIC[Basic User]
        PII[PII Access]
        FULL[Full Access]
    end

    BASIC --> C1
    BASIC --> C9
    BASIC --> C10

    PII --> C1
    PII --> C2
    PII --> C3
    PII --> C4
    PII --> C8
    PII --> C9
    PII --> C10

    FULL --> C1
    FULL --> C2
    FULL --> C3
    FULL --> C4
    FULL --> C5
    FULL --> C6
    FULL --> C7
    FULL --> C8
    FULL --> C9
    FULL --> C10

    style C5 fill:#e74c3c,color:#fff
    style C6 fill:#f39c12,color:#fff
    style C7 fill:#f39c12,color:#fff
    style C8 fill:#f39c12,color:#fff
```

### 2.2 Implement OLS in Semantic Model

**Using Tabular Editor or XMLA endpoint:**

```json
{
  "name": "OLS_PII_Restricted",
  "modelPermission": "read",
  "tablePermissions": [
    {
      "name": "DIM_PLAYER",
      "columnPermissions": [
        {
          "name": "ssn_hash",
          "metadataPermission": "none"
        },
        {
          "name": "date_of_birth",
          "metadataPermission": "none"
        },
        {
          "name": "address_line_1",
          "metadataPermission": "none"
        },
        {
          "name": "address_line_2",
          "metadataPermission": "none"
        },
        {
          "name": "postal_code",
          "metadataPermission": "none"
        }
      ]
    }
  ]
}
```

### 2.3 OLS via TMSL Script

```json
{
  "createOrReplace": {
    "object": {
      "database": "Casino Analytics Model",
      "role": "PII_Restricted"
    },
    "role": {
      "name": "PII_Restricted",
      "modelPermission": "read",
      "tablePermissions": [
        {
          "name": "DIM_PLAYER",
          "columnPermissions": [
            {
              "name": "ssn_hash",
              "metadataPermission": "none"
            },
            {
              "name": "date_of_birth",
              "metadataPermission": "none"
            },
            {
              "name": "full_address",
              "metadataPermission": "none"
            }
          ]
        },
        {
          "name": "FACT_FINANCIAL_TRANSACTIONS",
          "columnPermissions": [
            {
              "name": "card_number_masked",
              "metadataPermission": "none"
            },
            {
              "name": "bank_account_hash",
              "metadataPermission": "none"
            }
          ]
        }
      ]
    }
  }
}
```

### 2.4 Column-Level Security Matrix

| Column | Basic User | Analyst | Compliance | Admin |
|--------|------------|---------|------------|-------|
| player_id | Read | Read | Read | Read |
| first_name | Hidden | Read | Read | Read |
| last_name | Hidden | Read | Read | Read |
| email | Hidden | Masked | Read | Read |
| ssn_hash | Hidden | Hidden | Read | Read |
| date_of_birth | Hidden | Hidden | Read | Read |
| address | Hidden | Hidden | Read | Read |
| phone | Hidden | Masked | Read | Read |
| loyalty_tier | Read | Read | Read | Read |
| total_theo | Read | Read | Read | Read |

---

## 🛠️ Step 3: Dynamic Data Masking

Dynamic Data Masking provides real-time obfuscation of sensitive data without modifying the underlying storage.

### 3.1 Data Masking Patterns

```mermaid
flowchart TB
    subgraph Patterns["Masking Patterns"]
        FULL[Full Mask<br/>XXXX]
        PARTIAL[Partial Mask<br/>XXX-XX-1234]
        EMAIL[Email Mask<br/>j***@c***.com]
        RANDOM[Random Mask<br/>$###.##]
        CUSTOM[Custom Mask<br/>****-****-****-1234]
    end

    subgraph Apply["Apply To"]
        SSN[SSN]
        CARD[Credit Card]
        MAIL[Email Address]
        PHONE[Phone Number]
        SALARY[Financial Data]
    end

    SSN --> PARTIAL
    CARD --> CUSTOM
    MAIL --> EMAIL
    PHONE --> PARTIAL
    SALARY --> RANDOM
```

### 3.2 Implement Masking in Fabric Warehouse

```sql
-- Create masked views in Fabric Warehouse

-- Player PII Masked View
CREATE VIEW gold.v_player_masked AS
SELECT
    player_id,
    first_name,
    -- Mask last name: show first letter only
    LEFT(last_name, 1) + REPLICATE('*', LEN(last_name) - 1) AS last_name,
    -- Mask email: j***@domain.com
    LEFT(email, 1) + '***@' +
        SUBSTRING(email, CHARINDEX('@', email) + 1, LEN(email)) AS email,
    -- Mask SSN: ***-**-1234
    '***-**-' + RIGHT(ssn_last_four, 4) AS ssn_masked,
    -- Mask phone: (***) ***-1234
    '(***) ***-' + RIGHT(phone, 4) AS phone_masked,
    -- Mask DOB: Show year only
    YEAR(date_of_birth) AS birth_year,
    -- Mask address: Show city/state only
    city + ', ' + state_code AS location,
    -- Non-sensitive fields pass through
    loyalty_tier,
    registration_date,
    total_lifetime_theo,
    player_rating
FROM gold.dim_player;

-- Financial Transaction Masked View
CREATE VIEW gold.v_financial_txn_masked AS
SELECT
    transaction_id,
    transaction_date,
    player_id,
    -- Mask card number: ****-****-****-1234
    '****-****-****-' + RIGHT(card_number, 4) AS card_masked,
    -- Mask bank account: ******1234
    REPLICATE('*', LEN(bank_account) - 4) + RIGHT(bank_account, 4) AS bank_masked,
    transaction_type,
    -- Show amount ranges instead of exact values for non-compliance
    CASE
        WHEN amount < 1000 THEN 'Under $1K'
        WHEN amount < 10000 THEN '$1K - $10K'
        WHEN amount < 50000 THEN '$10K - $50K'
        ELSE 'Over $50K'
    END AS amount_range,
    -- Only compliance sees exact amounts
    NULL AS exact_amount,
    property_id
FROM gold.fact_financial_transactions;

-- Compliance Full Access View (no masking)
CREATE VIEW compliance.v_financial_txn_full AS
SELECT *
FROM gold.fact_financial_transactions
WHERE 1=1; -- Full access for compliance role
```

### 3.3 Masking in PySpark Notebooks

```python
# Fabric Notebook: Apply masking during Silver to Gold transformation
from pyspark.sql.functions import (
    col, lit, concat, substring, length,
    regexp_replace, sha2, when, expr
)

def apply_pii_masking(df, mask_level="standard"):
    """
    Apply PII masking based on access level.

    Args:
        df: Input DataFrame with PII columns
        mask_level: "standard" (masked), "full" (no masking), "minimal" (heavy masking)

    Returns:
        DataFrame with masked columns
    """

    if mask_level == "full":
        # No masking for compliance/admin
        return df

    # Email masking: j***@domain.com
    df = df.withColumn(
        "email_masked",
        concat(
            substring(col("email"), 1, 1),
            lit("***@"),
            expr("substring(email, instr(email, '@') + 1)")
        )
    )

    # Phone masking: (***) ***-1234
    df = df.withColumn(
        "phone_masked",
        concat(
            lit("(***) ***-"),
            substring(col("phone"), -4, 4)
        )
    )

    # SSN masking: ***-**-1234
    df = df.withColumn(
        "ssn_masked",
        concat(
            lit("***-**-"),
            substring(col("ssn"), -4, 4)
        )
    )

    # Address masking: City, State only
    df = df.withColumn(
        "location_masked",
        concat(col("city"), lit(", "), col("state"))
    )

    # Credit card masking: ****-****-****-1234
    df = df.withColumn(
        "card_masked",
        concat(
            lit("****-****-****-"),
            substring(col("card_number"), -4, 4)
        )
    )

    if mask_level == "minimal":
        # Extra masking for minimal access
        df = df.withColumn("email_masked", lit("***@***.***"))
        df = df.withColumn("phone_masked", lit("(***)***-****"))
        df = df.withColumn("first_name", lit("***"))
        df = df.withColumn("last_name", lit("***"))

    # Drop original PII columns
    columns_to_drop = ["email", "phone", "ssn", "address_line_1",
                       "address_line_2", "card_number"]

    for col_name in columns_to_drop:
        if col_name in df.columns:
            df = df.drop(col_name)

    return df

# Apply masking to player data
df_players = spark.table("silver.player_master")
df_players_masked = apply_pii_masking(df_players, mask_level="standard")

# Save masked version for standard users
df_players_masked.write \
    .mode("overwrite") \
    .format("delta") \
    .saveAsTable("gold.player_masked")

print("Created masked player table for standard access")
```

---

## 🛠️ Step 4: Sensitivity Labels & Purview Integration

### 4.1 Sensitivity Label Framework

```mermaid
flowchart TB
    subgraph Labels["Sensitivity Labels"]
        PUBLIC[Public<br/>No restrictions]
        INTERNAL[Internal<br/>Internal use only]
        CONF[Confidential<br/>Limited access]
        HIGHCONF[Highly Confidential<br/>Strict controls]
        REGULATED[Regulated<br/>Compliance required]
    end

    subgraph Enforcement["Enforcement Actions"]
        ENCRYPT[Encryption Required]
        WATERMARK[Watermark Applied]
        RESTRICT[Download Restricted]
        AUDIT[Audit Logging]
        BLOCK[External Sharing Blocked]
    end

    PUBLIC --> AUDIT
    INTERNAL --> AUDIT
    CONF --> ENCRYPT
    CONF --> AUDIT
    HIGHCONF --> ENCRYPT
    HIGHCONF --> WATERMARK
    HIGHCONF --> RESTRICT
    HIGHCONF --> AUDIT
    REGULATED --> ENCRYPT
    REGULATED --> WATERMARK
    REGULATED --> RESTRICT
    REGULATED --> BLOCK
    REGULATED --> AUDIT

    style PUBLIC fill:#27ae60,color:#fff
    style INTERNAL fill:#3498db,color:#fff
    style CONF fill:#f39c12,color:#fff
    style HIGHCONF fill:#e74c3c,color:#fff
    style REGULATED fill:#8e44ad,color:#fff
```

### 4.2 Configure Sensitivity Labels

**Step 1: Access Microsoft Purview Compliance Portal**

Navigate to [compliance.microsoft.com](https://compliance.microsoft.com) > Information Protection > Labels

**Step 2: Create Casino-Specific Labels**

| Label Name | Description | Scope | Encryption |
|------------|-------------|-------|------------|
| **Public** | Publicly available information | All | None |
| **Internal - General** | Internal business data | All | None |
| **Confidential - Player Data** | Player PII and preferences | Files, Emails | Required |
| **Confidential - Financial** | Financial transaction data | Files, Emails | Required |
| **Highly Confidential - Compliance** | CTR, SAR, regulatory filings | Files only | Required |
| **Regulated - Gaming** | NIGC MICS covered data | Files only | Required |

**Step 3: Label Policy Configuration**

```json
{
  "labelPolicy": {
    "name": "Casino Data Classification",
    "description": "Sensitivity labels for casino data assets",
    "labels": [
      {
        "name": "Confidential - Player Data",
        "protection": {
          "encryptionEnabled": true,
          "contentExpiration": "Never",
          "allowOfflineAccess": true,
          "offlineAccessDays": 7
        },
        "contentMarking": {
          "watermarkEnabled": true,
          "watermarkText": "CONFIDENTIAL - PLAYER DATA",
          "headerEnabled": true,
          "headerText": "Classification: Confidential"
        },
        "autoLabeling": {
          "enabled": true,
          "sensitiveInfoTypes": [
            "U.S. Social Security Number (SSN)",
            "Credit Card Number",
            "U.S. Driver's License Number"
          ]
        }
      }
    ],
    "scopedLabels": {
      "powerBI": true,
      "fabric": true,
      "sharePoint": true
    }
  }
}
```

### 4.3 Apply Labels to Fabric Assets

**In Fabric Portal:**

1. Navigate to your workspace
2. Select the Lakehouse or Semantic Model
3. Click **Settings** > **Sensitivity label**
4. Select appropriate label

**Programmatically via REST API:**

```python
# Apply sensitivity labels via Fabric REST API
import requests
import json

def apply_sensitivity_label(workspace_id: str, item_id: str, label_id: str, token: str):
    """
    Apply sensitivity label to a Fabric item.

    Args:
        workspace_id: Fabric workspace GUID
        item_id: Item (Lakehouse, Semantic Model) GUID
        label_id: Sensitivity label GUID
        token: Bearer token for authentication
    """

    url = f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}/items/{item_id}/sensitivityLabel"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    payload = {
        "labelId": label_id
    }

    response = requests.put(url, headers=headers, json=payload)

    if response.status_code == 200:
        print(f"Successfully applied label to item {item_id}")
    else:
        print(f"Error applying label: {response.text}")

    return response

# Example usage
workspace_id = "your-workspace-guid"
lakehouse_id = "your-lakehouse-guid"
confidential_label_id = "label-guid-for-confidential-player-data"

apply_sensitivity_label(workspace_id, lakehouse_id, confidential_label_id, access_token)
```

### 4.4 Label-Based Access Controls

| Label | Who Can Access | Download | Share Externally | Retention |
|-------|---------------|----------|------------------|-----------|
| Public | Everyone | Yes | Yes | Standard |
| Internal | All employees | Yes | No | Standard |
| Confidential - Player | Authorized staff | Restricted | No | 7 years |
| Confidential - Financial | Finance + Compliance | Audit trail | No | 7 years |
| Highly Confidential - Compliance | Compliance only | No | No | 10 years |
| Regulated - Gaming | Gaming license holders | Audit trail | No | Per regulation |

---

## 🛠️ Step 5: Private Endpoints & Private Link

### 5.1 Private Network Architecture

```mermaid
flowchart TB
    subgraph OnPrem["On-Premises Network"]
        USERS[Corporate<br/>Users]
        APPS[Casino<br/>Applications]
        DC[Data Center]
    end

    subgraph Connectivity["Secure Connectivity"]
        ER[ExpressRoute<br/>Circuit]
        VPN[VPN<br/>Gateway]
    end

    subgraph Azure["Azure Virtual Network"]
        subgraph Subnet1["Gateway Subnet"]
            ERGW[ExpressRoute<br/>Gateway]
            VPNGW[VPN<br/>Gateway]
        end

        subgraph Subnet2["Private Endpoint Subnet"]
            PE_FABRIC[Private Endpoint<br/>Fabric]
            PE_STORAGE[Private Endpoint<br/>Storage]
            PE_KEYVAULT[Private Endpoint<br/>Key Vault]
        end

        subgraph Subnet3["Compute Subnet"]
            SHIR[Self-Hosted<br/>Integration Runtime]
        end

        DNS[Private<br/>DNS Zone]
    end

    subgraph Fabric["Microsoft Fabric"]
        WORKSPACE[Secure<br/>Workspace]
        ONELAKE[OneLake<br/>Storage]
    end

    USERS --> DC
    APPS --> DC
    DC --> ER
    DC --> VPN

    ER --> ERGW
    VPN --> VPNGW

    ERGW --> Subnet2
    VPNGW --> Subnet2

    PE_FABRIC --> WORKSPACE
    PE_STORAGE --> ONELAKE

    Subnet2 --> DNS
    SHIR --> PE_FABRIC

    style OnPrem fill:#95a5a6,color:#fff
    style Connectivity fill:#e74c3c,color:#fff
    style Azure fill:#3498db,color:#fff
    style Fabric fill:#9b59b6,color:#fff
```

### 5.2 Configure Private Link for Fabric

> **Corrected 2026-12-04 against Microsoft Learn** ([Set up and use private links](https://learn.microsoft.com/fabric/security/security-private-links-use), [Private links overview](https://learn.microsoft.com/fabric/security/security-private-links-overview)). An earlier version of this step targeted a `Microsoft.Fabric/capacities` resource with group id `fabric` and a `privatelink.fabric.microsoft.com` zone. That is not the documented tenant-level pattern. Commands below are Azure CLI equivalents of the documented portal steps and were **not executed in Fabric**; confirm each flag with `az ... --help`.

**Prerequisites:**
- Azure VNet with a subnet sized for the private endpoint: Learn says the number of IP addresses needed is the number of capacities in the tenant plus 15
- ExpressRoute or VPN connectivity (for on-premises)
- Fabric admin rights for the tenant setting, and Azure rights to create the private link service and private endpoint
- Private DNS zones for the three names Learn lists (below)

**Step 1: Enable the tenant setting.** In Fabric go to **OneLake catalog > Govern > Configurations > Tenant settings**, expand **Azure Private Link** and enable it. Learn says configuring the private link for the tenant takes about 15 minutes.

**Step 2: Create the private link service resource.** Learn uses an ARM template whose type is `Microsoft.PowerBI/privateLinkServicesForPowerBI` *even though the resource is for Fabric*, with location `global` and your Microsoft Entra tenant ID:

```json
{
  "$schema": "http://schema.management.azure.com/schemas/2015-01-01/deploymentTemplate.json#",
  "contentVersion": "1.0.0.0",
  "parameters": {},
  "resources": [
    {
      "type": "Microsoft.PowerBI/privateLinkServicesForPowerBI",
      "apiVersion": "2020-06-01",
      "name": "<resource-name>",
      "location": "global",
      "properties": { "tenantId": "<tenant-object-id>" }
    }
  ]
}
```

**Step 3: Create the private endpoint** with target sub-resource `Tenant`, and the three private DNS zones.

```bash
# Azure CLI: private endpoint for the tenant-level private link (not executed in Fabric)

# Variables
RESOURCE_GROUP="rg-casino-fabric-networking"
VNET_NAME="vnet-casino-hub"
SUBNET_NAME="snet-private-endpoints"
LOCATION="eastus2"
PE_NAME="pe-fabric-casino"
# Resource created in Step 2 (type Microsoft.PowerBI/privateLinkServicesForPowerBI)
PLS_RESOURCE_ID="/subscriptions/{sub-id}/resourceGroups/{rg}/providers/Microsoft.PowerBI/privateLinkServicesForPowerBI/{resource-name}"

# Create Private Endpoint
az network private-endpoint create \
  --name $PE_NAME \
  --resource-group $RESOURCE_GROUP \
  --vnet-name $VNET_NAME \
  --subnet $SUBNET_NAME \
  --private-connection-resource-id $PLS_RESOURCE_ID \
  --group-id "Tenant" \
  --connection-name "${PE_NAME}-connection" \
  --location $LOCATION

# Create the three Private DNS Zones named in the Learn article and link them to the VNet
for ZONE in privatelink.analysis.windows.net privatelink.pbidedicated.windows.net privatelink.prod.powerquery.microsoft.com; do
  az network private-dns zone create \
    --resource-group $RESOURCE_GROUP \
    --name "$ZONE"

  az network private-dns link vnet create \
    --resource-group $RESOURCE_GROUP \
    --zone-name "$ZONE" \
    --name "link-${ZONE//./-}" \
    --virtual-network $VNET_NAME \
    --registration-enabled false
done

# Register the zones with the private endpoint (one zone group, three zone configs)
az network private-endpoint dns-zone-group create \
  --resource-group $RESOURCE_GROUP \
  --endpoint-name $PE_NAME \
  --name "fabric-dns-group" \
  --private-dns-zone "privatelink.analysis.windows.net" \
  --zone-name "analysis"

az network private-endpoint dns-zone-group add \
  --resource-group $RESOURCE_GROUP \
  --endpoint-name $PE_NAME \
  --name "fabric-dns-group" \
  --private-dns-zone "privatelink.pbidedicated.windows.net" \
  --zone-name "pbidedicated"

az network private-endpoint dns-zone-group add \
  --resource-group $RESOURCE_GROUP \
  --endpoint-name $PE_NAME \
  --name "fabric-dns-group" \
  --private-dns-zone "privatelink.prod.powerquery.microsoft.com" \
  --zone-name "powerquery"
```

**Step 4: Configure Private DNS resolution for on-premises clients**

```bash
# Configure conditional forwarders for on-premises DNS for each privatelink zone above
# (privatelink.analysis.windows.net, privatelink.pbidedicated.windows.net,
#  privatelink.prod.powerquery.microsoft.com)

# For Windows DNS:
# Add-DnsServerConditionalForwarderZone -Name "privatelink.analysis.windows.net" -MasterServers 10.0.0.4

# For BIND:
# zone "privatelink.analysis.windows.net" {
#     type forward;
#     forwarders { 10.0.0.4; };  # Azure DNS resolver IP
# };
```

**Verify:** from a VM in the VNet, `nslookup <tenant-object-id-without-hyphens>-api.privatelink.analysis.windows.net` should return a private IP (per Learn).

**Optional: block public access.** Enable **Block Public Internet Access** in the same tenant settings page. Learn lists unsupported scenarios when it is on, for example Visual query in Warehouse, email subscriptions, and some mirroring types, and notes that Publish to Web and PDF/PowerPoint export are unsupported when Azure Private Link is enabled. Review the [private links overview](https://learn.microsoft.com/fabric/security/security-private-links-overview) before enabling it.

**Workspace-level private links** are a separate, newer option (F SKU workspaces only, per the capability matrix): see [Workspace-level private links](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-overview) and the [network isolation walkthrough](../capability-refresh/operations/04-network-isolation-and-keys/README.md).

### 5.3 Workspace Outbound Access Protection

> **Corrected 2026-12-04 against Microsoft Learn** ([Workspace outbound access protection overview](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview), [set up](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-set-up)). An earlier version of this step described a tenant-level "Managed Virtual Network" setting and a `managedVNetSettings` JSON payload. Neither appears in the documented interface and the payload has been removed. Not executed in Fabric.

Outbound access protection (OAP) is configured **per workspace**:

1. The workspace must be on a Fabric capacity (F SKU); Learn states no other capacity types are supported.
2. In the workspace go to **Workspace settings > Network Security**, and under **Outbound access protection** switch **Block outbound public access** to **On**. Learn says it can take about 15 minutes to apply (matrix note) and that Git integration is blocked unless you turn on **Allow Git integration**.
3. Add exceptions, which are the allow list. For Data Engineering and OneLake workloads use **managed private endpoints** to approved resources. For Data Factory items use **data connection rules** that allow specific cloud or gateway connections.

For the casino scenario, the allow list would contain only the approved SQL server, storage account and Key Vault, each as a managed private endpoint:

| Rule intent | Mechanism (per Learn) | Example target |
|---|---|---|
| Reach on-premises-replica SQL | Managed private endpoint | `Microsoft.Sql/servers/{server}` |
| Reach landing storage | Managed private endpoint | `Microsoft.Storage/storageAccounts/{account}` |
| Reach secrets | Managed private endpoint | `Microsoft.KeyVault/vaults/{vault}` |
| Allow a Dataflow connector | Data connection rule | A named cloud connection |

Limits to plan for (Learn): workspaces holding unsupported items cannot enable OAP until those are removed; OAP is not compatible with Fabric external data sharing; cross-tenant allow lists are not supported; when private links are enabled the portal cannot configure data connection rules, so use the Outbound Gateway Rules REST API. For the full design and the REST option see [Outbound access protection](../../best-practices/outbound-access-protection.md) and the [network isolation walkthrough](../capability-refresh/operations/04-network-isolation-and-keys/README.md).

---

## 🛠️ Step 6: Firewall Rules & IP Restrictions

### 6.1 IP Restriction Architecture

```mermaid
flowchart LR
    subgraph Allowed["Allowed Sources"]
        CORP_IP[Corporate IPs<br/>203.0.113.0/24]
        VPN_IP[VPN Range<br/>10.0.0.0/8]
        AZURE_IP[Azure IPs<br/>Specific regions]
    end

    subgraph Firewall["Azure Firewall"]
        RULES[Firewall<br/>Rules]
        NSG[Network<br/>Security Groups]
    end

    subgraph Fabric["Microsoft Fabric"]
        WORKSPACE[Workspace]
        API[Fabric APIs]
    end

    subgraph Blocked["Blocked"]
        UNKNOWN[Unknown IPs]
        FOREIGN[Foreign IPs]
    end

    CORP_IP --> RULES
    VPN_IP --> RULES
    AZURE_IP --> RULES
    RULES --> NSG --> WORKSPACE
    RULES --> NSG --> API

    UNKNOWN -.->|Blocked| RULES
    FOREIGN -.->|Blocked| RULES

    style Allowed fill:#27ae60,color:#fff
    style Blocked fill:#e74c3c,color:#fff
```

### 6.2 Configure Tenant- and Workspace-Level Network Restrictions

> **Corrected 2026-12-04 against Microsoft Learn.** An earlier version of this step said to "add allowed IP ranges" under the **Azure Private Link** tenant setting and showed a `Set-PowerBITenantSetting -Setting "AzurePrivateLink"` call with `allowedIpRanges`. Neither is a documented setting or cmdlet and both were removed. Not executed in Fabric.

Documented controls, from broadest to narrowest:

1. **Tenant Private Link plus Block Public Internet Access** (OneLake catalog > Govern > Configurations > Tenant settings; see Step 5.2). This blocks public access for the whole tenant rather than allow-listing IP ranges.
2. **Microsoft Entra Conditional Access** with named locations restricts sign-in by network location (see Step 8).
3. **Workspace IP firewall rules (public preview).** A workspace admin allows inbound connections only from listed **public** IP addresses ([overview](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-overview), [set up](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up)). Learn states: inbound only (outbound is not restricted), up to 256 rules per workspace, private ranges (10.x, 172.16-31.x, 192.168.x) are not supported, and public IPs of VMs on virtual networks with private endpoints cannot be used. The setup article uses the tenant setting *Configure workspace IP firewall rules (stage unconfirmed)*. Portal path: workspace settings > **Inbound networking**. The REST calls and a reviewed rule-set example are in [Workspace IP firewall](../../features/workspace-ip-firewall.md).

Because the corporate-VPN range `10.0.0.0/8` in the diagram above is a private range, it cannot be a workspace IP firewall rule; reach those workspaces through a private endpoint instead.

### 6.3 Workspace-Level Access Controls

> **Corrected 2026-12-04 against Microsoft Learn.** An earlier version called `PATCH /v1/workspaces/{id}/settings` with a `workspaceV2Settings` payload (`blockAccessFromPublicNetworks`, `allowedServicePrincipals`, `allowGuestAccess`). That payload is not documented and was removed. Workspace access is controlled by **workspace roles**, the network controls in 6.2 and Step 5, and tenant settings. Not executed in Fabric.

The documented call for granting a workspace role to a principal, including a service principal, is [Add Workspace Role Assignment](https://learn.microsoft.com/rest/api/fabric/core/workspaces/add-workspace-role-assignment) (`POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/roleAssignments`). Per Learn, the caller needs the Member role or higher, the delegated scope is `Workspace.ReadWrite.All`, and a workspace holds at most 1,000 users or groups in roles.

```python
# Grant a workspace role to a service principal (documented endpoint; not executed in Fabric)
import requests

def add_workspace_role(workspace_id: str, principal_id: str, role: str, token: str):
    """
    Add a workspace role assignment for a service principal.
    role is one of: Admin, Member, Contributor, Viewer.
    """
    url = f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}/roleAssignments"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = {
        "principal": {"id": principal_id, "type": "ServicePrincipal"},
        "role": role,
    }
    return requests.post(url, headers=headers, json=body, timeout=60)

# ETL identity gets Contributor; the report identity gets Viewer (least privilege)
add_workspace_role(workspace_id, etl_spn_object_id, "Contributor", token)
add_workspace_role(workspace_id, reports_spn_object_id, "Viewer", token)
```

Guest access and service principal use of Fabric APIs are governed by **tenant settings** in the admin portal (for example, the setting that lets service principals call Fabric APIs), not by a per-workspace payload. Check the current names in the [tenant settings index](https://learn.microsoft.com/fabric/admin/tenant-settings-index).

---

## 🛠️ Step 7: Service Principal Security

### 7.1 Service Principal Architecture

```mermaid
flowchart TB
    subgraph SPNs["Service Principals"]
        SPN_ETL[SPN: Fabric-ETL<br/>Pipeline execution]
        SPN_REPORT[SPN: Fabric-Reports<br/>Report refresh]
        SPN_ADMIN[SPN: Fabric-Admin<br/>Management only]
    end

    subgraph Permissions["Assigned Permissions"]
        P_READ[Lakehouse.Read]
        P_WRITE[Lakehouse.ReadWrite]
        P_PIPELINE[Pipeline.Execute]
        P_REPORT[Report.ReadWrite]
        P_ADMIN[Workspace.Admin]
    end

    subgraph Resources["Fabric Resources"]
        LH[Lakehouses]
        PIPE[Pipelines]
        RPT[Reports]
        WS[Workspace Settings]
    end

    SPN_ETL --> P_WRITE --> LH
    SPN_ETL --> P_PIPELINE --> PIPE

    SPN_REPORT --> P_READ --> LH
    SPN_REPORT --> P_REPORT --> RPT

    SPN_ADMIN --> P_ADMIN --> WS

    style SPN_ETL fill:#3498db,color:#fff
    style SPN_REPORT fill:#27ae60,color:#fff
    style SPN_ADMIN fill:#e74c3c,color:#fff
```

### 7.2 Create Least-Privilege Service Principals

```bash
# Azure CLI: Create service principals with minimal permissions

# ETL Service Principal
az ad sp create-for-rbac \
  --name "spn-casino-fabric-etl" \
  --role "Contributor" \
  --scopes "/subscriptions/{sub-id}/resourceGroups/rg-casino-fabric" \
  --years 2

# Store credentials in Key Vault
az keyvault secret set \
  --vault-name "kv-casino-secrets" \
  --name "spn-fabric-etl-secret" \
  --value "{client-secret}"

# Report Refresh Service Principal (read-only)
az ad sp create-for-rbac \
  --name "spn-casino-fabric-reports" \
  --role "Reader" \
  --scopes "/subscriptions/{sub-id}/resourceGroups/rg-casino-fabric" \
  --years 2
```

### 7.3 Assign Fabric Workspace Permissions

```powershell
# PowerShell: Assign service principal to Fabric workspace

# Connect to Fabric
Connect-PowerBIServiceAccount

# Get workspace
$workspace = Get-PowerBIWorkspace -Name "casino-fabric-poc"

# Add ETL service principal as Member
Add-PowerBIWorkspaceUser `
  -Id $workspace.Id `
  -UserPrincipalName "spn-casino-fabric-etl@casino.onmicrosoft.com" `
  -AccessRight "Member"

# Add Reports service principal as Viewer
Add-PowerBIWorkspaceUser `
  -Id $workspace.Id `
  -UserPrincipalName "spn-casino-fabric-reports@casino.onmicrosoft.com" `
  -AccessRight "Viewer"
```

### 7.4 Service Principal Rotation Policy

```python
# Python: Automated credential rotation
from azure.identity import ClientSecretCredential
from azure.keyvault.secrets import SecretClient
from datetime import datetime, timedelta
import logging

def rotate_service_principal_secret(
    tenant_id: str,
    client_id: str,
    key_vault_url: str,
    secret_name: str
):
    """
    Rotate service principal secret and update Key Vault.
    """

    from azure.graphrbac import GraphRbacManagementClient
    from azure.graphrbac.models import PasswordCredential

    # Generate new secret
    new_secret = generate_secure_secret()
    expiry_date = datetime.utcnow() + timedelta(days=90)

    # Update in Microsoft Entra ID
    graph_client = GraphRbacManagementClient(credential, tenant_id)

    password_cred = PasswordCredential(
        value=new_secret,
        end_date=expiry_date
    )

    graph_client.service_principals.update_password_credentials(
        client_id,
        [password_cred]
    )

    # Update Key Vault
    kv_client = SecretClient(vault_url=key_vault_url, credential=credential)
    kv_client.set_secret(secret_name, new_secret)

    logging.info(f"Rotated secret for {client_id}, expires {expiry_date}")

    return True
```

---

## 🛠️ Step 8: Conditional Access Policies

### 8.1 Conditional Access Architecture

```mermaid
flowchart TB
    subgraph Signals["Access Signals"]
        USER[User Identity]
        DEVICE[Device State]
        LOCATION[Location/IP]
        RISK[Sign-in Risk]
        APP[Application]
    end

    subgraph Conditions["Evaluated Conditions"]
        C1[Is user in<br/>allowed group?]
        C2[Is device<br/>compliant?]
        C3[Is location<br/>trusted?]
        C4[Is risk<br/>acceptable?]
    end

    subgraph Actions["Access Decisions"]
        ALLOW[Allow Access]
        MFA[Require MFA]
        BLOCK[Block Access]
        LIMITED[Limited Access]
    end

    USER --> C1
    DEVICE --> C2
    LOCATION --> C3
    RISK --> C4

    C1 -->|Yes + Compliant + Trusted| ALLOW
    C1 -->|Yes + Unknown Location| MFA
    C1 -->|High Risk| BLOCK
    C1 -->|Non-compliant Device| LIMITED

    style ALLOW fill:#27ae60,color:#fff
    style MFA fill:#f39c12,color:#fff
    style BLOCK fill:#e74c3c,color:#fff
    style LIMITED fill:#3498db,color:#fff
```

### 8.2 Create Fabric-Specific Conditional Access Policies

**Policy 1: Require MFA for Fabric Access**

```json
{
  "displayName": "Casino-Fabric-RequireMFA",
  "state": "enabled",
  "conditions": {
    "applications": {
      "includeApplications": [
        "00000009-0000-0000-c000-000000000000"
      ]
    },
    "users": {
      "includeGroups": [
        "sg-fabric-users"
      ]
    },
    "locations": {
      "includeLocations": [
        "All"
      ],
      "excludeLocations": [
        "TrustedLocations"
      ]
    }
  },
  "grantControls": {
    "operator": "OR",
    "builtInControls": [
      "mfa"
    ]
  }
}
```

**Policy 2: Block Access from Non-Compliant Devices**

```json
{
  "displayName": "Casino-Fabric-RequireCompliantDevice",
  "state": "enabled",
  "conditions": {
    "applications": {
      "includeApplications": [
        "00000009-0000-0000-c000-000000000000"
      ]
    },
    "users": {
      "includeGroups": [
        "sg-fabric-analysts",
        "sg-fabric-engineers"
      ]
    },
    "platforms": {
      "includePlatforms": [
        "windows",
        "macOS"
      ]
    }
  },
  "grantControls": {
    "operator": "AND",
    "builtInControls": [
      "compliantDevice",
      "mfa"
    ]
  }
}
```

**Policy 3: Block Compliance Data Access Outside Secure Network**

```json
{
  "displayName": "Casino-Fabric-ComplianceDataRestricted",
  "state": "enabled",
  "conditions": {
    "applications": {
      "includeApplications": [
        "00000009-0000-0000-c000-000000000000"
      ]
    },
    "users": {
      "includeGroups": [
        "sg-compliance-officers"
      ]
    },
    "locations": {
      "includeLocations": [
        "All"
      ],
      "excludeLocations": [
        "CorporateHQ",
        "SecureVPN"
      ]
    },
    "clientAppTypes": [
      "browser",
      "mobileAppsAndDesktopClients"
    ]
  },
  "grantControls": {
    "operator": "OR",
    "builtInControls": [
      "block"
    ]
  },
  "sessionControls": {
    "signInFrequency": {
      "value": 1,
      "type": "hours"
    }
  }
}
```

### 8.3 Named Locations for Casino Properties

```powershell
# PowerShell: Create named locations for Conditional Access

# Connect to Microsoft Graph
Connect-MgGraph -Scopes "Policy.ReadWrite.ConditionalAccess"

# Create named location for HQ
$hqLocation = @{
    "@odata.type" = "#microsoft.graph.ipNamedLocation"
    displayName = "Casino-HQ-LasVegas"
    isTrusted = $true
    ipRanges = @(
        @{
            "@odata.type" = "#microsoft.graph.iPv4CidrRange"
            cidrAddress = "203.0.113.0/24"
        }
    )
}

New-MgIdentityConditionalAccessNamedLocation -BodyParameter $hqLocation

# Create named location for each property
$properties = @(
    @{ Name = "Casino-LV001-Bellagio"; CIDR = "203.0.114.0/24" },
    @{ Name = "Casino-AC001-Borgata"; CIDR = "203.0.115.0/24" },
    @{ Name = "Casino-BX001-Beau"; CIDR = "203.0.116.0/24" }
)

foreach ($prop in $properties) {
    $location = @{
        "@odata.type" = "#microsoft.graph.ipNamedLocation"
        displayName = $prop.Name
        isTrusted = $true
        ipRanges = @(
            @{
                "@odata.type" = "#microsoft.graph.iPv4CidrRange"
                cidrAddress = $prop.CIDR
            }
        )
    }
    New-MgIdentityConditionalAccessNamedLocation -BodyParameter $location
}
```

---

## 🛠️ Step 9: Encryption Configuration

### 9.1 Encryption Architecture

```mermaid
flowchart TB
    subgraph AtRest["Encryption at Rest"]
        ONELAKE[OneLake Storage]
        DELTA[Delta Files]
        SEMANTIC[Semantic Models]

        AES256[AES-256<br/>Encryption]
        CMK[Customer-Managed<br/>Keys Optional]
    end

    subgraph InTransit["Encryption in Transit"]
        TLS13[TLS 1.3]
        HTTPS[HTTPS Only]
        MUTUAL[Mutual TLS<br/>for APIs]
    end

    subgraph KeyMgmt["Key Management"]
        KV[Azure<br/>Key Vault]
        HSM[Managed<br/>HSM]
        ROTATION[Automatic<br/>Rotation]
    end

    ONELAKE --> AES256
    DELTA --> AES256
    SEMANTIC --> AES256
    AES256 --> CMK

    CMK --> KV
    KV --> HSM
    KV --> ROTATION

    TLS13 --> HTTPS --> MUTUAL
```

### 9.2 Configure Customer-Managed Keys (CMK)

```bash
# Azure CLI: Set up Customer-Managed Keys for Fabric

# Create Key Vault with HSM protection
az keyvault create \
  --name "kv-casino-fabric-cmk" \
  --resource-group "rg-casino-security" \
  --location "eastus2" \
  --sku "premium" \
  --enable-purge-protection true \
  --retention-days 90

# Create encryption key
az keyvault key create \
  --vault-name "kv-casino-fabric-cmk" \
  --name "fabric-encryption-key" \
  --kty RSA \
  --size 4096 \
  --ops encrypt decrypt wrapKey unwrapKey

# Get key identifier
KEY_ID=$(az keyvault key show \
  --vault-name "kv-casino-fabric-cmk" \
  --name "fabric-encryption-key" \
  --query "key.kid" -o tsv)

echo "Key ID: $KEY_ID"

# Enable automatic key rotation
az keyvault key rotation-policy update \
  --vault-name "kv-casino-fabric-cmk" \
  --name "fabric-encryption-key" \
  --value @rotation-policy.json
```

**rotation-policy.json:**

```json
{
  "lifetimeActions": [
    {
      "trigger": {
        "timeAfterCreate": "P90D"
      },
      "action": {
        "type": "Rotate"
      }
    },
    {
      "trigger": {
        "timeBeforeExpiry": "P30D"
      },
      "action": {
        "type": "Notify"
      }
    }
  ],
  "attributes": {
    "expiryTime": "P1Y"
  }
}
```

### 9.3 TLS Configuration Verification

```python
# Python: Verify TLS configuration for Fabric endpoints
import ssl
import socket
from datetime import datetime

def check_tls_config(hostname: str, port: int = 443):
    """
    Verify TLS configuration for Fabric endpoint.
    """
    context = ssl.create_default_context()

    with socket.create_connection((hostname, port)) as sock:
        with context.wrap_socket(sock, server_hostname=hostname) as ssock:
            cert = ssock.getpeercert()
            cipher = ssock.cipher()
            version = ssock.version()

            print(f"Host: {hostname}")
            print(f"TLS Version: {version}")
            print(f"Cipher Suite: {cipher[0]}")
            print(f"Cipher Bits: {cipher[2]}")
            print(f"Certificate Issuer: {cert['issuer']}")
            print(f"Certificate Expiry: {cert['notAfter']}")

            # Verify TLS 1.2 or higher
            assert version in ['TLSv1.2', 'TLSv1.3'], f"Insecure TLS version: {version}"

            # Verify strong cipher
            assert cipher[2] >= 256, f"Weak cipher strength: {cipher[2]}"

            print("TLS configuration verified successfully")
            return True

# Check Fabric endpoints
endpoints = [
    "api.fabric.microsoft.com",
    "app.fabric.microsoft.com",
    "onelake.dfs.fabric.microsoft.com"
]

for endpoint in endpoints:
    check_tls_config(endpoint)
```

---

## 🛠️ Step 10: Audit Logging & Compliance

### 10.1 Audit Architecture

```mermaid
flowchart TB
    subgraph Sources["Audit Sources"]
        FABRIC[Fabric<br/>Activities]
        ENTRA[Entra ID<br/>Sign-ins]
        PURVIEW[Purview<br/>Activities]
        AZURE[Azure<br/>Resource Logs]
    end

    subgraph Collection["Log Collection"]
        LAW[Log Analytics<br/>Workspace]
        EVENTHUB[Event<br/>Hub]
        STORAGE[Archive<br/>Storage]
    end

    subgraph Analysis["Analysis & Alerting"]
        SENTINEL[Microsoft<br/>Sentinel]
        WORKBOOKS[Azure<br/>Workbooks]
        ALERTS[Alert<br/>Rules]
    end

    subgraph Retention["Retention & Compliance"]
        HOT[Hot Storage<br/>90 days]
        WARM[Warm Storage<br/>1 year]
        COLD[Cold Storage<br/>7 years]
    end

    FABRIC --> LAW
    ENTRA --> LAW
    PURVIEW --> LAW
    AZURE --> LAW

    LAW --> SENTINEL
    LAW --> WORKBOOKS
    SENTINEL --> ALERTS

    LAW --> HOT
    HOT --> WARM
    WARM --> COLD
    EVENTHUB --> STORAGE
```

### 10.2 Configure Unified Audit Logging

```powershell
# PowerShell: Enable comprehensive audit logging

# Connect to services
Connect-ExchangeOnline
Connect-AzAccount

# Enable unified audit logging
Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true

# Configure audit log retention (E5 required for extended retention)
$auditLogConfig = @{
    RecordType = @(
        "PowerBIAudit",
        "FabricAudit",
        "PurviewAudit",
        "AzureActiveDirectory"
    )
    RetentionPeriod = 365  # 1 year
}

# Create audit retention policy
New-UnifiedAuditLogRetentionPolicy `
  -Name "Casino-Fabric-Audit-Retention" `
  -Description "7-year retention for casino compliance" `
  -RecordTypes $auditLogConfig.RecordType `
  -RetentionDuration SevenYears `
  -Priority 100
```

### 10.3 Create Compliance Audit Queries

```kusto
// KQL: Compliance audit queries for Log Analytics

// Query 1: All Fabric access by compliance-relevant tables
FabricAudit
| where TimeGenerated > ago(24h)
| where Activity in ("ViewReport", "ReadData", "ExportData")
| where ObjectName contains "compliance" or ObjectName contains "ctr" or ObjectName contains "sar"
| project TimeGenerated, UserId, Activity, ObjectName, ClientIP, UserAgent
| sort by TimeGenerated desc

// Query 2: Suspicious after-hours access
FabricAudit
| where TimeGenerated > ago(7d)
| extend Hour = datetime_part("hour", TimeGenerated)
| where Hour < 6 or Hour > 22  // Outside business hours
| where Activity in ("ExportData", "DownloadReport", "CopyData")
| summarize AccessCount = count() by UserId, Activity, bin(TimeGenerated, 1d)
| where AccessCount > 5

// Query 3: Failed access attempts
SigninLogs
| where TimeGenerated > ago(24h)
| where AppDisplayName == "Microsoft Fabric"
| where ResultType != 0  // Failed sign-ins
| project TimeGenerated, UserPrincipalName, IPAddress, Location, ResultDescription
| summarize FailedAttempts = count() by UserPrincipalName, IPAddress
| where FailedAttempts > 3

// Query 4: Sensitive data access report
FabricAudit
| where TimeGenerated > ago(30d)
| where Activity == "ReadData"
| where ObjectName has_any ("player", "ssn", "financial", "compliance")
| summarize
    TotalAccess = count(),
    UniqueUsers = dcount(UserId),
    FirstAccess = min(TimeGenerated),
    LastAccess = max(TimeGenerated)
    by ObjectName
| order by TotalAccess desc

// Query 5: Data export tracking (for DLP)
FabricAudit
| where TimeGenerated > ago(7d)
| where Activity in ("ExportData", "DownloadReport", "CopyToClipboard")
| where ObjectName has_any ("player", "financial", "compliance")
| project TimeGenerated, UserId, Activity, ObjectName, DataSize, ClientIP
| order by TimeGenerated desc
```

### 10.4 Automated Compliance Reports

```python
# Python: Generate automated compliance reports
from azure.monitor.query import LogsQueryClient
from azure.identity import DefaultAzureCredential
from datetime import datetime, timedelta
import pandas as pd

def generate_compliance_report(workspace_id: str, days: int = 30):
    """
    Generate monthly compliance report for casino data access.
    """
    credential = DefaultAzureCredential()
    client = LogsQueryClient(credential)

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=days)

    queries = {
        "total_access": """
            FabricAudit
            | where TimeGenerated between(datetime({start}) .. datetime({end}))
            | summarize TotalEvents = count() by Activity
        """,
        "user_activity": """
            FabricAudit
            | where TimeGenerated between(datetime({start}) .. datetime({end}))
            | summarize
                AccessCount = count(),
                UniqueObjects = dcount(ObjectName)
                by UserId
            | top 50 by AccessCount
        """,
        "sensitive_access": """
            FabricAudit
            | where TimeGenerated between(datetime({start}) .. datetime({end}))
            | where ObjectName has_any ("compliance", "ctr", "sar", "player_pii")
            | summarize
                AccessCount = count()
                by UserId, ObjectName, Activity
        """,
        "export_events": """
            FabricAudit
            | where TimeGenerated between(datetime({start}) .. datetime({end}))
            | where Activity in ("ExportData", "DownloadReport")
            | project TimeGenerated, UserId, ObjectName, DataSize
        """
    }

    report = {}

    for name, query in queries.items():
        formatted_query = query.format(
            start=start_time.isoformat(),
            end=end_time.isoformat()
        )
        response = client.query_workspace(workspace_id, formatted_query)
        report[name] = pd.DataFrame(response.tables[0].rows,
                                    columns=[c.name for c in response.tables[0].columns])

    # Generate summary
    summary = {
        "report_period": f"{start_time.date()} to {end_time.date()}",
        "total_events": report["total_access"]["TotalEvents"].sum(),
        "unique_users": report["user_activity"]["UserId"].nunique(),
        "sensitive_data_accesses": len(report["sensitive_access"]),
        "export_events": len(report["export_events"]),
        "generated_at": datetime.utcnow().isoformat()
    }

    return report, summary

# Generate and save report
report, summary = generate_compliance_report(log_analytics_workspace_id, days=30)

print("Compliance Report Summary:")
print(f"  Period: {summary['report_period']}")
print(f"  Total Events: {summary['total_events']}")
print(f"  Unique Users: {summary['unique_users']}")
print(f"  Sensitive Data Accesses: {summary['sensitive_data_accesses']}")
print(f"  Export Events: {summary['export_events']}")
```

---

## 🛠️ Step 11: Gaming Industry Compliance Mapping

### 11.1 PCI-DSS Compliance Controls

| PCI-DSS Requirement | Fabric Implementation | Tutorial Section |
|---------------------|----------------------|------------------|
| **1. Firewall Configuration** | Private Link, outbound access protection, workspace IP firewall (stage unconfirmed) | Step 5, Step 6 |
| **2. Vendor Defaults** | Custom service principals, no default passwords | Step 7 |
| **3. Protect Stored Data** | Encryption at rest (AES-256), CMK | Step 9 |
| **4. Encrypt Transmission** | TLS 1.3 for all connections | Step 9 |
| **5. Anti-virus** | Azure Defender for Cloud integration | Azure Security |
| **6. Secure Systems** | Managed service, automatic patching | Platform |
| **7. Restrict Access** | RLS, OLS, RBAC, least privilege | Steps 1-3, 7 |
| **8. Identify Users** | Entra ID, MFA, Conditional Access | Step 8 |
| **9. Physical Security** | Azure datacenter controls | Microsoft responsibility |
| **10. Track Access** | Unified audit logging, Sentinel | Step 10 |
| **11. Test Security** | Regular security assessments | Operations |
| **12. Security Policy** | Documented policies, training | Governance |

### 11.2 NIGC MICS Controls

| MICS Requirement | Fabric Implementation | Notes |
|------------------|----------------------|-------|
| **Access Controls** | RLS by property, role-based access | Restrict by gaming license |
| **Audit Trails** | 7-year retention, immutable logs | Regulatory requirement |
| **Data Integrity** | Delta Lake ACID transactions | Prevents unauthorized changes |
| **Separation of Duties** | Distinct roles for cage, slots, compliance | Role-based access |
| **Change Management** | Git integration, approval workflows | CI/CD controls |
| **Reporting Requirements** | CTR/SAR automated generation | Gold layer views |

### 11.3 Compliance Validation Checklist

```mermaid
flowchart TB
    subgraph Controls["Security Controls"]
        C1[Authentication<br/>Entra ID + MFA]
        C2[Authorization<br/>RLS + OLS + RBAC]
        C3[Network Security<br/>Private Link + Firewall]
        C4[Data Protection<br/>Encryption + Masking]
        C5[Audit Logging<br/>Unified Logs + SIEM]
        C6[Governance<br/>Purview + Labels]
    end

    subgraph Compliance["Compliance Requirements"]
        PCI[PCI-DSS]
        NIGC[NIGC MICS]
        BSA[FinCEN/BSA]
        STATE[State Gaming]
    end

    C1 --> PCI
    C1 --> NIGC
    C2 --> NIGC
    C2 --> STATE
    C3 --> PCI
    C4 --> PCI
    C4 --> BSA
    C5 --> NIGC
    C5 --> BSA
    C6 --> STATE
```

---

## ✅ Validation Checklist

Before moving to the next tutorial, verify:

- [ ] **RLS Configured** - Row-Level Security implemented for player and property data
- [ ] **OLS Configured** - Object-Level Security hiding sensitive columns (SSN, cards)
- [ ] **Data Masking Active** - Dynamic masking applied to PII in Gold layer views
- [ ] **Sensitivity Labels Applied** - All Fabric assets properly labeled
- [ ] **Private Link Configured** - Private endpoints established for Fabric access
- [ ] **Firewall Rules Active** - Block Public Internet Access and/or workspace IP firewall rules (stage unconfirmed) enforced
- [ ] **Service Principals Secured** - Least-privilege access, secrets in Key Vault
- [ ] **Conditional Access Policies** - MFA and device compliance enforced
- [ ] **Encryption Verified** - TLS 1.3 in transit, AES-256 at rest confirmed
- [ ] **Audit Logging Enabled** - Unified logging with 7-year retention
- [ ] **Compliance Mapping Complete** - PCI-DSS and NIGC requirements addressed

<details>
<summary>How to verify each item</summary>

### RLS Configured
```dax
// In Power BI Desktop, use "View as Role" to test:
// 1. Open semantic model
// 2. Modeling > View as > Select role
// 3. Verify data filters correctly
```

### OLS Configured
```dax
// Test OLS by querying restricted column
EVALUATE
SELECTCOLUMNS(DIM_PLAYER, "SSN", [ssn_hash])
// Should return error for restricted roles
```

### Private Link Configured
```bash
# Verify private endpoint resolution
nslookup api.fabric.microsoft.com
# Should resolve to private IP (10.x.x.x)
```

### Audit Logging Enabled
```kusto
// Query Log Analytics
FabricAudit
| where TimeGenerated > ago(1h)
| count
// Should return > 0
```

</details>

---

## 🔧 Troubleshooting

| Issue | Symptoms | Solution |
|-------|----------|----------|
| RLS not filtering | Users see all data | Verify role membership, check DAX filter syntax |
| OLS not hiding columns | Sensitive columns visible | Confirm metadataPermission = "none" in role definition |
| Private Link connection fails | Timeout errors | Check DNS resolution, verify NSG rules |
| Conditional Access blocking valid users | Access denied | Review policy conditions, check named locations |
| Audit logs missing | No entries in Log Analytics | Verify diagnostic settings, check retention policies |
| CMK encryption fails | Key not found errors | Verify Key Vault access policies, check key permissions |
| Service principal auth fails | 401/403 errors | Rotate secret, verify workspace permissions |

---

## 💡 Best Practices

### Security Implementation

| Practice | Description | Priority |
|----------|-------------|----------|
| **Defense in Depth** | Layer multiple security controls | Critical |
| **Least Privilege** | Grant minimum required permissions | Critical |
| **Zero Trust** | Verify explicitly, assume breach | High |
| **Encryption Everywhere** | Encrypt data at rest and in transit | Critical |
| **Audit Everything** | Log all access and changes | Critical |
| **Regular Reviews** | Quarterly access and policy reviews | High |

### Casino/Gaming Specific

| Practice | Description |
|----------|-------------|
| **Property Isolation** | Use RLS to enforce property-level data separation |
| **Compliance Officer Access** | Create dedicated role with full audit access |
| **CTR/SAR Protection** | Apply highest sensitivity labels to compliance data |
| **Gaming License Verification** | Integrate with HR system for license status |
| **Regulatory Audit Preparation** | Maintain exportable audit reports |
| **Incident Response Plan** | Document security incident procedures |

---

## 🎉 Summary

Congratulations! You have successfully implemented enterprise-grade security for Microsoft Fabric in a casino/gaming environment:

- Implemented Row-Level Security for property and player data segmentation
- Configured Object-Level Security to protect sensitive columns
- Applied Dynamic Data Masking for PII protection
- Set up sensitivity labels with Microsoft Purview integration
- Configured Private Link and workspace outbound access protection for secure connectivity
- Established network restrictions (workspace IP firewall rules, stage unconfirmed)
- Secured service principals with least-privilege access
- Implemented Conditional Access policies with MFA
- Configured encryption at rest and in transit
- Set up comprehensive audit logging for compliance
- Addressed PCI-DSS and NIGC MICS requirements

Your Fabric environment now meets enterprise security standards for the regulated casino/gaming industry.

---

## ➡️ Next Steps

Continue to **[Tutorial 15: Cost Management](../15-cost-optimization/README.md)** to learn how to monitor, optimize, and control Microsoft Fabric costs.

---

## 📚 Additional Resources

| Resource | Link |
|----------|------|
| Microsoft Fabric Security Documentation | [Microsoft Learn](https://learn.microsoft.com/fabric/security/) |
| Row-Level Security in Power BI | [RLS Guide](https://learn.microsoft.com/power-bi/enterprise/service-admin-rls) |
| Object-Level Security | [OLS Documentation](https://learn.microsoft.com/analysis-services/tabular-models/object-level-security) |
| Azure Private Link | [Private Link Overview](https://learn.microsoft.com/azure/private-link/private-link-overview) |
| Fabric tenant private links | [Set up and use private links](https://learn.microsoft.com/fabric/security/security-private-links-use) |
| Workspace outbound access protection | [Overview](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview) |
| Workspace IP firewall (stage unconfirmed) | [Overview](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-overview) |
| Capability refresh walkthrough | [Network isolation and keys](../capability-refresh/operations/04-network-isolation-and-keys/README.md) |
| Conditional Access | [CA Documentation](https://learn.microsoft.com/azure/active-directory/conditional-access/) |
| Microsoft Purview | [Purview Documentation](https://learn.microsoft.com/purview/) |
| PCI-DSS Compliance | [PCI Security Standards](https://www.pcisecuritystandards.org/) |
| NIGC MICS Standards | [NIGC Website](https://www.nigc.gov/compliance/minimum-internal-control-standards) |

---

## 🧭 Navigation

| Previous | Up | Next |
|----------|-----|------|
| [⬅️ 13-Migration Planning](../13-migration-planning/README.md) | [📖 Tutorials Index](../index.md) | [15-Cost Optimization](../15-cost-optimization/README.md) ➡️ |

---

> 💬 **Questions or issues?** Open an issue in the [GitHub repository](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues).

---

[⬆️ Back to Top](#tutorial-14-security--network-configuration) | [📚 Tutorials](../index.md) | [🏠 Home](../../index.md)
