---
title: Use Cases
description: Industry-specific analytics use cases built on Microsoft Fabric
hero: assets/heroes/use-cases.svg
hero_alt: "Industry Use Cases — Applied analytics for healthcare, finance, retail, manufacturing, and federal"
---
# Use Cases

Real-world analytics scenarios demonstrating Microsoft Fabric capabilities across federal agencies, regulated industries, and enterprise domains.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy casino
    python -m scripts.demo_deploy validate casino
    python -m scripts.demo_deploy local-run casino
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Casino Floor Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 18 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `dim_date`, `dim_machine`, `gold_slot_performance`, `gold_player_360`, `gold_compliance_reporting`, `gold_table_analytics`, `gold_financial_summary`, a report, and a published Data Agent. The report has four pages: Overview, Players, Why and Worklist.

    Every use case below deploys the same way (`python -m scripts.demo_deploy list`).

## Federal & Government

<div class="grid cards" markdown>

-   :material-gavel:{ .lg .middle } __Federal Justice Analytics__

    ---

    DOJ case management, sentencing analytics, and justice system data pipelines.

    [:octicons-arrow-right-24: Justice analytics](federal-justice-analytics.md)

-   :material-scale-balance:{ .lg .middle } __Antitrust Analytics__

    ---

    Market concentration analysis, merger review, and competitive intelligence.

    [:octicons-arrow-right-24: Antitrust analytics](antitrust-analytics.md)

-   :material-airplane:{ .lg .middle } __Transportation Safety__

    ---

    DOT/FAA safety analytics, incident tracking, and compliance reporting.

    [:octicons-arrow-right-24: Transportation safety](transportation-safety-analytics.md)

-   :material-sprout:{ .lg .middle } __Agricultural Analytics__

    ---

    USDA crop production, food safety, and agricultural market analysis.

    [:octicons-arrow-right-24: Agricultural analytics](agricultural-analytics.md)

-   :material-store:{ .lg .middle } __Small Business Lending__

    ---

    SBA loan analytics, lending patterns, and economic impact analysis.

    [:octicons-arrow-right-24: Lending analytics](small-business-lending-analytics.md)

-   :material-weather-partly-cloudy:{ .lg .middle } __Weather & Climate__

    ---

    NOAA weather data, climate modeling, and environmental forecasting.

    [:octicons-arrow-right-24: Weather analytics](weather-climate-analytics.md)

-   :material-leaf:{ .lg .middle } __Environmental Compliance__

    ---

    EPA monitoring, emissions tracking, and environmental regulatory reporting.

    [:octicons-arrow-right-24: Environmental analytics](environmental-compliance-analytics.md)

-   :material-pine-tree:{ .lg .middle } __Natural Resources__

    ---

    DOI resource management, land use analytics, and conservation tracking.

    [:octicons-arrow-right-24: Natural resources](natural-resources-analytics.md)

-   :material-hospital:{ .lg .middle } __Tribal Health__

    ---

    HIPAA-compliant tribal healthcare analytics with 42 CFR Part 2 protections.

    [:octicons-arrow-right-24: Tribal health](tribal-health-analytics.md)

-   :material-flag-variant:{ .lg .middle } __VA Mission Showcase__

    ---

    31 synthetic Veterans-mission use cases across benefits, health, memorial and enterprise domains, with AI flagships and real-time IT operations.

    [:octicons-arrow-right-24: VA Mission](va/index.md)

</div>

## Cross-Industry

<div class="grid cards" markdown>

-   :material-heart-pulse:{ .lg .middle } __Commercial Healthcare__

    ---

    Healthcare operations, clinical analytics, and patient outcome tracking.

    [:octicons-arrow-right-24: Healthcare ops](commercial-healthcare-operations.md)

-   :material-flash:{ .lg .middle } __Energy Grid Analytics__

    ---

    Power grid monitoring, demand forecasting, and renewable integration.

    [:octicons-arrow-right-24: Energy analytics](energy-grid-analytics.md)

-   :material-credit-card:{ .lg .middle } __Financial Fraud Detection__

    ---

    Transaction monitoring, anomaly detection, and fraud prevention patterns.

    [:octicons-arrow-right-24: Fraud detection](financial-fraud-detection.md)

-   :material-shield-check:{ .lg .middle } __Insurance Claims__

    ---

    Claims processing analytics, risk assessment, and actuarial analysis.

    [:octicons-arrow-right-24: Insurance analytics](insurance-claims-analytics.md)

-   :material-factory:{ .lg .middle } __Manufacturing Predictive Maintenance__

    ---

    IoT sensor analytics, equipment health monitoring, and failure prediction.

    [:octicons-arrow-right-24: Predictive maintenance](manufacturing-predictive-maintenance.md)

-   :material-television:{ .lg .middle } __Media Audience Analytics__

    ---

    Audience measurement, content performance, and engagement analytics.

    [:octicons-arrow-right-24: Media analytics](media-audience-analytics.md)

-   :material-pill:{ .lg .middle } __Pharma Clinical Trials__

    ---

    Clinical trial data management, regulatory submission, and safety monitoring.

    [:octicons-arrow-right-24: Clinical trials](pharma-clinical-trials.md)

-   :material-cart:{ .lg .middle } __Retail Demand Forecasting__

    ---

    Demand prediction, inventory optimization, and supply chain analytics.

    [:octicons-arrow-right-24: Retail analytics](retail-demand-forecasting.md)

-   :material-database-sync:{ .lg .middle } __SAP Sales & Finance Migration__

    ---

    Rebuilding HANA calculation views on Fabric: currency conversion, GL hierarchy and a Direct Lake report.

    [:octicons-arrow-right-24: SAP migration](sap-sales-finance-migration.md)

-   :material-cellphone-link:{ .lg .middle } __Telecom Churn & Network__

    ---

    Customer churn prediction, network performance, and service analytics.

    [:octicons-arrow-right-24: Telecom analytics](telecom-churn-network.md)

</div>

## Governance

<div class="grid cards" markdown>

-   :material-shield-lock:{ .lg .middle } __Public Health Safe Sharing__

    ---

    A fictional health reporting program built twice from synthetic data: a governed, aggregate-only model, and a deliberately over-wide anti-pattern model that exists to be found by the local exposure scanner. Simulated locally, then partly run live in a demo tenant; see [Live evidence](governance/public-health-safe-sharing.md#live-evidence-2026-12-14).

    [:octicons-arrow-right-24: Safe sharing](governance/public-health-safe-sharing.md)

</div>

## Reference

<div class="grid cards" markdown>

-   :material-bookshelf:{ .lg .middle } __Published References__

    ---

    Academic papers, industry reports, and official documentation supporting these use cases.

    [:octicons-arrow-right-24: References](references/README.md)

</div>
