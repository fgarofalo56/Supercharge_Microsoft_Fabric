---
hero: assets/heroes/best-practices.svg
hero_alt: Preventing public data exposure in Microsoft Fabric — controls, limits and shared responsibility
type: best-practice
---
# Preventing Public Data Exposure in Microsoft Fabric

**Last Updated:** `2026-12-14` | **Version:** 1.0.0

**Verified on Microsoft Learn: 2026-12-14.**

> **The claim this page supports.** A tenant configured correctly, with classification, labels and policies in place, would have identified that a report's model held protected information before or when it was shared.
>
> **The claim it does not make.** It does not say the product would have stopped it. Identification is not blocking. Whether protected data is exposed depends on how the tenant is configured, how the data is designed and who operates the controls. That is shared responsibility, and this page says where each side of it sits.

!!! warning "Documentation, with limited live evidence"
    This page is documentation grounded in Microsoft Learn. Only a few steps were run against a Fabric tenant; the [Live evidence (2026-12-14)](../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14) table says which, and what they do not prove. Not executed: publishing to web, any tenant setting change, protection policies, endorsement and object-level security in a live model. The companion [walkthrough](../../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md) describes what was simulated locally and what was not.

---

## Why identification, and why it is not blocking

Microsoft Learn supports the headline claim like this. A Microsoft Purview DLP policy for Fabric and Power BI evaluates a semantic model whenever it is published, republished, refreshed on demand or refreshed on schedule. It checks the model against the sensitive info types and labels in the policy and can attach a policy tip, raise an alert and, if configured, restrict access ([DLP get started](https://learn.microsoft.com/purview/dlp-powerbi-get-started)).

That is identification at the moment of publish or refresh. It has conditions, and each one is a way the claim can fail to hold in a real tenant:

| Condition for the claim | What happens if it is not met |
|---|---|
| A DLP policy exists, covers the workspace, and uses a condition Fabric DLP supports | No evaluation. Advanced classifiers are not supported; a policy that uses one returns no results. |
| The model is Import mode and in a Fabric or Premium capacity workspace | Models using DirectQuery or live connection are not supported; DLP actions are supported only for Fabric or Premium capacity workspaces. Learn does not mention Direct Lake; in the demo tenant a person-owned Direct Lake model refreshed from the portal got no match after two hours, while an import-mode copy matched within seconds ([evidence](../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14)). |
| The publish or refresh is started by a user, and the model owner is a user | "DLP evaluation of the semantic model doesn't occur" if a service principal starts the event or owns the model. In the demo tenant, one refresh a user started through the REST API got no match and the same model refreshed from the portal did, so run detection tests with a portal refresh. |
| Someone reads the alert and acts | The policy tip and alert are notifications. Owners can report a false positive or override, and an override stops the policy checking that item. |
| The sensitive data matches a type the tenant defines | Unclassified data, and data outside the defined types and labels, is not identified. |

!!! danger "Identification is not blocking"
    None of the identification controls stops a report being published to the web. Learn does not list a sensitivity label, a tag or a DLP policy as a blocker of Publish to web. The controls that do stop it are listed in the [control matrix](#control-matrix) and are about who is allowed to publish and what kinds of model can be published.

```mermaid
flowchart LR
    A[Model authored] --> B[Publish or refresh]
    B --> C{DLP policy applies?}
    C -- yes, user identity --> D[Policy tip and alert<br/>identification]
    C -- service principal, DirectQuery,<br/>unsupported condition --> E[No evaluation]
    B --> F{Publish to web allowed<br/>for this user and model?}
    F -- no --> G[Blocked by tenant setting<br/>or unsupported model]
    F -- yes --> H[Public embed code<br/>no authentication]
    H --> I[Viewing not logged<br/>for auditing]
```

---

## Control matrix

Every control, typed as **blocks**, **alerts** or **describes**; the licence it needs; and where Learn says so.

- **blocks**: stops an action or access.
- **alerts**: notices and notifies, and may be configured to restrict, but does not guarantee prevention.
- **describes**: records or classifies; it changes nothing about what can be done.

| Control | Type | What it does | Licence needed | Learn |
|---|---|---|---|---|
| Publish to web tenant setting (off, or scoped to a security group) | **blocks** | Decides who can create embed codes | Fabric admin to change the setting; the report creator needs Pro or PPU to publish from a workspace | [Export and sharing settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web) |
| Tenant-level Private Link with public internet access blocked | **blocks** | Publish to web option greyed out; "isn't supported" when Private Link is enabled | Fabric admin | [Private links overview](https://learn.microsoft.com/fabric/security/security-private-links-overview) |
| Model uses row-level security | **blocks** | Publish to web not available; code status "Not supported" | n/a | [Publish to web](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web) |
| Shared and certified semantic models; DirectQuery and live connections | **blocks** | Not supported for Publish to web | n/a | [Publish to web limitations](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#considerations-and-limitations) |
| Embed-code review (Govern > Configurations > Embed codes) | **describes** (inventory); the admin can then delete a code | Lists codes with status; Delete disables the link | Fabric admin | [Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes) |
| Activity log events (`PublishToWebReport`, `UpdatedAdminFeatureSwitch`) | **describes** | Records creation and setting changes; **access is not logged**. Becomes an alert only if you build alerting on it. | Fabric admin | [Tenant administration](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service), [Content creator planning](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-security-content-creator-planning#create-and-publish-content) |
| Secure embed | **blocks** | Requires sign-in; enforces permissions and RLS | Pro or PPU per viewer, unless on F64 or higher or Premium | [Secure embed](https://learn.microsoft.com/power-bi/collaborate-share/service-embed-secure) |
| DLP for Fabric and Power BI | **alerts** (restrict access action limits user access to the item) | Policy tip, alert, optional restriction | Purview licensing; admin account needs E5-family licence | [DLP get started](https://learn.microsoft.com/purview/dlp-powerbi-get-started), [Configure DLP](https://learn.microsoft.com/fabric/governance/data-loss-prevention-configure) |
| Protection policies | **blocks** user access to a labeled item | Listed users keep access; all others blocked | Purview licensing for the label (Microsoft 365 E3 or E5 per Learn) | [Protection policies](https://learn.microsoft.com/fabric/governance/protection-policies-overview) |
| Sensitivity labels | **describes** (feeds DLP and protection policies; travels with supported exports) | Classifies items | Purview licensing | [Information protection](https://learn.microsoft.com/fabric/governance/information-protection) |
| Fabric tags | **describes** | Admin-defined metadata for workspaces and items | Fabric licence | [Tags overview](https://learn.microsoft.com/fabric/governance/tags-overview) |
| Endorsement (promote, certify, master data) | **describes** | Signals trust; says nothing about public-suitability | Fabric licence | [Endorsement](https://learn.microsoft.com/fabric/fundamentals/endorsement-promote-certify) |
| OneLake security roles | **blocks** user access to lakehouse data, down to rows and columns | Read access by role, with RLS and CLS | Fabric licence | [OneLake security](https://learn.microsoft.com/fabric/onelake/security/get-started-onelake-security) |
| Object-level security in a semantic model | **blocks** table and column access for workspace Viewers only | Hides tables and columns, and their metadata, from Viewers | Fabric licence | [Object-level security](https://learn.microsoft.com/fabric/security/service-admin-object-level-security) |
| Metadata scanning (scanner APIs) | **describes** | Tenant inventory of items, tables, columns, labels, tags | No special licence | [Metadata scanning overview](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview) |
| OneLake catalog Govern insights | **describes** | Label coverage, DLP-evaluated workspaces, recommended actions | Fabric licence | [Govern](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern) |

### Documented blockers of Publish to web

The matrix rows typed **blocks** for Publish to web are exactly these four, as documented:

1. The tenant setting is off, or scoped to a group the user is not in.
2. Tenant-level Private Link with public internet access blocked.
3. A model that uses row-level security.
4. Shared and certified semantic models (and a shared model in a different workspace from the report).

Microsoft Learn does not list a sensitivity label or a tag as a blocker. For the other unsupported configurations and the detail see [Public sharing exposure controls](../../features/public-sharing-exposure-controls.md#documented-blockers).

### Access is not logged

Learn, on Publish to web: "It doesn't require authentication and access isn't logged for auditing purposes." Creation and administration events are logged; viewing is not. Absence of evidence is not evidence of absence, which is why the controls above the line (prevent and identify) matter more than a review of logs afterwards. Detail: [No access log](../../features/public-sharing-exposure-controls.md#no-access-log).

---

## Licensing tiers

What works with a Fabric licence alone, and what needs Purview licensing. Source: [Get started with Fabric governance](https://learn.microsoft.com/fabric/governance/get-started-with-fabric-governance): "Purview-dependent capabilities—sensitivity labels, protection policies, and DLP—require extra Microsoft Purview licensing. Everything else works with your Fabric license."

| Tier | Capabilities | Learn |
|---|---|---|
| **Fabric licence alone** | Tenant settings (including Publish to web), domains, tags, endorsement, OneLake security, the OneLake catalog Govern tab, metadata scanning | [Get started with governance](https://learn.microsoft.com/fabric/governance/get-started-with-fabric-governance); metadata scanning: "requires no special license" ([overview](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview)) |
| **Needs Purview licensing** | Sensitivity labels, DLP for Fabric and Power BI, protection policies | [Information protection](https://learn.microsoft.com/fabric/governance/information-protection), [DLP configure](https://learn.microsoft.com/fabric/governance/data-loss-prevention-configure), [Protection policies](https://learn.microsoft.com/fabric/governance/protection-policies-overview) |

Notes:

- Which exact Microsoft 365 or Information Protection SKU applies is stated differently on different Learn pages; the specifics are in [Sensitivity labels, DLP and protection policies](../../features/sensitivity-labels-information-protection.md#licensing). Confirm with your licensing contact.
- Labeling Power BI items also needs a Pro or Premium Per User licence for the user.
- DLP evaluation consumes capacity and is billed under the Purview billing model.
- Government cloud availability of each capability is in the [availability table](../../features/sensitivity-labels-information-protection.md#government-cloud-availability); many cells are "not stated on Microsoft Learn".

---

## Failure modes and the control that addresses each

| Failure mode | Control that addresses it | Type | Residual gap |
|---|---|---|---|
| A report with protected data is published to the web | Tenant setting scoped to an approved group; Private Link where it fits the network design | blocks | An approved publisher can still publish a bad model |
| The model behind a public report holds more than the report shows | Summary-only model design; approval step; statistical review | process | Not a product feature; people do it |
| Protected data is in the model and nobody notices | DLP, labels, scanner-based sweep | alerts, describes | Only with user-started evaluation; only for supported conditions; someone must act |
| An old embed code stays live | Embed-code review on a schedule; delete codes | describes then manual action | Review is manual |
| A model is created or refreshed by automation | Run the DLP detection test with a user identity; accept that service-principal-owned models are outside DLP | none | DLP does not evaluate these |
| Someone asks "who viewed it?" | Nothing: viewing is not logged for auditing | none | Prevent; do not rely on logs |
| Internal users reach columns a report does not show | Object-level security (Viewers); OneLake security; workspace roles | blocks | See [Internal paths](#internal-paths) |
| Label coverage is patchy | Default and mandatory labeling; programmatic labeling; Govern insights | describes | Mandatory labeling is not enforced for some Fabric item types |

---

## Internal paths

The "hidden is not protected" problem is not limited to the public web. Inside the organization, the model can be reached by routes that bypass the report.

| Path | What Learn says | Column control |
|---|---|---|
| **Build permission** | Build permission lets users build content on the semantic model, export underlying data, use Analyze in Excel and use the XMLA endpoint. Users who already have Read permission also get Build. Users with at least the Contributor role in the workspace have Build on the models in it. ([Build permission](https://learn.microsoft.com/power-bi/connect-data/service-datasets-build-permissions)) | Object-level security |
| **Analyze in Excel** | Needs Build permission, or at least the Contributor role. RLS and OLS are supported and apply. ([Analyze in Excel](https://learn.microsoft.com/power-bi/collaborate-share/service-analyze-in-excel)) | Object-level security |
| **Export** | Export to Excel and .csv are tenant settings that admins can turn on or off for users; Fabric applies a sensitivity label to an exported Excel file. ([Export and sharing settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing)) Learn lists a label's export protection as covering Power BI items in supported export paths, not .csv or .txt. | Tenant setting; object-level security |
| **Copilot and data agents** | A Fabric data agent uses the requesting user's credentials and permissions; it respects Purview controls on the underlying items including DLP and access restrictions; configuring or sharing the agent does not grant access to its sources. ([Data agent](https://learn.microsoft.com/fabric/data-science/concept-data-agent)) The Copilot overview page used here does not describe how Copilot treats object-level security, so this page makes no claim about it. ([Copilot overview](https://learn.microsoft.com/fabric/fundamentals/copilot-fabric-overview)) | Permissions of the asking user |

**Object-level security is the column control inside a semantic model.** It secures specific tables or columns from report viewers; for a user without permission "it's as if the secured tables or columns don't exist." Its limit, from Learn: "OLS only applies to Viewers in a workspace. Workspace members assigned Admin, Member, or Contributor roles have Edit permission for the semantic model and, therefore, OLS doesn't apply to them." ([Object-level security](https://learn.microsoft.com/fabric/security/service-admin-object-level-security))

Two further consequences:

- A model with OLS returns **no table or column metadata** from the scanner API, so an estate sweep must report it as "schema unavailable", not as clean.
- OLS is not a way to make a model publishable to the web. The control that works for a public model is that it holds only cleared data.

### OneLake security: check the DefaultReader role

OneLake security controls data access in a lakehouse by role, with row-level and column-level security. Learn also states that every new lakehouse gets a default role:

> "lakehouse items have a DefaultReader role that lets users with the ReadAll permission see data in the lakehouse ... In an item with OneLake security enabled, ReadAll doesn't grant data access on its own. It grants access through the DefaultReader role."

Learn adds that you can modify or remove the default role, and that it applies to Viewers (Admin, Member and Contributor have access through Write). It also says that when several roles grant access to the same table, their row-level rules combine with OR, and column-level rules combine as a union (the SQL analytics endpoint is stricter).

Take-away, stated as guidance rather than as a Learn quotation: if you define a restricted role for a table and leave the default role in place, the people who hold ReadAll keep the access the default role grants them. Review, narrow or remove `DefaultReader` as part of any restricted-table design, and test access as a Viewer who holds ReadAll. Source: [OneLake security](https://learn.microsoft.com/fabric/onelake/security/get-started-onelake-security).

---

## What Fabric does not do for you

An honest list. Each item is grounded in a limit Learn states, or in what Learn does not state.

- **It does not decide what is public.** Whether a dataset may be released is a policy and legal decision made by people. No tenant setting makes it.
- **It does not classify your data automatically.** DLP identifies what the policy's sensitive info types and labels describe. Advanced classifiers are not supported in Fabric DLP.
- **It does not guarantee DLP evaluation.** No evaluation for service-principal-started events or service-principal-owned models, for DirectQuery or live-connection models, for non-Delta tables, or for workspaces outside Fabric or Premium capacities.
- **It does not stop an item owner overriding a DLP match.** The override means the policy no longer checks that item.
- **It does not make labels or tags block anything.** Learn does not list either as a Publish to web blocker.
- **It does not log who viewed a public report.** Access is not logged for auditing.
- **It does not remove copies.** Learn does not say a deleted embed code recalls content already retrieved by others, and the feature page notes reports can be discovered with a search engine.
- **It does not do disclosure avoidance.** Small-cell suppression and re-identification review are statistical work by qualified people. Suppression reduces risk; it does not remove it.
- **It does not review embed codes for you.** The review is a manual admin task on a schedule.
- **It does not make the Govern tab available everywhere.** Govern is not available when Private Link is activated.
- **It does not extend object-level security to Admin, Member or Contributor.**
- **It does not confuse Fabric tags with Azure resource tags.** They are separate mechanisms.
- **It does not claim any of this was executed in your tenant.** Test in your own tenant, with synthetic data, before relying on it.

---

## Related

- [Public sharing exposure controls](../../features/public-sharing-exposure-controls.md)
- [Sensitivity labels, DLP and protection policies](../../features/sensitivity-labels-information-protection.md)
- [Fabric tags](../../features/fabric-tags.md)
- [Public release approval and incident runbook](public-release-approval-and-incident-runbook.md)
- [OneLake security in context](onelake-defense-in-depth.md)
- [Data exfiltration prevention](data-exfiltration-prevention.md)
- [Walkthrough: Safe public sharing](../../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md)
