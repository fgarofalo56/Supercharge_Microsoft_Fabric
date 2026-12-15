---
hero: assets/heroes/best-practices.svg
hero_alt: Public release approval checklist and incident runbook for Publish to web
type: best-practice
---
# Public Release Approval and Incident Runbook

**Last Updated:** `2026-12-14` | **Version:** 1.0.0

**Verified on Microsoft Learn: 2026-12-14.**

A template an agency privacy office can adapt. It has two parts: an approval checklist to use **before** anything is published to the public web, and an incident runbook to use if something protected may have been exposed.

!!! warning "Not legal advice, and a template that was not exercised in Fabric"
    This page does not give legal advice and does not state any statutory deadline or notification requirement. Notification duties, timelines and the definition of a reportable incident come from your agency's own breach and incident-response policy and from your counsel. Where this page says "per your policy", it means exactly that. This page is a template and was not itself run. The governance steps it refers to ran only as recorded in [Live evidence (2026-12-14)](../../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14); no incident or approval procedure was exercised in Fabric.

How to adopt it: copy the checklist and runbook into your agency's control documents, replace the bracketed role names with your own, and have your privacy office, security office and counsel review the result. Roles named here are placeholders: **Data owner**, **Approver**, **Privacy office**, **Security office**, **Fabric administrator**, **Counsel**.

---

## Public release approval checklist

Use one copy per public release. Keep the completed copy as the record. Background and the Learn sources are on [Public sharing exposure controls](../../features/public-sharing-exposure-controls.md).

### A. Decision

| # | Check | Owner | Done |
|---|---|---|---|
| A1 | The release is intended for the public, and the purpose is written down | Data owner | [ ] |
| A2 | The Approver (named, not a team) has approved the release in writing | Approver | [ ] |
| A3 | The Privacy office has reviewed the release | Privacy office | [ ] |
| A4 | Counsel has been consulted where your policy requires it | Counsel | [ ] |

### B. The data product

| # | Check | Owner | Done |
|---|---|---|---|
| B1 | The public semantic model is a separate model built from an aggregate table | Data owner | [ ] |
| B2 | No person-level or detail-level table is in the model, hidden or visible. Hidden is not protected: Learn states anyone can access the underlying data in the model even if the report does not display it | Data owner | [ ] |
| B3 | The model does not rely on row-level security for protection (a model using RLS cannot be published to the web) | Data owner | [ ] |
| B4 | A statistical disclosure review has been done for the aggregate tables by people qualified to do it. Small-cell suppression reduces re-identification risk and does not remove it | Privacy office | [ ] |
| B5 | The model has been scanned for sensitive column names and detail-grain tables, and findings are resolved or explained | Data owner | [ ] |
| B6 | If DLP for Fabric and Power BI is deployed, the model was published and refreshed by a user identity and the evaluation result was reviewed. DLP does not evaluate a model started or owned by a service principal | Security office | [ ] |
| B7 | The model's sensitivity label (if used) matches its public status | Data owner | [ ] |

### C. Where it is published

| # | Check | Owner | Done |
|---|---|---|---|
| C1 | The report lives in the dedicated, clearly named public workspace | Fabric administrator | [ ] |
| C2 | The creator is a member of the approved public-publisher security group | Fabric administrator | [ ] |
| C3 | The Publish to web tenant setting is scoped to that group and not broader | Fabric administrator | [ ] |
| C4 | A refresh schedule is decided; Learn notes data is cached for one hour and does not recommend Publish to web for data that needs frequent refresh | Data owner | [ ] |

### D. After publishing

| # | Check | Owner | Done |
|---|---|---|---|
| D1 | The embed code, report, model, Approver and date are recorded in the release record | Data owner | [ ] |
| D2 | A review date is set. Embed codes and the models behind them are re-reviewed on that schedule | Fabric administrator | [ ] |
| D3 | The takedown contact and procedure (below) are named in the release record | Security office | [ ] |
| D4 | Your agency's records and disclosure obligations for a public release are met, as your policy defines | Privacy office | [ ] |

---

## Incident runbook

Use this when a public report, an embed code or a model behind one may have exposed data that was not cleared for release. Order matters: take it down early, assess without relying on access logs, then notify through your own policy.

!!! info "Learn limits that shape every step"
    - Learn states that Publish to web access "isn't logged for auditing purposes". You can establish when a code was created and by whom, but not who viewed it.
    - Deleting an embed code "disables any links to that report or visual." Learn does not say that content already retrieved or copied by others is recalled.
    - Learn states reports published to the web can be discovered with a search engine.

### 1. Find

| Step | How | Source |
|---|---|---|
| Inventory embed codes across the tenant | **OneLake catalog > Govern > Configurations > Embed codes** (admin). If Govern is unavailable, for example because Private Link is activated, use the admin portal | [Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes), [Govern](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern) |
| Find who created codes and when | Activity log: `PublishToWebReport` (code created), `DeleteEmbedCode`, `UpdateEmbedCodeOwner`; `UpdatedAdminFeatureSwitch` with item `PublishToWeb` for the tenant setting | [Operation list](https://learn.microsoft.com/fabric/admin/operation-list), [Tenant administration](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service) |
| Find what the models behind the codes contain | Metadata scanning (scanner) APIs return table and column names. Models never refreshed return none; models with object-level security return none and must be treated as "schema unavailable", not clean | [Run metadata scanning](https://learn.microsoft.com/fabric/governance/metadata-scanning-run) |
| Find copies in public search | Search for the report's public title and content using the public search tools your agency uses; Learn states published reports can be discovered by search engines | [Tenant administration](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service) |
| Record the time of discovery | Write the date and time down now | n/a |

### 2. Take down

| Step | How | Source |
|---|---|---|
| Delete the embed code | In **Embed codes** select the code and **Delete**, or the owner uses **Manage embed codes** in the workspace settings. Deleting disables any links to that report | [Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes), [Publish to web](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#manage-embed-codes) |
| Consider turning the tenant setting off | Disabling does not delete existing codes, and re-enabling makes them active again. The Learn table shows existing published reports as disabled when the setting is disabled for the entire organization, and as continuing to render when scoped to specific groups. Prefer deleting the specific codes | [Export and sharing settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web) |
| Preserve evidence | Before changing anything else, record the embed code, report, model, workspace, owner and the activity-log entries. Do not delete the workspace or model yet | n/a |
| Stop refresh of the model if it keeps feeding the report | Disable the schedule for the model so the public data does not change while you assess | [Publish to web](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web) |
| Report public content you do not control | Learn describes a **Flag** in the Share dialog of a Publish to web report that sends a concern to Microsoft, evaluated under the Power BI Terms of Service | [Publish to web](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web#report-a-concern-with-publish-to-web-content) |

Confirm take-down by opening the public link in a private browsing window. Record the result.

### 3. Assess

| Question | How to answer it |
|---|---|
| What was in the model? | The whole model was queryable by anyone with the link, hidden columns included, not only what the report showed. List every table and column, using the scanner results and the model itself |
| For how long was it public? | From the `PublishToWebReport` time to the delete time. Refreshes during that window may have changed the content: record them |
| Who viewed it? | Learn states access is not logged for auditing. Do not use the absence of a record as evidence nobody viewed. State this limit in the assessment |
| Which individuals' data was in it? | Work with the Data owner and Privacy office from the model and its source. The aggregate public model should not contain person-level data; if it did, treat the whole table as exposed |
| Was it a configuration failure? | Review tenant-setting scope, who held publishing rights, whether DLP was in place, whether the model was refreshed by a service principal (outside DLP evaluation), and whether the approval checklist was used |

### 4. Notify

Notification is decided by your agency's policy and counsel, not by this page.

1. Report the incident to the Security office and Privacy office immediately, using your incident-response procedure.
2. Counsel and the Privacy office determine whether the event is a reportable breach under your agency's policy and applicable law, who must be notified, and by when. This page states no deadlines.
3. Give them the assessment above, including the limit that viewing cannot be established from logs.
4. Record every decision and the person who made it.

### 5. Prevent

| Gap found | Fix | Where documented |
|---|---|---|
| Too many people could publish | Scope the tenant setting to a small, well-managed security group | [Export and sharing settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web) |
| Embed codes not reviewed | Put the review on a calendar; use the scanner APIs to score the models behind each code | [Tenant administration](https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service) |
| Model held detail data | Rebuild as a summary-only model in the dedicated public workspace | [Public sharing exposure controls](../../features/public-sharing-exposure-controls.md#design-the-public-model-summary-only) |
| No identification in place | Deploy labels and a DLP policy; test with a user-owned model | [Sensitivity labels, DLP and protection policies](../../features/sensitivity-labels-information-protection.md) |
| Controls assumed to block | Re-read the [control matrix](preventing-public-data-exposure.md#control-matrix): labels, tags and DLP identify, they do not block Publish to web | [Preventing public data exposure](preventing-public-data-exposure.md) |
| No approval step | Adopt the checklist above | this page |

---

## Related

- [Preventing public data exposure](preventing-public-data-exposure.md)
- [Public sharing exposure controls](../../features/public-sharing-exposure-controls.md)
- [Audit trail immutability](audit-trail-immutability.md)
- [Walkthrough: Safe public sharing](../../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md)
