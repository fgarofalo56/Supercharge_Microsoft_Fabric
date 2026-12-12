---
hero: assets/heroes/best-practices.svg
hero_alt: "Best practice — External Data Sharing: Identity, Acceptance, and Operational Continuity"
type: deep-dive
description: >-
  Which identity should create, accept and operate a Microsoft Fabric external
  data share — shared mailbox, security group, named user, shared account or
  service principal — with permissions, an API outline, operational controls
  and a Lab validation runbook, cited to Microsoft Learn.
---
# 🪪 External Data Sharing: Identity, Acceptance, and Operational Continuity

<div align="center" markdown>

**Who should create, accept and own a cross-tenant OneLake share — and what keeps it running when people change**

![Category](https://img.shields.io/badge/Category-Security-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Docs_verified-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-10` | **Version:** 1.0.0

---

!!! abstract "What this page answers"
    *"Should an organization use a shared mailbox, a security group, a shared
    user/service account, or a service principal for external data-share
    acceptance and lifecycle management?"*

    It is a companion to [Data Sharing & Federation](data-sharing-federation.md)
    and [Identity & RBAC Patterns](identity-rbac-patterns.md), and to the
    feature summary [External Data Sharing](../features/external-data-sharing.md).
    Material product claims are cited inline to Microsoft Learn. Where the
    documentation is silent, this page says so and marks the point **Requires
    tenant testing** rather than guessing.

!!! warning "Personal project — not an official Microsoft position"
    This is a personal, community-built reference. It is **not** official
    Microsoft documentation or a Microsoft commitment, and opinions are the
    author's own. It summarizes public Microsoft Learn pages as read on
    **2026-12-10**. Confirm anything contractual or architectural with
    Microsoft and with both tenants' administrators.

---

## 🎯 The short answer { #short-answer }

| Question | Answer |
|---|---|
| Shared mailbox? | **No, not as an identity.** Use it for team communication only. Mailbox delegation grants no Fabric rights, and enabling sign-in on a shared mailbox to make it "accept" is not a pattern to adopt. |
| Security group? | **Yes, for administration; no, as the recipient.** Groups scope tenant settings and item permissions. A group is **not** a documented external-share recipient type. |
| Named user? | **Yes — the documented portal path today.** It needs a handoff and offboarding plan because the invitation is tied to that person. |
| Shared user/service account? | **Not as the default.** It is a user account with a shared credential, which is different from a service principal, and it weakens accountability and MFA. |
| Service principal? | **Yes, for automation.** It is a documented API recipient type and a documented calling identity for the create and accept APIs. It is **API-only**, and both organizations must validate it together. |

In short: named, group-administered humans own the process, and a dedicated
service principal in each tenant performs the automated steps where you need
person-independent continuity. Before you choose any identity, confirm which
tenant is the [provider and which is the consumer](#direction).

---

## 🔎 Verification status and how to read this page { #verification-status }

**Verified on 2026-12-10** by reading the official pages listed in
[Sources](#sources) in full. **No tenant testing was performed** for this page:
no share was created, accepted or revoked, and no tenant setting or identity was
changed. Every claim below carries one of three labels:

| Label | Meaning |
|---|---|
| **Documented** | Stated on a current Microsoft Learn page, cited inline |
| **Recommended architecture** | This page's design advice, built on documented behaviour but not itself a product statement |
| **Requires tenant testing** | The documentation is silent or ambiguous. Prove it in a Lab tenant pair before relying on it |

!!! warning "Release stage is unconfirmed (as of 2026-12-10)"
    The [overview][ref-overview] and [enable][ref-enable] articles carry no
    preview banner, but the [export and sharing tenant settings][ref-export-settings]
    page still names the settings **External data sharing (preview)** and
    **Users can accept external data shares (preview)**. This repo's
    [feature page](../features/external-data-sharing.md#availability-verified-2026-12-04)
    records the same conflict. Until it is resolved, do not present the
    feature as generally available or make production commitments that
    depend on GA terms.

---

## 🏦 Example scenario (anonymized) { #scenario }

A regulated organization ("**the Organization**") must share card and
transaction data with an **external monitoring provider** that runs fraud and
compliance analytics in its own Fabric tenant. A separate **implementation
partner** builds the Organization's ingestion and curation pipelines. The
partner works in the Organization's tenant as a guest or with
Organization-issued identities, and **is not a party to the share**.

```mermaid
flowchart LR
    subgraph ORG["Organization tenant — PROVIDER"]
        P1["Implementation partner<br/>builds pipelines"] --> LH1["Curated lakehouse<br/>Tables/monitoring_feed"]
        OWN["Share owner group<br/>(named humans)"] -. creates share .-> LH1
    end
    subgraph MON["Monitoring provider tenant — CONSUMER"]
        LH2["Destination lakehouse<br/>read-only shortcut"] --> AN["Monitoring analytics<br/>notebooks / reports"]
        ACC["Acceptor<br/>(named user or SP)"] -. accepts .-> LH2
    end
    LH1 == "external data share<br/>(in-place, read-only)" ==> LH2

    style ORG fill:#6C3483,stroke:#333,color:#fff
    style MON fill:#2471A3,stroke:#333,color:#fff
```

The scenario is illustrative. It describes no real customer, and every
identifier on this page is a placeholder.

---

## 🧭 Confirm the direction first { #direction }

Identity advice is only correct once the direction is settled. Ask *"which
tenant holds the source data?"* before you decide where an integration identity
belongs.

- **Provider tenant** holds the shared source data and creates the share.
  *(Documented: [overview][ref-overview])*
- **Consumer tenant** accepts the share into a **lakehouse**, which creates a
  OneLake shortcut that points back to the provider data. No data is copied.
  *(Documented: [overview][ref-overview], [accept][ref-accept])*
- External access is **read-only**. *(Documented: [overview][ref-overview])*
  The consumer cannot write back through the share. If the monitoring
  provider must return results such as alerts or case outcomes, that is a
  **second share in the opposite direction**, or a separate integration with
  its own identities and approvals.

In the scenario, the Organization is the provider and the monitoring provider
is the consumer. The implementation partner's pipelines sit **upstream** of the
share, in the provider tenant.

### Three mechanisms that are often confused { #mechanisms-compared }

| | OneLake **external data sharing** | **Internal** OneLake shortcut | Power BI **B2B** semantic-model sharing |
|---|---|---|---|
| Boundary | Cross-tenant only. Links don't work for users in the creating tenant | Same tenant (or external storage) | Cross-tenant, through Entra B2B guests |
| What is shared | Tables or folders in a lakehouse, warehouse, or KQL, SQL or mirrored database | A path, surfaced as a shortcut | A semantic model |
| Consumer gets | A read-only shortcut in a consumer lakehouse | A shortcut | Guest access to the model (and optionally, in-place, in their own tenant) |
| Identity mechanism | Dedicated Fabric-to-Fabric mechanism. **No B2B guest needed** | The caller's own identity and permissions | Entra B2B guest users |
| Tenant settings | *External data sharing* / *Users can accept external data shares* | Shortcut and item permissions | *Allow specific users to turn on external data sharing* and *Guest users can work with shared semantic models in their own tenants* |

Sources: [overview][ref-overview] (unrelated to B2B semantic-model sharing;
no B2B guest access needed; same-tenant links don't work);
[export and sharing settings][ref-export-settings] (the B2B semantic-model
settings are "unrelated" to the external data sharing settings).

---

## 👥 Five identities, five jobs { #identity-roles }

"Who accepts the share?" is usually five questions. Keep them separate in
designs, tickets and runbooks.

| # | Job | Tenant | Documented requirement | Notes |
|---|---|---|---|---|
| **a** | **Creates** the share | Provider | **Read and Reshare** on the source item, and the *External data sharing* setting enabled for the calling principal ([create API][ref-api-create], [overview][ref-overview]) | User, service principal or managed identity can call the API ([create API][ref-api-create]) |
| **b** | **Intended recipient** vs **acceptor** | Consumer | The recipient is a `User` (UPN) or a `ServicePrincipal` (object ID + tenant ID) ([create API][ref-api-create]). The acceptor needs **write** on the destination lakehouse and *Users can accept external data shares* enabled for the calling principal ([accept][ref-accept], [accept API][ref-api-accept]) | Whether a principal *other than* the named recipient can accept is **not documented** → *Requires tenant testing* |
| **c** | **Item permissions** | Both | Source: Read + Reshare. Destination: Write | Grant both through groups, not individuals (Recommended architecture) |
| **d** | **Ongoing Fabric-to-Fabric data access** | Consumer reads provider | "The share security mechanism grants read-only access to **any user** within the home tenant of the user that you invited" ([overview — security considerations][ref-overview-security]) | Ongoing reads are **not documented** as running under the acceptor's identity. Consumer-side access is then governed by consumer item permissions |
| **e** | **Pipeline and connection credentials** | Each tenant, separately | Ordinary Fabric connection and item security | The implementation partner's pipeline identity, and the monitoring provider's notebook or report identities, are **not** share identities. Don't reuse them as share creator or acceptor |

!!! tip "Why (d) matters for continuity"
    Because the documented model grants read to the recipient's home tenant
    through Fabric-internal security, it is tempting to conclude that an
    accepted share survives the acceptor leaving. **The documentation does not
    say that, in either direction.** See [Continuity](#continuity).

---

## 🧮 Decision matrix { #decision-matrix }

| Option | Documented external-share recipient? | Can accept? (portal / API) | Good for | Risks | Recommendation |
|---|---|---|---|---|---|
| <a id="option-shared-mailbox"></a>**Shared mailbox** | No. Recipients are `User` or `ServicePrincipal` ([create API][ref-api-create]) | Not as itself. Mailbox **delegation** (Send As, Full Access) grants **no** Fabric permissions | Receiving invitation notifications and coordinating the team | Pressure to enable sign-in on the mailbox so it can "accept", which makes it a shared, weakly accountable user account | Use for **communications only**. Do **not** enable shared-mailbox sign-in for Fabric |
| <a id="option-security-group"></a>**Entra security group** | No. `Group` is not a recipient type in the create API | No (a group cannot sign in) | Scoping the tenant settings ("specify who…" in [enable][ref-enable]); granting Read/Reshare and Write on items; scoping the [Fabric policy][ref-policy] | Assuming "we manage everything by group" means a group can be the invitee | **Use for all human administration and item permissions.** It is not the recipient |
| <a id="option-named-user"></a>**Named user** | **Yes** (`User`, by UPN) ([create API][ref-api-create]) | **Yes / Yes.** Portal link flow ([accept][ref-accept]), API ([accept API][ref-api-accept]) | The documented, portal-supported path. Clear accountability | The invitation is addressed to one person. Leave, role changes and offboarding need a plan. Behaviour after account disablement is undocumented | **Default for portal-based acceptance.** Pair with a named backup and an offboarding runbook |
| <a id="option-shared-account"></a>**Shared user / "service account"** | Technically a `User`, but a **shared** human-style account | Technically yes | Rare. Legacy tools that need a user context | Shared password and MFA, weak attribution, often exempted from Conditional Access, often confused with a service principal | **Not the default automation pattern.** If policy forces one, treat it as an exception with owner, vaulting, Conditional Access and review |
| <a id="option-service-principal"></a>**Service principal** | **Yes** (`ServicePrincipal`: `principalId` = Entra **object ID**, `tenantId`) ([create API][ref-api-create]) | **API only.** The accept and invitation-details APIs list service principals as supported ([accept API][ref-api-accept], [invitation API][ref-api-invitation]) | Person-independent, automatable acceptance and inventory. Certificate or federated credentials | Requires an API workflow on both sides. Portal display and notification behaviour for SP recipients is undocumented | **Use for automation**, one per tenant per environment, validated jointly by both organizations in Lab |

!!! note "Group-managed does not mean group-accepted"
    Managing access through groups is still right, but each operation decides
    which principal types it accepts. Two examples:

    - The external data share recipient enum is `User` | `ServicePrincipal`
      ([create API][ref-api-create]). A group is not one of them.
    - In an unrelated area, this repo measured on 2026-12-10 that the Fabric
      admin portal's **Capacity › Contributor permissions** picker resolves
      users and groups but **not** service principals. That is a fact about
      *capacity roles*, not external data sharing. It is here only as a second
      reminder to check each operation's supported principal types.

!!! info "Managed identities and workspace identities"
    The create, accept and invitation APIs list "Service principal and Managed
    identities" as supported **callers**. Whether a managed identity's object
    ID works as a `ServicePrincipal` **recipient** is not stated → *Requires
    tenant testing*. A Fabric **workspace identity** is documented as "not
    supported in B2B or cross-tenant scenarios"
    ([workspace identity][ref-workspace-identity]), so don't plan on it as a
    share recipient. The three identity types are not interchangeable. See
    [Identity & RBAC Patterns](identity-rbac-patterns.md#identity-types-are-not-interchangeable).

---

## 🔐 Permissions and tenant prerequisites { #prerequisites }

| Side | Who | Requirement | Source |
|---|---|---|---|
| Provider | Fabric administrator | Enable **External data sharing** and specify who can create shares | [enable][ref-enable] |
| Provider | Share creator (user or SP) | **Read** and **Reshare** on the source item. The *External data sharing* setting applies to the calling principal | [create API][ref-api-create], [overview][ref-overview] |
| Provider | Share manager / revoker | Read + Reshare on the item | [manage][ref-manage], [revoke API][ref-api-revoke] |
| Consumer | Fabric administrator | Enable **Users can accept external data shares** and specify who can accept | [enable][ref-enable] |
| Consumer | Acceptor (user or SP) | **Write** on the destination lakehouse. The *Users can accept external data shares* setting applies to the calling principal | [accept][ref-accept], [accept API][ref-api-accept] |
| Either | Any service principal or managed identity calling Fabric APIs | The SP API tenant setting must be enabled with the SP in an allowed security group. The admin page names it **Service principals can call Fabric public APIs**; the REST identity article calls it **Service principals can use Fabric APIs** | [developer settings][ref-dev-settings], [identity support][ref-identity-support] |
| Either | SP in a sharing setting's scope | The SP must fall within the scope of *External data sharing* (provider) or *Users can accept external data shares* (consumer), which in practice means a security group containing the SP | [create API][ref-api-create], [accept API][ref-api-accept] ("enabled for the calling principal"). How group scoping applies to SPs → *Requires tenant testing* |
| Provider (optional) | Tenant admin | If the **Allow external data sharing** Fabric policy is active, a create or modify request must match an Allow rule | [Fabric policy][ref-policy] |

**The Fabric Administrator role is needed to configure tenant settings**
([enable][ref-enable]). It is **not** listed as a prerequisite for creating or
accepting a share, so don't grant it to acceptors or integration identities.

### Delegated scopes vs app-only authentication { #delegated-vs-app-only }

| Context | How access is decided | Scopes |
|---|---|---|
| **Delegated** (an app acting for a signed-in user) | User's Fabric permissions **and** the token's delegated scopes | Create, list, revoke: `Item.ExternalDataShare.All` or `<itemType>.ExternalDataShare.All`. Invitation details: `ExternalDataShare.Accept.All`. Accept: `ExternalDataShare.Accept.All` plus `Item.ReadWrite.All` or `<itemType>.ReadWrite.All` |
| **App-only** (service principal / managed identity) | Fabric admin controls (tenant settings) and Fabric item permissions | Not applicable. "Scopes only apply to delegated access on behalf of users" ([scopes][ref-scopes]) |

Do **not** describe the delegated scopes above as "application permissions"
to grant a service principal. An SP gets its rights from the tenant settings
and the item permissions in the table above. *(Documented: [scopes][ref-scopes],
[identity support][ref-identity-support])*

---

## 🖥️ Portal vs API support { #portal-vs-api }

| Capability | Portal | REST API | Notes |
|---|---|---|---|
| Create a share for a **user** recipient | ✅ Documented | ✅ Documented | [create API][ref-api-create] |
| Create a share for a **service principal** recipient | Not documented | ✅ Documented (`type: ServicePrincipal`) | [create API][ref-api-create] |
| Accept as a **user** | ✅ Link → OneLake catalog picker | ✅ | [accept][ref-accept], [accept API][ref-api-accept] |
| Accept as a **service principal** | ❌ (an SP cannot open a browser link) | ✅ Listed as supported | [accept API][ref-api-accept] |
| View / revoke shares | ✅ Manage permissions › External data shares | ✅ List / Revoke | [manage][ref-manage], [list API][ref-api-list], [revoke API][ref-api-revoke] |
| Display of an SP-recipient share in the portal list | The manage page describes "Shared with" as "the user" | — | *Requires tenant testing* |

---

## 🛠️ API implementation outline { #api-outline }

!!! danger "Illustrative — not executed"
    These requests follow the documented endpoints and payloads but **were not
    run** for this page. All IDs are placeholders, and no credentials appear.
    Validate every step in a Lab tenant pair first.

**Authentication contexts.** Each tenant authenticates **its own** principal
against `https://api.fabric.microsoft.com`. The provider's automation gets a
token in the provider tenant to create, list and revoke. The consumer's
automation gets a token in the consumer tenant to read invitation details and
accept. No credential crosses the tenant boundary, and neither party should
ever hold the other's secrets. For app-only tokens, request the
`https://api.fabric.microsoft.com/.default` scope with a certificate or
federated credential (Recommended architecture).

Placeholders used below:

| Placeholder | Meaning |
|---|---|
| `00000000-0000-0000-0000-00000000000a` | Provider tenant ID |
| `00000000-0000-0000-0000-00000000000b` | Consumer tenant ID |
| `00000000-0000-0000-0000-000000000001` | Provider workspace ID |
| `00000000-0000-0000-0000-000000000002` | Provider source item ID |
| `00000000-0000-0000-0000-000000000003` | Consumer SP **object ID** (Enterprise application › Object ID, **not** the Application/client ID) |
| `00000000-0000-0000-0000-000000000004` | Share / invitation ID returned by create |
| `00000000-0000-0000-0000-000000000005` | Consumer workspace ID |
| `00000000-0000-0000-0000-000000000006` | Consumer destination lakehouse ID |
| `00000000-0000-0000-0000-000000000007` | Path ID returned by invitation details |

### Step 1 — Provider creates the share { #api-create }

```http
POST https://api.fabric.microsoft.com/v1/workspaces/00000000-0000-0000-0000-000000000001/items/00000000-0000-0000-0000-000000000002/externalDataShares
Content-Type: application/json

{
  "paths": [ "Tables/monitoring_feed" ],
  "recipient": {
    "type": "ServicePrincipal",
    "principalId": "00000000-0000-0000-0000-000000000003",
    "tenantId": "00000000-0000-0000-0000-00000000000b"
  }
}
```

*(Documented: [create API][ref-api-create].)* `paths` takes up to 100 entries
starting with `Files/` or `Tables/`, and can't be the root folder. A user
recipient instead uses `"type": "User"` and `"userPrincipalName"`, with an
optional `tenantId`. A `201` response returns `id`, `status: "Pending"`,
`expirationTimeUtc` and an `invitationUrl` of the form
`…/externaldatasharing/accept?providerTenantId=<provider-tenant>&shareId=<share-id>`.
Record all of them in the [inventory](#inventory).

### Step 2 — Hand the invitation to the consumer { #notifications }

!!! warning "Don't assume an email reaches a service principal"
    The portal flow describes a user receiving a link ([accept][ref-accept]).
    Nothing documents a notification for `ServicePrincipal` recipients, and an
    SP has no mailbox. **Plan an explicit handoff.** The provider's owner sends
    the consumer's owner the share ID, the provider tenant ID and the
    expiration, through an agreed, auditable channel (a ticket or the two
    teams' shared mailboxes, which is a good use for them). This is
    Recommended architecture.

Invitations expire: the recipient "has 90 days to accept"
([accept][ref-accept]), and the share then shows `InvitationExpired`
([create API][ref-api-create]). Track expiry like a certificate.

### Step 3 — Consumer reads the invitation details { #api-invitation-details }

```http
GET https://api.fabric.microsoft.com/v1/externalDataShares/invitations/00000000-0000-0000-0000-000000000004?providerTenantId=00000000-0000-0000-0000-00000000000a
```

The response lists `providerTenantDetails` (tenant ID, display name and
verified domain, which the consumer should check against the expected
provider) and `pathsDetails[]`, each with a `pathId`, `type` (`Folder` or
`Table`) and `name`. *(Documented: [invitation API][ref-api-invitation].)* The
`invitationId` in the URI is the share ID from Step 1, and it matches the
`shareId` query parameter in `invitationUrl`. Treat that mapping as an
observation from the documented examples, and confirm it in Lab.

### Step 4 — Consumer accepts into a lakehouse { #api-accept }

```http
POST https://api.fabric.microsoft.com/v1/externalDataShares/invitations/00000000-0000-0000-0000-000000000004/accept
Content-Type: application/json

{
  "providerTenantId": "00000000-0000-0000-0000-00000000000a",
  "workspaceId": "00000000-0000-0000-0000-000000000005",
  "itemId": "00000000-0000-0000-0000-000000000006",
  "payload": {
    "payloadType": "ShortcutCreation",
    "path": "Tables/",
    "createShortcutRequests": [
      { "pathId": "00000000-0000-0000-0000-000000000007", "shortcutName": "monitoring_feed" }
    ]
  }
}
```

*(Documented: [accept API][ref-api-accept].)* Each `pathId` comes from Step 3's
`pathsDetails[].pathId`. `path` must start with `Files/` or `Tables/`. A `200`
response lists the shortcuts it created (`workspaceId`, `itemId`, `path`,
`name`). Documented errors include
`ExternalDataShareCannotBeAcceptedInTheSameTenant` and
`ExternalDataShareOperationNotSupportedForItemType` (for example, a
non-lakehouse destination).

### Step 5 — Provider inventories and, if needed, revokes { #api-list-revoke }

```http
GET  https://api.fabric.microsoft.com/v1/workspaces/00000000-0000-0000-0000-000000000001/items/00000000-0000-0000-0000-000000000002/externalDataShares
POST https://api.fabric.microsoft.com/v1/workspaces/00000000-0000-0000-0000-000000000001/items/00000000-0000-0000-0000-000000000002/externalDataShares/00000000-0000-0000-0000-000000000004/revoke
```

List is paged (`continuationToken`) and shows `status` and `acceptedByTenantId`
([list API][ref-api-list]). **Revoke "cannot be undone"**
([revoke API][ref-api-revoke]), so gate it behind change control.

**Throttling.** Each of these APIs is limited to **10 requests per minute**,
and a `429` carries `Retry-After` ([create API][ref-api-create]). Honour it.

**What does not exist.** There is no documented endpoint to change a share's
recipient, transfer its owner or creator, or re-point an accepted shortcut to a
new share. Don't build processes that assume one.

---

## 🧰 Operational controls { #operational-controls }

All of these are **Recommended architecture** unless cited.

1. **Group-administered humans.** Scope both tenant settings, the source
   item's Read/Reshare, and the destination's Write to **security groups**.
   Keep the membership small and reviewed.
2. **A named accountable owner and a named backup** in *each* organization,
   recorded in the inventory, for the share and for every downstream
   dependency.
3. **Separate Lab and Production identities and tenants** where practical:
   one SP per tenant per environment. Never point Lab automation at
   Production items.
4. **Least privilege.** The creator SP gets Read + Reshare on only the shared
   item. The acceptor SP gets Write on only the destination lakehouse. Neither
   gets workspace Admin or a Fabric Administrator role.
5. **Protected workload credentials.** Prefer certificates or federated
   credentials to client secrets. Store them in a vault, with a rotation
   schedule and an owner, and test rotation in Lab first.
6. **Keep integration identities separate from emergency access.** Never use
   a break-glass account to create or accept shares, and never let an
   integration SP double as emergency access.
7. **No shared MFA enrollment** as an automation pattern. If a person must
   act, it is that person's own account.
8. **Fabric policy awareness.** The **Allow external data sharing** policy
   matches the *effective human user's* groups and the recipient **email
   domain** ([Fabric policy][ref-policy]). How it evaluates an SP creator or an
   SP recipient (which has no email domain) is not documented → *Requires
   tenant testing* before you activate enforcement.
9. **Govern the implementation partner.** The partner's pipeline identities
   need no share permissions. Keep Reshare away from partner accounts unless a
   contract says otherwise.

### Inventory { #inventory }

Keep one row per share, in a controlled register both parties can see their
half of. Populate the provider half from the [list API][ref-api-list].

| Field | Example (placeholder) |
|---|---|
| Share ID / invitation ID | `00000000-0000-0000-0000-000000000004` |
| Status / invitation expiry | `Active` / `2027-03-10T00:00:00Z` |
| Provider tenant / workspace / item | `…00a` / `…001` / `…002` |
| Shared paths | `Tables/monitoring_feed` |
| Recipient type and identifier | `ServicePrincipal`, object ID `…003`, tenant `…00b` |
| Accepted-by tenant | `…00b` |
| Consumer workspace / lakehouse / shortcut path | `…005` / `…006` / `Tables/monitoring_feed` |
| Creator principal | Provider automation SP (from `creatorPrincipal`) |
| Downstream dependencies | Consumer notebooks, reports, alert rules |
| Operational owners (both sides) and backups | Role names, not personal emails, in public docs |
| Change ticket / approval reference | Your ITSM reference |

### Monitor freshness, not just existence { #monitoring }

A shortcut can exist and resolve while the monitoring it feeds has quietly
stopped. Measure outcomes:

- **Freshness.** The maximum event timestamp in the shared table, compared
  with an agreed SLA, checked from the **consumer** side.
- **Completeness.** Row counts per load window, compared with the provider's
  control totals.
- **Downstream health.** Did the consumer's scoring or alerting job run, and
  did it produce output?
- **Share status.** A daily list call. Alert on anything other than `Active`,
  and alert ahead of invitation expiry for pending shares.
- **Escalation.** A named contact on each side and a target time to restore,
  agreed in advance ([regulated safeguards](#regulated-safeguards)).

---

## 🧪 Validation runbook (Lab) { #validation-runbook }

Run this in a **Lab tenant pair** with Lab identities and synthetic data. **Do
not disable a real production employee account to test offboarding.** Use a
dedicated Lab test user. Record the evidence for each step. Every result is
**not yet executed** until someone runs it.

| # | Test | Expected (documented unless marked) | Evidence to capture | Result |
|---|---|---|---|---|
| V1 | Provider SP creates a share for a consumer SP recipient | `201`, `status: Pending` ([create API][ref-api-create]) | Response body (store internally: it contains tenant IDs) | Not yet executed |
| V2 | Provider user creates a share for a consumer user (portal) | Invitation link issued ([overview][ref-overview]) | Screenshot, share ID | Not yet executed |
| V3 | Consumer SP reads the invitation details | `pathsDetails[]` returned ([invitation API][ref-api-invitation]) | Response body | Not yet executed |
| V4 | Consumer SP accepts into a Lab lakehouse | `200`, shortcuts listed ([accept API][ref-api-accept]) | Response body; shortcut visible | Not yet executed |
| V5 | Consumer user accepts through the portal link | Shortcut created ([accept][ref-accept]) | Screenshot | Not yet executed |
| V6 | Consumer reads from Spark, the SQL analytics endpoint and a report | Reads succeed and match the source ([overview][ref-overview]) | Row counts, max timestamp | Not yet executed |
| V7 | Negative: consumer attempts a write through the shortcut | Fails (read-only) ([overview][ref-overview]) | Error text | Not yet executed |
| V8 | Negative: a principal without Write tries to accept, and a principal outside the setting's scope tries to accept | Fails (permission / tenant setting) | Error codes | Not yet executed |
| V9 | Negative: a principal other than the named recipient tries to accept | Undocumented → *Requires tenant testing* | Result and error | Not yet executed |
| V10 | Rotate the consumer SP's credential | Existing shortcut keeps working; new API calls use the new credential (*Requires tenant testing*) | Timeline | Not yet executed |
| V11 | Representative offboarding: disable the **Lab** acceptor user (and separately the Lab creator) | Undocumented → *Requires tenant testing* | Read results at T+0, T+1h and T+24h | Not yet executed |
| V12 | Policy: with the Fabric policy enforced, create shares for user and SP recipients | Undocumented for SP → *Requires tenant testing* | Allow/deny results | Not yet executed |
| V13 | Revoke, then confirm consumer reads fail | Access severed, irreversible ([manage][ref-manage]) | Error text, timeline | Not yet executed |
| V14 | Recovery: create a new share, re-accept, and re-point consumer jobs | Works. Consumer artifacts may need rebuilding ([manage][ref-manage]) | Elapsed time to restore monitoring | Not yet executed |
| V15 | Let a Lab invitation pass its expiry window (or use an old one) | `InvitationExpired` ([create API][ref-api-create]) | List output | Not yet executed |

---

## 🔁 Continuity, cutover, and rollback { #continuity }

**What is documented**

- Revocation "completely and irreversibly severs all access". A revoked share
  "can't be restored". You create a new share, and work built in the
  receiving tenant on the revoked share "will have to be rebuilt from scratch"
  ([manage][ref-manage]).
- Invitations expire 90 days after creation if not accepted ([accept][ref-accept], [manage][ref-manage]).

**What is not documented (don't promise either outcome)**

- Whether an accepted share keeps working, or stops, when the **creator's** or
  **acceptor's** account is disabled or deleted, or when an SP is deleted or
  its credentials expire. Prove it with [V10–V11](#validation-runbook), and
  re-test after major product changes.
- Any in-place change of **recipient** or **owner**. No such endpoint is
  documented.

**Cutover pattern** (Recommended architecture), for example moving from a
named-user recipient to a service-principal recipient, or moving off a
departing owner:

1. Create a **new** share for the new recipient, alongside the old one.
2. The consumer accepts it into a **new** shortcut name or path.
3. Validate parity: row counts, freshness and downstream outputs
   ([monitoring](#monitoring)).
4. Re-point consumer jobs and reports to the new shortcut. Run both until
   sign-off.
5. Only then revoke the old share, through change control, with the consumer's
   agreement. **Rollback** before step 5 is simply re-pointing to the old
   shortcut. After step 5 there is no rollback, only re-creation.

---

## 🛡️ Regulated-data safeguards { #regulated-safeguards }

- **Governance does not cross the boundary.** "Governance controls from the
  provider tenant don't automatically transfer to or execute within the
  consumer tenant". Label visibility, label inheritance, export encryption and
  similar Purview Information Protection and DLP behaviours "aren't enforced
  in the consumer tenant". Provider policies that restrict access still apply
  **at the source** ([overview — security considerations][ref-overview-security]).
  Provider-side SQL controls such as RLS, CLS or dynamic data masking are not
  documented as applying to data read through a share either. Assume they
  don't.
- **The consumer must govern explicitly.** The share grants read to any user
  in the recipient's home tenant (subject to the consumer's own controls).
  "The consumer can grant access to the data to anyone, even guest users"
  ([overview][ref-overview-security]). Contract for consumer-side access
  control, onward-sharing limits, retention and audit.
- **Minimize what you share.** Share a purpose-built, curated table set:
  tokenized or hashed identifiers, no raw PII or full card numbers, and only
  the columns and history the monitoring use case needs.
- **Review geography and residency.** "Data might be transferred across
  geographic boundaries when it's accessed within the consumer's tenant"
  ([overview][ref-overview-security]). Confirm both capacities' regions against
  your obligations.
- **Define escalation for interrupted monitoring.** Agree who detects, who is
  told, and the fallback (for example, a manual control) if the share or the
  consumer's processing stops.
- **Compliance is not automatic.** This architecture is one control among
  many. **It does not, by itself, establish compliance** with any regulation
  or framework.

---

## 📋 Open verification items { #open-verification-items }

| Item | Status | How to close |
|---|---|---|
| GA vs preview stage | Conflicting official wording (see [status](#verification-status)) | A dated GA announcement, or updated tenant-setting text |
| Licensing and capacity requirements on each side | Not stated on the pages read | Confirm with Microsoft and in both tenants. The settings page says recipients use "their organization's licenses and capacities" ([export settings][ref-export-settings]) |
| Sovereign-cloud (GCC, GCC High, DoD) availability | Not established by commercial docs | Check the US Government feature availability pages for your cloud |
| Portal display and notifications for SP recipients | Undocumented | [V1](#validation-runbook), [V3–V4](#validation-runbook) |
| Acceptance by a principal other than the named recipient | Undocumented | [V9](#validation-runbook) |
| Effect of account disablement or credential expiry | Undocumented | [V10–V11](#validation-runbook) |
| Fabric policy evaluation for SP creators and recipients | Undocumented | [V12](#validation-runbook) |
| Managed identity as a `ServicePrincipal` recipient | Undocumented | Lab test |

---

## 📚 Sources { #sources }

All read in full on **2026-12-10**. Page dates are as shown on each page at that time.

- [External data sharing in Microsoft Fabric (overview)][ref-overview] — 2026-11-24
- [Enable external data sharing][ref-enable] — 2026-11-24
- [Accept an external data share][ref-accept] — 2026-11-24
- [Manage external data shares][ref-manage] — 2026-11-24
- [REST: Create External Data Share][ref-api-create] — 2026-11-10
- [REST: Get External Data Share Invitation Details][ref-api-invitation] — 2026-09-15
- [REST: Accept External Data Share Invitation][ref-api-accept] — 2026-09-15
- [REST: List External Data Shares In Item][ref-api-list] — 2026-09-15
- [REST: Revoke External Data Share][ref-api-revoke] — 2026-09-15
- [REST: Scopes][ref-scopes] and [Identity support][ref-identity-support] — 2026-12-01
- [Developer tenant settings][ref-dev-settings] and [Export and sharing tenant settings][ref-export-settings] — 2026-11-30
- [Govern external data sharing (Fabric policy)][ref-policy] — 2026-09-29
- [Workspace identity][ref-workspace-identity] — 2026-11-24

[ref-overview]: https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview
[ref-overview-security]: https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview#security-considerations
[ref-enable]: https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-enable
[ref-accept]: https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-accept
[ref-manage]: https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-manage
[ref-api-create]: https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-provider/create-external-data-share
[ref-api-invitation]: https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-recipient/get-external-data-share-invitation-details
[ref-api-accept]: https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-recipient/accept-external-data-share-invitation
[ref-api-list]: https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-provider/list-external-data-shares-in-item
[ref-api-revoke]: https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-provider/revoke-external-data-share
[ref-scopes]: https://learn.microsoft.com/en-us/rest/api/fabric/articles/scopes
[ref-identity-support]: https://learn.microsoft.com/en-us/rest/api/fabric/articles/identity-support
[ref-dev-settings]: https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer
[ref-export-settings]: https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-export-sharing
[ref-policy]: https://learn.microsoft.com/en-us/fabric/governance/fabric-policies-external-data-sharing
[ref-workspace-identity]: https://learn.microsoft.com/en-us/fabric/security/workspace-identity

---

## 🔗 Related Documents

- [Data Sharing & Federation](data-sharing-federation.md) — sharing mechanisms compared
- [Identity & RBAC Patterns](identity-rbac-patterns.md#external-data-sharing-recipients) — group strategy and identity types
- [External Data Sharing (feature)](../features/external-data-sharing.md) — feature summary and availability
- [Fabric Policies and Connection Governance](../features/fabric-policies-and-connection-governance.md) — the Allow external data sharing policy
- [Tenant Settings Reference](../features/tenant-settings-reference.md)

---

[Back to Best Practices Index](./index.md) | [Back to Documentation](../index.md)
