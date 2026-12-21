# Fabric notebook source
# MAGIC %md
# MAGIC # 🧭 Hitchhiker's Guide — 03: Security & Identity
# MAGIC
# MAGIC ## Sections
# MAGIC
# MAGIC | # | Topic |
# MAGIC |---|---|
# MAGIC | A | OneLake security role: RLS + CLS via REST |
# MAGIC | B | Warehouse RLS |
# MAGIC | C | Warehouse CLS |
# MAGIC | D | Warehouse DDM (Dynamic Data Masking) |
# MAGIC | E | Semantic model RLS via DAX role |
# MAGIC | F | Workspace identity token from notebook |
# MAGIC | G | Service principal token via MSAL |
# MAGIC | H | Key Vault: get / put secret |
# MAGIC | I | "Who am I?" — current user + workspace identity |

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/network-security.md`
# MAGIC - `docs/features/onelake-security.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Cloud endpoints (commercial by default)
# MAGIC
# MAGIC Set `CLOUD = "gcc-high"` for Fabric in GCC High (Azure US Government).
# MAGIC Hosts below marked *not documented* are `None` on purpose: Microsoft Learn
# MAGIC does not publish them for GCC High (checked 2026-12-20), so set them in
# MAGIC `ENDPOINT_OVERRIDES` once you have confirmed them for your tenant. Not tested in GCC High.
# MAGIC Sources: [Fabric for GCC High](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high),
# MAGIC [Power BI embedding in national clouds](https://learn.microsoft.com/en-us/power-bi/developer/embedded/embed-sample-for-customers-national-clouds) (Power BI audience),
# MAGIC [Azure IoT Operations in Azure Government](https://learn.microsoft.com/en-us/azure/iot-operations/overview-azure-government) (OneLake host),
# MAGIC [Azure Government vs global Azure](https://learn.microsoft.com/en-us/azure/azure-government/compare-azure-government-global-azure).

# COMMAND ----------

CLOUD = "commercial"  # parameter: "commercial" | "gcc-high"
ENDPOINT_OVERRIDES = {}  # e.g. {"fabric_audience": "<confirmed audience>"}

_CLOUDS = {
    "commercial": {
        "login": "https://login.microsoftonline.com",
        "fabric_api": "https://api.fabric.microsoft.com",
        "fabric_audience": "https://api.fabric.microsoft.com",
        "pbi_api": "https://api.powerbi.com",
        "pbi_audience": "https://analysis.windows.net/powerbi/api",
        "pbi_xmla": "powerbi://api.powerbi.com",
        "onelake": "onelake.dfs.fabric.microsoft.com",
    },
    "gcc-high": {
        # Documented on Microsoft Learn:
        "login": "https://login.microsoftonline.us",
        "fabric_api": "https://highapi.fabric.microsoft.us",
        "pbi_api": "https://api.high.powerbigov.us",
        "pbi_audience": "https://high.analysis.usgovcloudapi.net/powerbi/api",
        "onelake": "onelake.dfs.fabric.microsoft.us",
        # Not documented on Microsoft Learn (set via ENDPOINT_OVERRIDES):
        "fabric_audience": None,
        "pbi_xmla": None,
    },
}


def ep(name: str) -> str:
    """Endpoint for the selected cloud; fails loudly instead of guessing."""
    value = ENDPOINT_OVERRIDES.get(name, _CLOUDS[CLOUD][name])
    if value is None:
        raise ValueError(
            f"'{name}' is not documented for CLOUD={CLOUD!r}; set ENDPOINT_OVERRIDES[{name!r}]."
        )
    return value

# COMMAND ----------

# MAGIC %md
# MAGIC ## A — OneLake security role (RLS GA, CLS Preview)
# MAGIC
# MAGIC `PUT /v1/workspaces/{ws}/items/{item}/dataAccessRoles`
# MAGIC
# MAGIC 🔗 [create-or-update-data-access-roles](https://learn.microsoft.com/en-us/rest/api/fabric/core/onelake-data-access-security/create-or-update-data-access-roles)

# COMMAND ----------

import json, requests
token = notebookutils.credentials.getToken(ep("fabric_audience"))
hdr = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
ws = notebookutils.runtime.context.currentWorkspaceId
item = "<lakehouseId>"

body = {
  "value": [{
    "name": "FinanceReader",
    "decisionRules": [{
      "effect": "Permit",
      "permission": [
        {"attributeName": "Path",   "attributeValueIncludedIn": ["*"]},
        {"attributeName": "Action", "attributeValueIncludedIn": ["Read"]}
      ],
      "constraints": {
        "rows": [{
          "tablePath": "/Tables/fact_sales",
          "value": "select * from fact_sales where region_code = 'EMEA'"
        }],
        "columns": [{
          "tablePath": "/Tables/dim_customer",
          "columnNames": ["customer_id"],
          "columnEffect": "Deny",     # ⚠️ PREVIEW (CLS)
          "columnAction": ["Read"]
        }]
      }
    }],
    "members": {
      "microsoftEntraMembers": [{
        "objectId": "<group-or-user-id>",
        "tenantId": "<tenant-id>"
      }]
    }
  }]
}
r = requests.put(
  f"{ep('fabric_api')}/v1/workspaces/{ws}/items/{item}/dataAccessRoles",
  headers=hdr, data=json.dumps(body), timeout=60,
)
print(r.status_code, r.text[:400])

# COMMAND ----------

# MAGIC %md
# MAGIC ## B — Warehouse RLS
# MAGIC
# MAGIC 🔗 [tutorial-row-level-security](https://learn.microsoft.com/en-us/fabric/data-warehouse/tutorial-row-level-security)

# COMMAND ----------

# Run via pyodbc or Fabric SQL Editor
sql = """
CREATE FUNCTION Security.fn_securitypredicate(@SalesRep AS sysname)
RETURNS TABLE WITH SCHEMABINDING AS
RETURN SELECT 1 AS fn_securitypredicate_result
       WHERE @SalesRep = USER_NAME() OR USER_NAME() = 'manager@contoso.com';

CREATE SECURITY POLICY SalesFilter
ADD FILTER PREDICATE Security.fn_securitypredicate(SalesRep) ON dbo.Sales
WITH (STATE = ON);
"""

# COMMAND ----------

# MAGIC %md
# MAGIC ## C — Warehouse CLS

# COMMAND ----------

sql = """
GRANT SELECT ON dbo.Membership(MemberID, FirstName, LastName) TO Marketing;
"""

# COMMAND ----------

# MAGIC %md
# MAGIC ## D — Warehouse DDM (Dynamic Data Masking)
# MAGIC
# MAGIC 🔗 [dynamic-data-masking](https://learn.microsoft.com/en-us/fabric/data-warehouse/dynamic-data-masking)

# COMMAND ----------

sql = """
ALTER TABLE dbo.EmployeeData
ALTER COLUMN [email] ADD MASKED WITH (FUNCTION = 'email()');

ALTER TABLE dbo.EmployeeData
ALTER COLUMN [ssn]   ADD MASKED WITH (FUNCTION = 'partial(0,"XXX-XX-",4)');

GRANT UNMASK ON dbo.EmployeeData TO [auditor@contoso.com];
"""

# COMMAND ----------

# MAGIC %md
# MAGIC ## E — Semantic model RLS via DAX
# MAGIC
# MAGIC In Power BI Desktop → Modeling → Manage Roles, or via TMDL `role` block:
# MAGIC
# MAGIC ```dax
# MAGIC -- Static
# MAGIC [Region] = "West"
# MAGIC
# MAGIC -- Dynamic (USERPRINCIPALNAME-driven)
# MAGIC [Region] IN
# MAGIC   SELECTCOLUMNS(
# MAGIC     FILTER('UserRegionMap', 'UserRegionMap'[upn] = USERPRINCIPALNAME()),
# MAGIC     "r", 'UserRegionMap'[region]
# MAGIC   )
# MAGIC ```
# MAGIC
# MAGIC ⚠️ RLS only restricts **Viewers**. Admin/Member/Contributor bypass.

# COMMAND ----------

# MAGIC %md
# MAGIC ## F — Workspace identity token from notebook

# COMMAND ----------

storage_token = notebookutils.credentials.getToken("https://storage.azure.com/")
# Token represents the workspace identity when run unattended (pipeline/SP).

# COMMAND ----------

# MAGIC %md
# MAGIC ## G — Service principal via MSAL (full Fabric scope)
# MAGIC
# MAGIC Use this when notebookutils' scoped tokens are insufficient (e.g.,
# MAGIC admin APIs from a pipeline-triggered run).

# COMMAND ----------

from msal import ConfidentialClientApplication
client_id     = "<sp-app-id>"
tenant_id     = "<tenant-id>"
client_secret = notebookutils.credentials.getSecret("https://kv.vault.azure.net/", "sp-secret")

app = ConfidentialClientApplication(
    client_id,
    authority=f"{ep('login')}/{tenant_id}",
    client_credential=client_secret,
)
res = app.acquire_token_for_client(scopes=[f"{ep('fabric_audience')}/.default"])
fabric_full_scope_token = res["access_token"]

# COMMAND ----------

# MAGIC %md
# MAGIC ## H — Key Vault: get / put

# COMMAND ----------

api_key = notebookutils.credentials.getSecret("https://myvault.vault.azure.net/", "openai-key")
notebookutils.credentials.putSecret("https://myvault.vault.azure.net/", "demo-key", "value")

# COMMAND ----------

# MAGIC %md
# MAGIC ## I — Who am I?

# COMMAND ----------

ctx = notebookutils.runtime.context
print("workspace:", ctx.currentWorkspaceName, ctx.currentWorkspaceId)
# Inside Spark, the executing identity:
print(spark.sql("SELECT current_user() AS me").collect()[0]["me"])
