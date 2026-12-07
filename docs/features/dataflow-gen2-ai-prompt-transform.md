---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — AI-Powered Prompt Transform in Dataflow Gen2
type: feature
---
# ✨ AI-Powered Prompt Transform — Natural-Language Transformations in Dataflow Gen2

<div align="center" markdown>

**Enrich and Transform Data with Plain-English Prompts — No ML Models to Build or Manage**

![Category](https://img.shields.io/badge/Category-Data_Factory-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-Public_Preview-orange?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Fabric AI Prompt column in Dataflow Gen2 (CI/CD) | **Public preview** | [Fabric AI Prompt in Dataflow Gen2](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-ai-functions) | 2026-12-04 | Dataflow Gen2 (CI/CD) only; billed as Fabric AI Functions (operation name **AI Functions**); VNet data gateway not supported; a cloud connection is created on first use; privacy levels required when the query uses other sources |

> **Correction.** Earlier revisions of this page said the feature was generally available in March 2026. The Dataflow Gen1 migration article footnote still links it as "Fabric AI prompt in Dataflow Gen2 (Preview)", the feature article contains no GA statement, and it is absent from the GA release table, so the GA claim is unsupported and removed. Commercial documentation does not establish GCC or FedRAMP availability.

> 🧪 **Hands-on walkthrough:** [Dataflow Gen2 authoring](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md)

---

## 🎯 Overview

The **Fabric AI Prompt** feature in Dataflow Gen2 (CI/CD) lets you add a column whose values come from a prompt you write. In the Power Query editor, select a table, then **Add column > Add AI Prompt column**, enter your instruction and choose which columns to send as context. The service calls [Fabric AI Functions](https://learn.microsoft.com/fabric/data-science/ai-functions/overview) per row and returns the response as the new column's values; it does not build or manage machine learning models, and the official article does not describe it generating a list of reusable transformation steps.

AI Prompt operations are charged as Fabric AI Functions and appear under the operation name **AI Functions** when queries run in the data preview and during refresh runs ([billing](https://learn.microsoft.com/fabric/data-science/ai-functions/billing)).

### Where It Fits

```mermaid
flowchart LR
    subgraph Authoring["🔄 Dataflow Gen2 Authoring"]
        UI["Visual Steps<br/>Filter · Rename · Join"]
        M["Power Query M<br/>Custom code"]
        AI["✨ Prompt Transform<br/>Natural language"]
    end

    UI --> DEST["Lakehouse / Warehouse<br/>SQL Database destinations"]
    AI --> DEST
    M --> DEST

    style AI fill:#6C3483,stroke:#4A235A,color:#fff
    style DEST fill:#148F77,stroke:#0B5345,color:#fff
```

| Approach | Best For |
|----------|----------|
| **Visual steps** | Deterministic, well-understood transforms |
| **Prompt Transform** | Fuzzy, semantic, or pattern-based logic (standardization, extraction, classification, enrichment) |
| **Custom M** | Precise logic the visual editor can't express and AI shouldn't guess |

---

## 🧪 Example Prompts

| Prompt | Generated Behavior |
|--------|--------------------|
| "Standardize `state` to uppercase two-letter codes" | Maps "California", "calif.", "CA" → `CA` |
| "Extract the game type from `machine_name`" | Parses "SLOT-WHEEL-042" → `WHEEL` |
| "Classify `complaint_text` sentiment as Positive, Neutral, or Negative" | Adds a sentiment column |
| "Mask all but the last four digits of `card_number`" | `****-****-****-1234` |
| "Flag rows where `cash_in` is between 8000 and 9900 as `structuring_review`" | Adds a boolean flag column (SAR-pattern screening) |

!!! tip "Spot-check the output"
    The prompt runs per row, so results are model output, not deterministic rules. Spot-check a sample before publishing, and persist results to a destination rather than recomputing them. The "Generated Behavior" column above is illustrative of what a prompt can return, not a documented guarantee.

---

## 🎰 Casino POC Use Cases

1. **Player complaint triage** — classify free-text complaints by category and sentiment during Bronze→Silver cleansing, routing regulatory-relevant ones for review.
2. **Structuring pre-screen** — flag sub-threshold cash transaction patterns ($8K–$9.9K band) as a data-quality annotation before the SAR rules engine runs.
3. **Address standardization** — normalize patron addresses from legacy systems during migration dataflows.
4. **Game-name normalization** — map inconsistent vendor machine names to the canonical game dimension.

For heavier, governed AI enrichment at scale, see the AI Functions compliance notebook pattern (`notebooks/gold/17_gold_ai_functions_compliance.py`) — Prompt Transform is the low-code entry point; AI Functions in notebooks are the code-first equivalent.

---

## 💰 Capacity & Metering

- Prompt operations incur Fabric AI Functions charges, reported under the operation name **AI Functions** (data preview and run operations both count).
- Cost scales with rows processed and prompt complexity; prototype on a sample query before running against full tables.
- Prerequisites to remember: Dataflow Gen2 (CI/CD), no VNet data gateway, privacy levels set for any other sources in the query.
- For high-volume, repeatable enrichment, compare against running the same logic once in Spark and persisting the result — AI per-row billing adds up on large fact tables.

---

## ⚠️ Considerations

| Consideration | Detail |
|---------------|--------|
| **Non-determinism** | AI-generated results can vary run-to-run; persist outputs to a destination rather than re-running against live sources |
| **Data processed by AI service** | Prompt content and row values are processed by the AI service — confirm this fits your data-classification policy (see [Outbound Access Protection](../best-practices/outbound-access-protection.md)) |
| **Review before production** | Treat generated steps like any code change: review, test on samples, then promote via [CI/CD](../best-practices/fabric-cicd-deployment.md) |
| **PII** | Mask or exclude PII columns from prompts where possible; see the POC's PII hashing conventions |

---

## 🔗 Related Documents

- [Dataflow Gen2](dataflow-gen2.md) — The low-code ETL engine hosting the Prompt Transform
- [AI Copilot Configuration](ai-copilot-configuration.md) — Tenant/capacity settings for AI features
- [Prompt Engineering for Fabric](prompt-engineering-fabric.md) — Writing effective prompts for Fabric AI surfaces
- [Copy Job CDC](copy-job-cdc.md) — Managed incremental ingestion feeding your dataflows
- [Capacity Planning & Cost Optimization](../best-practices/capacity-planning-cost-optimization.md) — AI meter consumption in capacity reporting

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, Data Factory
> - **Classification**: Internal
> - **Next Review**: 2026-11-22
