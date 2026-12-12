---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — User Data Functions — Serverless Python Functions in Fabric
type: feature
---
# ⚡ User Data Functions — Serverless Python Functions in Fabric

<div align="center" markdown>

**Write Business Logic Once; Call It from Pipelines, Notebooks, Activator, Power BI and REST**

![Category](https://img.shields.io/badge/Category-Application_Development-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA_(some_features_Preview)-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

## 🏷️ Availability (as of 2026-12-04)

The **Status** badge above is this page's authoring status, not product availability.

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| User data functions (core: Python functions, REST endpoint, Fabric data connections) | **GA** | [What are Fabric user data functions?](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-overview) | 2026-12-04 | Python 3.11.9 runtime with PyPI libraries. Matrix-recorded limits (not re-fetched this pass): owner-only edit, 2-minute publish cooldown, 4 MB payload, 240 s timeout, unavailable in some regions, not in GCC High, no service principal or workspace identity through UDF-managed connections |
| Scheduled user data functions | **Public preview** | [Schedule functions](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/schedule-functions) | 2026-12-04 | Stage from the release tracker; article not re-fetched in this pass |
| Warehouse integration (call a UDF from T-SQL) | **Public preview** | [User data functions in Warehouse](https://learn.microsoft.com/fabric/data-warehouse/fabric-user-data-functions) | 2026-12-04 | Listed under features currently in preview |
| Publishing business events from a function | **GA** (stage inferred) | [Write functions that publish business events](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/write-functions-business-events) | 2026-12-04 | The overview lists business events as a connection without a stage label; confirm in the business events overview before relying on it |

Commercial documentation does not establish GCC or FedRAMP availability; the limits record that user data functions are not available in GCC High.

> 🧪 **Hands-on walkthroughs:** [Apps and write-back](../tutorials/capability-refresh/data-movement/08-apps-writeback/README.md) and [Extensibility and user data functions](../tutorials/capability-refresh/operations/07-extensibility-and-udf/README.md)

> **Correction note.** An earlier revision described C# functions, cron and Eventstream triggers, an `@app.route` / `@app.schedule` / input and output binding model, API-key auth levels and Workspace Identity as a default identity. None of these appear in the official documentation, so they were removed. The documented model is below.

---

## 🎯 Overview

User data functions provide a serverless environment to host reusable Python functions in Fabric. Each function can be invoked from data pipelines, notebooks, Activator rules, Power BI translytical task flows and any external client through its own REST endpoint (Microsoft Entra authentication). Develop in the Fabric portal or the VS Code extension; test, then publish.

## ✅ Prerequisites and Permissions

- A Fabric workspace on capacity, plus permission to create a user data functions item.
- Data connections for any source the function reads or writes (SQL database, warehouse, lakehouse, mirrored database, variable library, Cosmos DB in Fabric, business events). Only the item owner can edit the item.
- For external callers, a Microsoft Entra token for the REST endpoint ([tutorial](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/tutorial-invoke-from-python-app)).

## ⚙️ How It Works

```mermaid
flowchart LR
    P[Pipelines / Notebooks / Activator / Power BI task flows] --> F[User data function<br/>Python 3.11.9]
    X[External apps via REST + Entra ID] --> F
    F --> SQL[(SQL database / Warehouse)]
    F --> LH[Lakehouse files]
    F --> MIR[Mirrored DBs - read-only]
    F --> CDB[Cosmos DB in Fabric]
    F --> BE[Business events]
```

Connections: SQL databases and warehouses read and write; lakehouses read and write files with read-only access to SQL analytics endpoints; mirrored databases read-only. Generic connections can use the item owner's identity to obtain an Entra token for a chosen audience (for example Azure Key Vault or Azure Cosmos DB).

## 🛠️ Configuration Steps and Code

Programming model (from the official samples): create `fn.UserDataFunctions()`, bind connections with `@udf.connection`, and expose methods with `@udf.function()`.

```python
import fabric.functions as fn

udf = fn.UserDataFunctions()

@udf.connection(argName="sqlDB", alias="<REPLACE_WITH_CONNECTION_ALIAS>")
@udf.function()
def write_one_to_sql_db(sqlDB: fn.FabricSqlConnection, productDescription: str, productModelId: int) -> str:
    if len(productDescription) > 200:
        raise fn.UserThrownError("Descriptions have a 200 character limit.", {"Description:": productDescription})

    connection = sqlDB.connect()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO [SalesLT].[ProductDescription] (Description) OUTPUT INSERTED.ProductDescriptionID VALUES (?)",
        productDescription,
    )
    results = cursor.fetchall()
    cursor.execute(
        "INSERT INTO [SalesLT].[ProductModelProductDescription] (ProductModelID, ProductDescriptionID, Culture) VALUES (?, ?, ?)",
        (productModelId, results[0][0], "en"),
    )
    connection.commit()
    cursor.close()
    connection.close()
    return "Product description was added"
```

Adapted from the [translytical task flow tutorial](https://learn.microsoft.com/power-bi/create-reports/translytical-task-flow-tutorial#create-a-user-data-function).

Publishing a business event (from the [business events article](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/write-functions-business-events#publish-one-business-event)):

```python
import fabric.functions as fn

udf = fn.UserDataFunctions()

@udf.connection(argName="businessEventsClient", alias="<Event schema set alias>")
@udf.function()
def publishOrderStatus(businessEventsClient: fn.FabricBusinessEventsClient, orderId: str, status: str) -> str:
    businessEventsClient.PublishEvent(
        type="order.status_changed",
        event_data={"orderId": orderId, "status": status},
        data_version="V1",
    )
    return f"Published status change for order {orderId}."
```

Portal steps: create a user data functions item, write or paste functions, add connections (give each an alias), **Test**, then **Publish** (allow the publish cooldown). To call from a pipeline use the functions activity; from a notebook use the notebook utilities; from Power BI use a translytical task flow. To schedule a function (Preview) follow the schedule article.

## 🎰 Casino and 🏛️ Federal Scenarios

- **Casino:** a floor-operations report calls a function that validates and writes a player-comment or promotion adjustment to a SQL database in Fabric through a translytical task flow (see [Translytical Task Flows](translytical-task-flows.md)). Keep validation in the function so the UI cannot bypass it.
- **Federal:** an agency form posts to the function REST endpoint with an Entra token; the function writes a reviewed record to a warehouse. Treat all sample data as synthetic.

## ⚠️ Limitations

- Python only in the documented model; no cron or Eventstream triggers are documented (use pipelines, Activator rules or the scheduling preview).
- Owner-only editing, publish cooldown, payload and timeout limits listed in the availability table.
- Connections made through UDF-managed connections do not support service principal or workspace identity; use the documented generic connection with the owner identity where appropriate.
- Not available in GCC High.

## 💰 Cost Considerations

User data function execution consumes Fabric capacity. Review the [overview](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-overview) and Fabric capacity metrics for current metering before high-volume use; this page does not state per-call prices.

## 🔗 Related Documents

- [Translytical Task Flows](translytical-task-flows.md) -- write-back from Power BI
- [Fabric Apps](fabric-apps.md) -- app backends with their own functions
- [Cosmos DB in Fabric](cosmos-db-in-fabric.md) -- container access from functions
- [Fabric SQL Database](fabric-sql-database.md) -- common write target
- [API for GraphQL](api-for-graphql.md) -- alternative API surface
- [Data Factory Pipeline Orchestration](data-factory-pipeline-orchestration.md) -- functions activity in pipelines

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
