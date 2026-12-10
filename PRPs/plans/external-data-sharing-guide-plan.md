# Plan: External Data Sharing — Identity, Acceptance, and Operational Continuity

## Context

The operator handed off a brief (`temp/external-data-sharing-guide/brief.md`, local only) asking for a source-grounded guide that answers: *"Should an organization use a shared mailbox, security group, shared user/service account, or service principal for external data-share acceptance and lifecycle management?"* It also asks for corrections to two existing pages, which currently make claims that are wrong or unsupported:

- `docs/best-practices/data-sharing-federation.md`
  - says cross-tenant sharing is "Future support planned";
  - shows a fictional `POST …/items/{id}/shares` API with `targetWorkspace` and Read/ReadAll/**Write** permissions, and offers "Write back to shared tables";
  - lists "Cross-tenant shortcuts: cannot create shortcuts across tenants" as a limitation;
  - tells readers to "use Data Sharing" to get RLS on consumers;
  - says "Shared data inherits source sensitivity label".
- `docs/best-practices/identity-rbac-patterns.md` has no external-sharing guidance. Its identity selection guide treats workspace identity, managed identity and service principal as tidy alternatives, with no cross-tenant caveat.

The intended outcome is one new guide plus corrected existing pages. It is docs only: no live tenant changes, and no Pages deploy, which needs separate approval.

## Verified sources (read in full on 2026-12-10, not from search snippets)

| Source | Page date | Key facts used |
|---|---|---|
| external-data-sharing-overview | 2026-11-24 | In-place, read-only shortcut in the consumer tenant. Provider items: lakehouse, warehouse, KQL/SQL/mirrored DB. Consumer: **lakehouse only**. Read + Reshare to create. Links don't work in the same tenant. Not related to Power BI B2B semantic-model sharing. The share grants read to **any user in the recipient's home tenant**. Provider governance (labels, DLP, export encryption) is **not** enforced in the consumer. Data can cross geographies. Nested shortcuts don't resolve. |
| external-data-sharing-enable | 2026-11-24 | Fabric administrator enables **External data sharing** (provider) and **Users can accept external data shares** (consumer), scoped to specified users |
| external-data-sharing-accept | 2026-11-24 | 90 days to accept. Needs **write** on the destination lakehouse. Portal flow uses the link and then the OneLake catalog picker |
| external-data-sharing-manage | 2026-11-24 | Revoke needs Read + Reshare. Revoking is **irreversible**: it can't be restored, and you re-create the share and rebuild consumer artifacts. The portal "Shared with" column is described as "the user" |
| REST Create External Data Share | 2026-11-10 | `POST /v1/workspaces/{ws}/items/{item}/externalDataShares`. Delegated scopes `Item.ExternalDataShare.All` / `<itemType>.ExternalDataShare.All`. Supports user + SP/MI. Recipient `User` (UPN, optional tenantId) or `ServicePrincipal` (`principalId` = **Entra object ID**, `tenantId`). Up to 100 paths, starting `Files/` or `Tables/`. 10 calls/min. Statuses Pending/Active/Revoked/InvitationExpired |
| REST Get Invitation Details | 2026-09-15 | `GET /v1/externalDataShares/invitations/{invitationId}?providerTenantId=…` returns `pathsDetails[].pathId`. Scope `ExternalDataShare.Accept.All` |
| REST Accept Invitation | 2026-09-15 | `POST /v1/externalDataShares/invitations/{invitationId}/accept` with providerTenantId, workspaceId, itemId and a `ShortcutCreation` payload (`path`, `createShortcutRequests[{pathId, shortcutName}]`). Needs write on the item. Scopes `ExternalDataShare.Accept.All` + `Item.ReadWrite.All`. Supports user + SP/MI |
| REST List / Revoke (provider) | 2026-09-15 | `GET …/externalDataShares` (paged), `POST …/externalDataShares/{id}/revoke` (cannot be undone) |
| REST articles: scopes; identity-support | 2026-12-01 | "Scopes only apply to delegated access on behalf of users". SP/MI access is governed by admin controls and item permissions. SPs need the SP tenant setting |
| Admin: developer settings | 2026-11-30 | **Service principals can call Fabric public APIs** (SP must be in an allowed security group). The identity-support article names it "Service principals can use Fabric APIs", so the naming is inconsistent and the guide should say so |
| Admin: export & sharing settings | 2026-11-30 | Names the two settings **"External data sharing (preview)"** and **"Users can accept external data shares (preview)"**. Distinguishes them from the B2B "Allow specific users to turn on external data sharing" (semantic models) |
| Fabric policy: Allow external data sharing | 2026-09-29 | Conditions on `principal.groups.id` (the **effective human user's** groups), `workspace.id`, `item.sensitivityLabel.id` and `externalDataShareRecipient.emailDomain`. How it treats SP creators or SP recipients, which have no email domain, is **undocumented** |
| share-items (in-tenant item sharing) | 2026-11-17 | Real item permissions: Read, Edit, Share, Read All (SQL), Read all (Spark), Subscribe to OneLake events, Build, Execute |

**Stage:** the conflict already recorded in `docs/features/external-data-sharing.md` and the capability matrix still stands as of 2026-12-10. The overview has no stage banner, but the tenant-settings page labels both settings "(preview)". The new guide carries the same "stage unconfirmed" warning; it does not claim the feature is GA.

## Files

| File | Change |
|---|---|
| `docs/best-practices/external-data-sharing-identity-acceptance.md` | **New** guide |
| `docs/best-practices/data-sharing-federation.md` | Corrections (below) |
| `docs/best-practices/identity-rbac-patterns.md` | External-sharing callout and identity-type caveat |
| `mkdocs.yml` | Nav: `Security` → after "Identity & RBAC Patterns", add `External Data Sharing: Identity & Acceptance` |
| `docs/best-practices/index.md` | Grid card next to the Data Sharing card |
| `docs/features/external-data-sharing.md` | One Related Documents link, plus a one-line pointer for API/SP recipients |
| `CHANGELOG.md` | Unreleased entry (hand-maintained, no release-please) |
| `PRPs/plans/external-data-sharing-guide-plan.md` | Copy of this plan, per `/prp:prp-plan` |

Branch `docs/external-data-sharing-guide` from `origin/main`. Commits are `docs:` Conventional Commits.

## New guide structure

The guide follows the pattern of `docs/best-practices/fabric-dr-authoritative-answers.md`: front matter with `description`, hero, badges, an "abstract" block and a "Not an official Microsoft position" warning, reference-style `[ref-…]` links, and a Sources section. It keeps the site's personal-project disclaimer wording. Every H2/H3 that customers cite gets an explicit `{ #id }` anchor (attr_list is enabled), so links survive heading or emoji edits.

1. **Short answer** `{ #short-answer }`. Use a named, group-administered human for portal acceptance today. Use a dedicated service principal in each tenant when you need an automated, person-independent workflow; that is API-only and has to be validated jointly. Never use a shared mailbox as an identity, and don't make shared-credential accounts the default.
2. **Verification status** `{ #verification-status }`. Verified 2026-12-10 against the listed pages, with **no tenant testing performed**. Each claim carries a label: *Documented*, *Recommended architecture* or *Requires tenant testing*. The stage-unconfirmed warning goes here.
3. **Scenario** `{ #scenario }`. Anonymized: a regulated organization (provider) shares transaction data with an external monitoring provider (consumer), while a separate implementation partner builds pipelines. Includes a mermaid diagram of the three parties.
4. **Confirm direction first** `{ #direction }`. Provider = source data. Consumer accepts into a lakehouse shortcut. Read-only. A table distinguishes OneLake external data sharing from internal OneLake shortcuts and from Power BI B2B in-place semantic-model sharing, including the different tenant settings.
5. **Five identities, five jobs** `{ #identity-roles }`, covering (a) creator, (b) intended recipient vs acceptor, (c) permissions on source and destination items, (d) ongoing Fabric-to-Fabric access, and (e) pipeline/connection credentials. Point (d) quotes the doc: the share grants read to any user in the recipient's home tenant through Fabric-internal security, so ongoing reads are **not** documented as running "as" the acceptor.
6. **Decision matrix** `{ #decision-matrix }`. Rows: shared mailbox, Entra security group, named user, shared user/service account, service principal. Columns: can it be a documented recipient, can it accept (portal/API), what it is good for, risks, and a recommendation. The content follows the brief's required stances exactly: mailbox delegation ≠ Fabric rights, and don't enable mailbox sign-in; group = not a documented recipient type (the enum is `User` | `ServicePrincipal`) but good for tenant-setting scope and item permissions; SP principalId = object ID. It includes the #197 example (capacity Contributor picker resolves users and groups, not SPs), clearly labeled as a capacity-roles fact.
7. **Permissions and tenant prerequisites** `{ #prerequisites }`. Table split by provider and consumer, with an SP row (the SP tenant setting under both names, and the SP's security group included in the sharing setting's scope). One sub-section, **Delegated scopes vs app-only** `{ #delegated-vs-app-only }`: scopes apply only to delegated tokens, and an SP gets its rights from tenant settings and item permissions, never from "application permissions" named after the scopes. Fabric Administrator configures settings but isn't needed for each acceptance.
8. **Portal vs API support** `{ #portal-vs-api }`. Table: user recipient = portal and API; SP recipient = API only. The portal acceptance docs describe only a user opening a link, and the manage page's "Shared with" column describes a user, so how an SP-recipient share displays in the portal requires testing.
9. **API implementation outline** `{ #api-outline }`, labeled **illustrative, not executed**, with `00000000-0000-0000-0000-…` placeholders and no credentials:
   - provider create (SP recipient body);
   - consumer get invitation details, mapping `pathsDetails[].pathId` → `createShortcutRequests[].pathId`; and getting `invitationId`/`providerTenantId` from the `invitationUrl` query string (`shareId`, `providerTenantId`), or out-of-band from the provider;
   - consumer accept;
   - provider list/revoke for inventory.
   It explains provider-side vs consumer-side tokens: each tenant authenticates its own principal; there are no cross-tenant credentials. It notes 10 calls/min and 429/Retry-After, and the 90-day expiry. **Notifications** `{ #notifications }`: don't assume an email reaches an SP recipient; hand off the invitation id securely between owners, and track expiry.
10. **Operational controls** `{ #operational-controls }`: group-administered humans, a named owner plus a backup, separate Lab/Prod identities, least privilege, certificates/federated credentials and rotation, integration identities separate from break-glass accounts, no shared MFA enrollment, and Fabric policy considerations (email-domain condition vs SP recipients requires testing).
11. **Inventory** `{ #inventory }`: a template table (share id, provider tenant/workspace/item, paths, recipient type+id, accepted tenant, consumer workspace/lakehouse/shortcut path, dependencies, owners, expiry/status). Populate it with the List API.
12. **Monitoring** `{ #monitoring }`: watch data freshness and downstream processing (row counts, max timestamps, SLA), not just whether the shortcut exists.
13. **Validation runbook (Lab)** `{ #validation-runbook }`: numbered tests: creation, acceptance (user and SP), reads, negative permissions, credential rotation, representative offboarding **using a Lab test account, never a real employee's production account**, revoke and re-create, re-acceptance and recovery. Each test has an evidence field and an explicit "result: not yet executed".
14. **Continuity, cutover, rollback** `{ #continuity }`: what is documented (irreversible revoke, re-create and rebuild), what is not (whether a share survives disabling the creator's or acceptor's account; in-place recipient or owner transfer, for which there is no documented endpoint). It gives a cutover pattern that runs a new share in parallel → validates → switches consumers → revokes the old share.
15. **Regulated-data safeguards** `{ #regulated-safeguards }`: governance doesn't transfer; govern consumer access and downstream sharing explicitly; minimize the data shared (curated, de-identified views, no raw PII); review geography and residency; define escalation for interrupted monitoring; a statement that this architecture alone doesn't establish compliance.
16. **Verification items** `{ #open-verification-items }`: licensing/capacity, sovereign-cloud availability, GA stage, SP portal display, policy behavior with SPs, account-disablement effects.
17. Sources and Related Documents.

## Corrections to `data-sharing-federation.md`

- Decision framework: the "consumer outside your tenant" branch gets a new first option, **"Consumer has a Fabric tenant?"** → OneLake external data sharing (read-only, in-place). The other options remain.
- Overview tables: in "Sharing vs. Federation", replace the "Fabric Data Sharing" row with "Item sharing (in-tenant)" and "External data sharing (cross-tenant)". Fix the Sharing Layer Components scope.
- Rewrite the "📤 Fabric Data Sharing" section as **"In-tenant item sharing vs. cross-tenant external data sharing"**: a comparison table with real item permissions from share-items, cross-tenant marked documented, and a citation. Replace the fictional `/shares` code with a short pointer to the new guide's API outline. Correct the lifecycle diagram (create → accept into lakehouse shortcut → read-only use → monitor → revoke, which is irreversible). Replace the Permission Scoping table (remove Write-back) with a note that external access is read-only.
- Security & Governance: add an admonition that provider labels, DLP, RLS/CLS/OLS and DDM are **not** documented as transferring to the consumer tenant, so share minimized data. Clarify that the label table is an internal policy design, enforceable for external shares through the Allow external data sharing policy's label condition.
- Monitoring: label the `FabricSharingLogs` KQL as an illustrative schema, not a built-in table, and point to the List API for inventory.
- Limitations: fix the "Cross-tenant shortcuts" row (external data sharing creates them, read-only, consumer lakehouse only). Fix the label-inheritance row (it doesn't carry into the consumer tenant). Fix the RLS row (remove "use Data Sharing").
- References: add the external data sharing links and the new guide to Related Documents. Bump Last Updated to 2026-12-10. **Retain** the existing third-party disclaimer.

## Changes to `identity-rbac-patterns.md`

- After "Entra ID Security Group Strategy", add an admonition: **group-managed ≠ group-as-recipient**. External data share recipients are `User` or `ServicePrincipal` only; groups scope tenant settings and item permissions. It includes the capacity Contributor picker example, and links to the guide.
- Under Identity Selection Guide, add a note that workspace identity, Azure managed identity and an app-registration service principal are different objects with different lifecycles; that workspace identity is documented as not supported for B2B/cross-tenant scenarios (already stated on this page); and that you shouldn't assume cross-tenant interchangeability. For the external data share recipient, use the documented `ServicePrincipal` object ID and validate it.
- Add the guide to Related Documents. Bump Last Updated.

## Out of scope (reported, not fixed)

- The identity page's `POST …/reports/{id}/shares` "share with external user" example looks unsupported. It is a follow-up issue.
- The data-sharing page's "Delta Sharing (Outbound)" provider config is unverified. It is a follow-up.
- The capability matrix row `ops-external-data-sharing` (`source_pages: []`) is matrix-governed and stays unedited. It is a follow-up.

## Verification

1. `uv run mkdocs build -d temp/external-data-sharing-guide/site-after`, then diff the WARNING lines against the baseline log already captured in `temp/external-data-sharing-guide/build-baseline.log`. Pass means no new warnings, and specifically no anchor or unrecognized-link warnings for the three touched pages.
2. `uv run pytest tests/test_documentation_contracts.py tests/test_maintenance_contract.py --noconftest -q`.
3. Grep the new and changed files for real-looking GUIDs other than `00000000-…`, for emails, and for tenant names. Confirm the only example domains are documentation placeholders (`example.com`-style).
4. Check that the built site contains `best-practices/external-data-sharing-identity-acceptance/index.html` and that the explicit anchors are present.
5. Push the branch, open a PR, and confirm CI is green. **No** Pages deploy.

Proposed URLs (proposed until deployed):
- `https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/best-practices/external-data-sharing-identity-acceptance/` (plus `#decision-matrix`, `#api-outline`, `#validation-runbook` and the other anchors)
- `…/best-practices/data-sharing-federation/` and `…/best-practices/identity-rbac-patterns/#external-data-sharing-recipients`
