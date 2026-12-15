---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Public sharing exposure controls (Publish to web, embed codes, auditing)
type: feature
---
# 🌐 Public Sharing Exposure Controls

<div align="center" markdown>

**How Publish to Web exposes a whole semantic model, which settings limit it, and what you can and cannot audit**

![Category](https://img.shields.io/badge/Category-Governance_and_Security-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Documentation_only-blue?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-14` | **Version:** 1.0.0

**Verified on Microsoft Learn: 2026-12-14.** Every product statement on this page was read from the Microsoft Learn page linked beside it on that date. Where this page says Learn does not state something, it means the pages listed in [References](#references) do not say it.

!!! warning "Documentation, with limited live evidence"
    This page is documentation. No Fabric tenant setting was changed, no embed code was created and nothing was published to the web. A read-only estate sweep and a read-only what-if scoring did run; see [Live evidence (2026-12-14)](../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14). The companion walkthrough ([Safe public sharing](../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md)) carries its own statement of what ran.

---

## 🎯 Overview

Publish to web is the Power BI option that makes a report visible to anyone on the internet without authentication. The risk is not the report page. The risk is the model behind it.

Microsoft Learn states the mechanism plainly in the warning on the feature page:

> "When you use **Publish to web**, anyone on the Internet can view your published report or visual. Viewing requires no authentication. It includes viewing detail-level data that your reports aggregate. As a result, anyone can access the underlying data in your model even if your report does not display it."
>
> Source: [Publish to web from Power BI](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web)

Two consequences follow, and the rest of this page is built on them:

1. A hidden column, a hidden table or a visual that only shows a total is a presentation choice, not a protection. The safe design is a model that physically contains only data cleared for the public.
2. Prevention matters more than detection here, because (see [No access log](#no-access-log)) Learn states that access to a Publish to web report is not logged for auditing.

For how this page fits the wider control set (labels, DLP, protection policies, OneLake security) and what each control does and does not do, read [Preventing public data exposure](../best-practices/security/preventing-public-data-exposure.md). For the approval checklist and the incident runbook, read [Public release approval and incident runbook](../best-practices/security/public-release-approval-and-incident-runbook.md).

---

## 🔓 The Publish to web tenant setting

The setting lives under **Export and sharing settings**. Learn gives the path as **OneLake catalog > Govern > Configurations > Tenant settings**. Only admins can allow the creation of new embed codes.

| Scope chosen | Publish to web in the report menu | Manage embed codes (workspace settings) | Admin portal embed-code status | Existing published reports |
|---|---|---|---|---|
| **Enabled for the entire organization** | Visible to all | Enabled for all | Active, Not supported or Blocked | All enabled |
| **Disabled for the entire organization** | Not visible | Enabled for all | Shows **Disabled** | All disabled |
| **Specific security groups** | Visible only to authorized users or groups | Get codes enabled for all; **Delete** only for authorized users or groups | Active, Not supported or Blocked; **Infringed** for a user who is no longer authorized | Reports continue to render for all |

Source: [Export and sharing settings: Publish to web](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web).

Three details that surprise people:

- **Choose how embed codes work** has an **Allow only existing embed codes** option. Learn describes it this way: "users can create embed codes, but they have to contact the admin to allow them to do so".
- **Specific security groups** limits who sees the option. The Learn table states that existing reports "continue to render for all", and that the status of a code whose owner is no longer authorized shows **Infringed**. Learn does not say more than that, so do not rely on narrowing the scope to take existing codes down. Delete the codes you do not want live.
- **Disabling the setting does not delete embed codes.** Learn: "If you disable *Publish to web*, the existing embed codes aren't deleted. When you re-enable *Publish to web*, the existing embed codes become active again." ([Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes)).

Learn's planning guidance recommends enabling the setting "for a very limited set of users" and, for a higher level of control, enforcing access through a well-managed security group dedicated to public publishing rather than adding other groups to the setting ([Tenant administration](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service), [Content creator security planning](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-security-content-creator-planning#create-and-publish-content)). The same planning page states the feature is disabled by default.

### Documented blockers

These are the main cases in which Learn says Publish to web is not available or not supported. The [full list](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#considerations-and-limitations) also covers report features such as report-level measures, R and Python visuals, and paginated reports. Those are feature limits, not data protection controls, so do not rely on them as one.

| Blocker | What Learn says | Source |
|---|---|---|
| Tenant setting off, or scoped to a group the user is not in | Users outside the scope do not see the option; existing codes show **Disabled** or **Infringed** | [Export and sharing settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web) |
| Tenant-level Private Link with public internet access blocked | The Publish to web option is grayed out for the tenant. The Private Link article adds: "Publish to Web isn't supported when the tenant setting Azure Private Link is enabled in Fabric." | [Publish to web limitations](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#considerations-and-limitations), [Private links overview](https://learn.microsoft.com/fabric/security/security-private-links-overview) |
| A semantic model that uses row-level security | Not available for reports relying on RLS; the embed code status shows **Not supported** | [Publish to web](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web) |
| Shared and certified semantic models, and a shared model stored in a different workspace from the report | Not supported | [Publish to web limitations](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#considerations-and-limitations) |
| DirectQuery, live connection, composite models on Power BI semantic models, reports shared with you, workspaces where you are not an edit member | Not supported | same |

!!! note "Sensitivity labels and tags are not on the list"
    Microsoft Learn does not list a sensitivity label or a tag as a blocker of Publish to web. Do not assume that labeling a model, or tagging a workspace as restricted, stops someone who is allowed to create embed codes. Labels and tags describe the content. See the [control matrix](../best-practices/security/preventing-public-data-exposure.md#control-matrix).

!!! info "Private Link on a demo tenant"
    If your tenant has tenant-level Private Link with public access blocked, an assessment of the Publish to web setting can report it as unavailable. That is a valid finding, not an error. Note also that Learn states the OneLake catalog **Govern** section "isn't available when Private Link is activated"; its own guidance is to use the admin portal while Govern is unavailable ([Govern](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern)).

---

## 🔎 Embed-code review

Learn: "Only admins can allow the creation of new publish-to-web embed codes. Go to Embed codes in the admin portal to review and manage public embed codes. If any of the codes contain private or confidential content remove them. Review embed codes regularly to make sure no confidential information is live on the web."

Where to look: **OneLake catalog > Govern > Configurations > Embed codes** ([Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes)).

What an admin can do there:

| Action | Effect, as documented |
|---|---|
| Delete embed codes | Select the codes and choose **Delete**. On the workspace **Manage embed codes** page Learn states "Deleting it disables any links to that report or visual." |
| Disable the feature | Existing codes are not deleted and become active again if you re-enable ([Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes)). |
| Change ownership | Embed codes are linked to the publisher; if the publisher loses access to the workspace the embedded report stops working. Admins can reassign ownership. |

Embed code statuses: **Active**, **Blocked** (content violates the Power BI Terms of Service; Microsoft blocked it), **Not supported** (for example the model uses RLS) and **Infringed** (the code is outside the tenant policy, for example the user is no longer allowed to create codes) ([Publish to web](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#understanding-the-embed-code-status-column)).

Learn's six-step process for governing embed codes is: review, decide, update, document, manage, audit ([Tenant administration, Govern embed codes](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-embed-codes)). It also reviews the underlying semantic models: "Verify that underlying semantic models don't contain confidential or proprietary information."

!!! warning "Do not treat an intranet page as a safe place for a public embed"
    Learn: "reports published via *Publish to web*, regardless of where you embed them, can be discovered with a search engine." For internal audiences use the secure embed option below.

Embed codes are an inventory of what is published. They do not tell you what is inside each model. To score the models behind them you need the model schemas; the scanner (metadata scanning) APIs return table and column names, with the limits listed under [Metadata scanning limits](#metadata-scanning-limits).

---

## 📜 Audit: what is logged and what is not

### What is logged

Learn identifies these activities for auditing embed codes ([Tenant administration, step 6](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service)) and the operation list:

| Event | Activity name | Source |
|---|---|---|
| A new embed code is created | `PublishToWebReport` ("Published Power BI report to web") | [Operation list](https://learn.microsoft.com/fabric/admin/operation-list) |
| The Publish to web tenant setting changed | `UpdatedAdminFeatureSwitch`, item name `PublishToWeb` | [Tenant administration](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service) |
| An embed code is deleted | `DeleteEmbedCode` | [Operation list](https://learn.microsoft.com/fabric/admin/operation-list) |
| Embed-code ownership is changed | `UpdateEmbedCodeOwner` | [Operation list](https://learn.microsoft.com/fabric/admin/operation-list) |
| An admin lists Publish to web items | `GetPublishToWebArtifactsAsAdmin` | [Operation list](https://learn.microsoft.com/fabric/admin/operation-list) |

These are creation and administration events. They tell you who created a code and when. They are available through the activity log and the Purview audit log; see [Track user activities](https://learn.microsoft.com/fabric/admin/track-user-activities).

### No access log

Learn states, on the content-creator security planning page:

> "Publish to web is a feature that provides access to Power BI reports to anyone on the internet. It doesn't require authentication and access isn't logged for auditing purposes."
>
> Source: [Content creator security planning, Publish to web](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-security-content-creator-planning#create-and-publish-content)

Read that carefully, and do not over-read it:

- The creation and administration events in the table above are logged. **Viewing** of the public report is the thing Learn says is not logged for auditing.
- So the absence of a viewing record is not evidence that nobody viewed the report. Absence of evidence is not evidence of absence.
- This page does not claim to know what other telemetry Microsoft may hold. It claims only what the Learn page says: access is not logged for auditing purposes.
- This is the reason prevention (what can be published, and what the model contains) matters more than detection for this feature. An assessment after an exposure cannot rely on an access log to bound who saw the data. The [runbook](../best-practices/security/public-release-approval-and-incident-runbook.md) is written with that limit in mind.

### Usage metrics are not an access log

The workspace usage metrics report is built from activity data and client telemetry for reports in the Power BI service, and Learn lists its own limitations ([Monitor usage metrics](https://learn.microsoft.com/power-bi/collaborate-share/service-modern-usage-metrics)). This page does not rely on usage metrics as evidence of who viewed a Publish to web report, because the pages fetched do not say they cover anonymous Publish to web views.

---

## 🔒 The alternative: secure embed

For an internal portal or website, Learn directs you to **Embed** (**File > Embed report > Website or portal**) or **Embed in SharePoint Online**. These "ensure that all permissions and data security are enforced when your users view your internal data." Report access "requires authentication", and RLS and Analysis Services object-level security apply. Each viewer needs a Pro or PPU licence unless both the report and its model are on Fabric F64 or higher or Premium capacity ([Embed a report in a secure portal or website](https://learn.microsoft.com/power-bi/collaborate-share/service-embed-secure)).

---

## 🧱 Design the public model: summary-only

If the content is meant for the public, the control that works is the one the mechanism section implies: publish a model that holds only cleared data.

| Design choice | Why |
|---|---|
| Build a **separate** semantic model for public use, from an aggregate table | The whole model is queryable by anyone with the link, so the model itself must be safe. |
| Keep person-level and detail tables out of the model, not hidden inside it | Hidden is not protected. The detail table must not exist in the public model. |
| Do not rely on row-level security | Publish to web is not supported for a model that uses RLS, so RLS is not an available control for a public model. |
| Use Import mode | DirectQuery and live connections are not supported for Publish to web. |
| Keep refreshes few and at off hours | The data is cached for one hour and each element is cached independently; a mix of old and new values can show. Learn does not recommend Publish to web for data that needs frequent refresh. |
| Use a dedicated, clearly named workspace and a dedicated publisher group | See [Safe publishing path](#safe-publishing-path). |

---

## ✅ Safe publishing path

Publishing to the public on purpose is a legitimate use. Learn describes the intended use as "primarily for data journalism or reports containing public data that can be viewed by an anonymous audience." The path below turns that into a repeatable process. It is a recommended practice assembled from the Learn guidance cited on this page; it is not a Fabric feature.

1. **A dedicated, clearly named public workspace.** Only data products intended for the public live there. Name it so nobody mistakes it for an internal workspace. Learn's planning guidance supports a dedicated security group for the people allowed to publish publicly.
2. **An aggregate-only data product.** Build the public model from an aggregate table. Detail-level and person-level tables are not loaded into it.
3. **An approval step.** A named approver (data owner and the privacy office, as your agency defines them) signs off on the model and the embed code before creation. A checklist is in the [runbook page](../best-practices/security/public-release-approval-and-incident-runbook.md#public-release-approval-checklist).
4. **Create the embed code through the approved publisher group only**, and record the report, model, approver and date.
5. **Review on a schedule.** Re-review embed codes and the models behind them regularly, as Learn's process describes.

!!! danger "Small-cell suppression reduces re-identification risk. It does not remove it."
    Suppressing small counts in an aggregate table lowers the chance that a person can be picked out. It does not eliminate the risk: combinations of published tables, other public data and differences between releases can still allow re-identification. Disclosure avoidance is a **statistical review** by people qualified to do it, not a product feature of Fabric or Power BI. Treat the suppression threshold as an input to that review, not as its result.

---

## 🧰 Pre-publish checklist

- [ ] The report and its model are intended for the public and an approver has said so in writing.
- [ ] The model contains only aggregate data cleared for release. No person-level key, no detail table, no hidden table or column holding restricted data.
- [ ] The model does not rely on RLS for protection (it cannot be published to web if it uses RLS).
- [ ] The statistical disclosure review has been done for the aggregate tables (suppression threshold decided by the reviewers).
- [ ] The model has been scanned for sensitive column names and detail-grain tables (this repo's demo scanner can do this offline; see the walkthrough).
- [ ] If DLP for Fabric and Power BI is deployed, the model was refreshed or republished by a **user identity** and the policy evaluation shows no unexpected match. DLP does not evaluate a model when a service principal starts the publish or refresh or owns the model ([DLP get started](https://learn.microsoft.com/purview/dlp-powerbi-get-started)).
- [ ] The creator is in the approved public-publisher group, and the workspace is the dedicated public workspace.
- [ ] The embed code, report, model, approver and review date are recorded.
- [ ] Someone knows how to take the code down ([runbook](../best-practices/security/public-release-approval-and-incident-runbook.md#incident-runbook)).

---

## 🧪 Metadata scanning limits

The scanner (metadata scanning) APIs return names, owner, sensitivity label, tags and endorsement for items, and for semantic models some internal objects such as table and column names, measures and expressions. They require no special licence ([Metadata scanning overview](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview)). Limits that matter when you sweep for risky models ([Run metadata scanning](https://learn.microsoft.com/fabric/governance/metadata-scanning-run)):

- Semantic models that have not been refreshed or republished are returned without table and column names.
- DirectQuery-only models return table and column metadata only if some action has been taken on the model.
- Real-time datasets, models with **object-level security**, live-connection models and Excel full-fidelity datasets are not supported for this metadata; the response carries a `schemaRetrievalError`. A sweep must report these as "schema unavailable", never as clean. As an illustration, in a read-only what-if over the live models behind 37 demo reports, 26 came back "schema unavailable" because the API returned no column metadata (see [Live evidence](../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14)).
- Models larger than 1 GB in shared (non-Premium) workspaces return no such metadata.
- The scan needs a Fabric administrator, or a service principal allowed to use the admin APIs.

---

## ⚠️ What this page does not claim

- That a sensitivity label, tag, DLP policy or protection policy stops Publish to web. Learn does not say so.
- That DLP "restrict access" closes an existing anonymous embed code. Learn describes restrict access as limiting access to the item for users; it does not state what happens to an existing embed code, and this page does not assume.
- That copies already fetched by a third party can be recalled. Learn does not address them.
- That anything beyond the [live evidence](../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14) was executed in Fabric.

---

<a id="references"></a>
## 📚 References

| Topic | Microsoft Learn |
|---|---|
| Publish to web (warning, limitations, statuses) | <https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web> |
| Publish to web tenant setting | <https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web> |
| Manage embed codes | <https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes> |
| Embed-code review and audit steps | <https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service> |
| Publish to web: access not logged; dedicated public publisher group | <https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-security-content-creator-planning#create-and-publish-content> |
| Operation list (audit event names) | <https://learn.microsoft.com/fabric/admin/operation-list> |
| Track user activities | <https://learn.microsoft.com/fabric/admin/track-user-activities> |
| Secure embed | <https://learn.microsoft.com/power-bi/collaborate-share/service-embed-secure> |
| Private links and Publish to web | <https://learn.microsoft.com/fabric/security/security-private-links-overview> |
| OneLake catalog Govern | <https://learn.microsoft.com/fabric/governance/onelake-catalog-govern> |
| Metadata scanning | <https://learn.microsoft.com/fabric/governance/metadata-scanning-overview>, <https://learn.microsoft.com/fabric/governance/metadata-scanning-run> |
| DLP for Fabric and Power BI | <https://learn.microsoft.com/purview/dlp-powerbi-get-started> |

---

## 🔗 Related Documents

- [Preventing public data exposure](../best-practices/security/preventing-public-data-exposure.md): control matrix, licensing tiers, internal paths, what Fabric does not do for you
- [Public release approval and incident runbook](../best-practices/security/public-release-approval-and-incident-runbook.md)
- [Sensitivity labels and information protection](sensitivity-labels-information-protection.md): labels, DLP, protection policies, government cloud availability
- [Fabric tags](fabric-tags.md)
- [Tenant settings reference](tenant-settings-reference.md)
- [OneLake security in context](../best-practices/security/onelake-defense-in-depth.md)
- [Walkthrough: Safe public sharing](../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md)
