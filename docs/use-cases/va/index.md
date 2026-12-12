---
hero: assets/heroes/healthcare.svg
hero_alt: VA Mission Showcase
type: feature
---
# VA Mission Showcase

!!! warning "Synthetic data only"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

All data is synthetic.

Thirty-one synthetic use cases across six domains, built on Microsoft Fabric: generators, medallion notebooks, `demo_deploy` manifests, AI flagships (Document Intelligence, a Foundry benefits assistant, data agents), a real-time IT operations demo, and governance guidance. Twelve are flagships; the rest are long tail.

## Domain map

```mermaid
flowchart LR
    VA[VA Mission Showcase]
    VA --> D0[AI Agents]
    D0 --> benefits_assistant["Benefits Assistant with Grounded RAG"]
    D0 --> claims_document_intelligence["Claims Document Intelligence"]
    D0 --> executive_copilot["One Data Agent over Flagship Gold"]
    VA --> D1[Benefits]
    D1 --> appeals["Decision Reviews and Appeals"]
    D1 --> disability_claims_backlog["Disability Claims Backlog Analytics"]
    D1 --> gi_bill_education["GI Bill Education Benefits Analytics"]
    D1 --> home_loans["Home Loan Guaranty"]
    D1 --> insurance["Life Insurance"]
    D1 --> pension_survivors["Pension and Survivor Benefits"]
    D1 --> vre["Readiness and Employment"]
    VA --> D2[Health Access]
    D2 --> caregivers["Caregiver Support"]
    D2 --> community_care["Community Care"]
    D2 --> ehr_golive_ops["EHR Go-Live Operations"]
    D2 --> health_access_wait_times["Access and Wait Times"]
    D2 --> pharmacy_opioid_safety["Pharmacy and Opioid Safety"]
    D2 --> telehealth["Telehealth"]
    VA --> D3[Health Programs]
    D3 --> homelessness_hud_vash["Homelessness and HUD-VASH-style Housing"]
    D3 --> long_term_care["Long-Term Care"]
    D3 --> pact_act_toxic_exposure["PACT Act Toxic Exposure Screening"]
    D3 --> population_health_synthea["Population Health on Synthea"]
    D3 --> suicide_prevention["Suicide Prevention Program Aggregates"]
    D3 --> women_veterans["Women Veterans Health"]
    VA --> D4[Memorial]
    D4 --> cemetery_operations["Cemetery Operations"]
    D4 --> gravesite_locator["Gravesite Locator Analytics"]
    D4 --> memorial_benefits["Burial and Memorial Benefits"]
    VA --> D5[Enterprise]
    D5 --> acquisition_supply_chain["Acquisition and Supply Chain Analytics"]
    D5 --> budget_execution["Budget Execution"]
    D5 --> it_ops_realtime["Real-Time IT Operations Monitoring"]
    D5 --> oig_improper_payments["Improper Payment Analytics"]
    D5 --> veteran_population_demand["Veteran Population and Demand Analytics"]
    D5 --> workforce_hr["Workforce and HR Analytics"]
```

## All use cases

Manifest-backed use cases deploy into shared `VA - <Domain>` workspaces. Validate a whole domain with `python -m scripts.demo_deploy validate --workspace "VA - Benefits"`; see the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md).

| Use case | Domain / workspace | Tier | How to run |
|---|---|---|---|
| [Claims Document Intelligence](claims-document-intelligence.md) | VA - AI Agents | Flagship | `python -m scripts.demo_deploy deploy va-claims-document-intelligence` |
| [Benefits Assistant with Grounded RAG](benefits-assistant.md) | VA - AI Agents | Flagship | Foundry agent; scripts in `scripts/va_ai/` (see doc) |
| [Disability Claims Backlog Analytics](disability-claims-backlog.md) | VA - Benefits | Flagship | `python -m scripts.demo_deploy deploy va-disability-claims-backlog` |
| [GI Bill Education Benefits Analytics](gi-bill-education.md) | VA - Benefits | Flagship | `python -m scripts.demo_deploy deploy va-gi-bill-education` |
| [Health Access: Access and Wait Times](health-access-wait-times.md) | VA - Health Access | Flagship | `python -m scripts.demo_deploy deploy va-health-access-wait-times` |
| [Health Access: Community Care](community-care.md) | VA - Health Access | Flagship | `python -m scripts.demo_deploy deploy va-community-care` |
| [PACT Act Toxic Exposure Screening](pact-act-toxic-exposure.md) | VA - Health Programs | Flagship | `python -m scripts.demo_deploy deploy va-pact-act-toxic-exposure` |
| [Homelessness and HUD-VASH-style Housing](homelessness-hud-vash.md) | VA - Health Programs | Flagship | `python -m scripts.demo_deploy deploy va-homelessness-hud-vash` |
| [Population Health on Synthea](population-health-synthea.md) | VA - Health Programs | Flagship | `python -m scripts.demo_deploy deploy va-population-health-synthea` |
| [Cemetery Operations](cemetery-operations.md) | VA - Memorial | Flagship | `python -m scripts.demo_deploy deploy va-cemetery-operations` |
| [Budget Execution](budget-execution.md) | VA - Enterprise | Flagship | `python -m scripts.demo_deploy deploy va-budget-execution` |
| [Real-Time IT Operations Monitoring](it-ops-realtime.md) | VA - Enterprise | Flagship | Event Hub producer plus Eventstream, Eventhouse and Activator (see doc) |
| [Acquisition and Supply Chain Analytics](acquisition-supply-chain.md) | VA - Enterprise | Long tail | Local-run or deploy on request (`va-acquisition-supply-chain`) |
| [Benefits: Decision Reviews and Appeals](appeals.md) | VA - Benefits | Long tail | Local-run or deploy on request (`va-appeals`) |
| [Health Access: Caregiver Support](caregivers.md) | VA - Health Access | Long tail | Local-run or deploy on request (`va-caregivers`) |
| [Health Access: EHR Go-Live Operations](ehr-golive-ops.md) | VA - Health Access | Long tail | Local-run or deploy on request (`va-ehr-golive-ops`) |
| [Executive Copilot: One Data Agent over Flagship Gold](executive-copilot.md) | VA - AI Agents | Long tail | Data agent over four flagships (see doc) |
| [Platform Showcase: Act from the Report, OneLake Security, Ontology, Zero-Copy Mirroring](platform-showcase.md) | VA - Benefits, Health Access, AI Agents | Cross-cutting | `python -m scripts.va_platform.deploy_claims_actions` and `deploy_dbx_appeals` (dry run first; `--apply` to execute) |
| [Memorial: Gravesite Locator Analytics](gravesite-locator.md) | VA - Memorial | Long tail | Local-run or deploy on request (`va-gravesite-locator`) |
| [Benefits: Home Loan Guaranty](home-loans.md) | VA - Benefits | Long tail | Local-run or deploy on request (`va-home-loans`) |
| [Benefits: Life Insurance](insurance.md) | VA - Benefits | Long tail | Local-run or deploy on request (`va-insurance`) |
| [Health Programs: Long-Term Care](long-term-care.md) | VA - Health Programs | Long tail | Local-run or deploy on request (`va-long-term-care`) |
| [Memorial: Burial and Memorial Benefits](memorial-benefits.md) | VA - Memorial | Long tail | Local-run or deploy on request (`va-memorial-benefits`) |
| [Improper Payment Analytics](oig-improper-payments.md) | VA - Enterprise | Long tail | Local-run or deploy on request (`va-oig-improper-payments`) |
| [Benefits: Pension and Survivor Benefits](pension-survivors.md) | VA - Benefits | Long tail | Local-run or deploy on request (`va-pension-survivors`) |
| [Health Access: Pharmacy and Opioid Safety](pharmacy-opioid-safety.md) | VA - Health Access | Long tail | Local-run or deploy on request (`va-pharmacy-opioid-safety`) |
| [Health Programs: Suicide Prevention Program Aggregates](suicide-prevention.md) | VA - Health Programs | Long tail | Local-run or deploy on request (`va-suicide-prevention`) |
| [Health Access: Telehealth](telehealth.md) | VA - Health Access | Long tail | Local-run or deploy on request (`va-telehealth`) |
| [Veteran Population and Demand Analytics](veteran-population-demand.md) | VA - Enterprise | Long tail | Local-run or deploy on request (`va-veteran-population-demand`) |
| [Benefits: Readiness and Employment](vre.md) | VA - Benefits | Long tail | Local-run or deploy on request (`va-vre`) |
| [Health Programs: Women Veterans Health](women-veterans.md) | VA - Health Programs | Long tail | Local-run or deploy on request (`va-women-veterans`) |
| [Workforce and HR Analytics](workforce-hr.md) | VA - Enterprise | Long tail | Local-run or deploy on request (`va-workforce-hr`) |

## Cross-cutting

- [Governance and data marketplace](governance-marketplace.md)
- [Executive copilot](executive-copilot.md)
