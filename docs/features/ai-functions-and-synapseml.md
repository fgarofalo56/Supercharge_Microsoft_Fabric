---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — AI Functions, SynapseML and Foundry Tools in Fabric
type: feature
---
# 🤖 AI Functions, SynapseML and Foundry Tools in Fabric

<div align="center" markdown>

**One-Line LLM Transformations on DataFrames, Distributed ML in Spark, and Prebuilt AI Models Billed on Fabric Capacity**

![Category](https://img.shields.io/badge/Category-AI_%26_ML-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

Fabric offers three ways to apply AI to data inside notebooks and pipelines:

| Option | What it is | Best for |
|---|---|---|
| **AI Functions** | One-line, LLM-powered transformations (`ai.classify`, `ai.extract`, `ai.summarize`, `ai.translate`, `ai.embed` and more) on pandas or PySpark DataFrames, with high concurrency by default | The simplest path for text and, in preview, file (image, PDF, text) enrichment |
| **SynapseML** | Open-source distributed ML library pre-installed in Fabric PySpark runtimes (OpenAI, anomaly detection, text analytics and more) | Spark-scale ML pipelines and cognitive-service style calls |
| **Foundry Tools in Fabric** | Prebuilt models (Azure OpenAI, Text Analytics, Translator) authenticated with your Fabric identity and billed on Fabric capacity, plus bring-your-own-key for other tools | Calling Azure AI capabilities without provisioning separate resources |

Learn recommends AI Functions as the simplest starting point.

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Stage labels below come from the specific Microsoft Learn article for each capability, verified **2026-12-04**. Commercial documentation does not establish GCC or FedRAMP availability.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| AI Functions multimodal input (images, PDFs, text files; `aifunc.load`, `aifunc.list_file_paths`, `ai.infer_schema`) | **Public preview** | [Multimodal input with AI Functions](https://learn.microsoft.com/fabric/data-science/ai-functions/multimodal-overview) | Files up to 50 MB; jpg, jpeg, png, static gif, webp, pdf and text types; Office formats not supported; uses the `responses` API |
| AI Functions (text) | Specific article carries no preview banner; the release-status page lists AI functions as Preview | [AI Functions overview](https://learn.microsoft.com/fabric/data-science/ai-functions/overview) | See conflict note below; Fabric capacity and Copilot/AI billing meter |
| SynapseML in Fabric Spark runtimes | **GA** | [What is SynapseML?](https://learn.microsoft.com/fabric/data-science/synapse-overview) | Pre-installed in Fabric PySpark runtimes |
| Foundry Tools in Fabric (prebuilt Azure OpenAI, Text Analytics, Translator) and BYOK | **Public preview** | [Foundry Tools in Fabric](https://learn.microsoft.com/fabric/data-science/ai-services/ai-services-overview) | Limited tool set; listed regions; models `gpt-5.1` and `gpt-5-mini`, `text-embedding-ada-002` |

**Conflict note (2026-12-04):** [Release status of AI and Copilot experiences in Fabric](https://learn.microsoft.com/fabric/fundamentals/copilot-ai-feature-state) lists "Data agent, AI functions, AI services" together as Preview, while the data agent concepts article states generally available. Only multimodal AI Functions and Foundry Tools in Fabric carry their own preview banners. This page therefore labels text AI Functions "no preview banner on the specific article; release-status page says Preview" instead of asserting one stage.

Hands-on walkthrough: [Data science and AI functions](../tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md) (created by the tutorial lanes).

## 🔐 Prerequisites and Permissions

- A Fabric capacity (AI Functions share the prerequisites in the [AI Functions overview](https://learn.microsoft.com/fabric/data-science/ai-functions/overview#prerequisites)), with Copilot and Azure OpenAI tenant settings enabled and, outside the US and EU, the cross-geo processing setting.
- A notebook (Python or PySpark) with a lakehouse attached for file inputs.
- Permission to read the files or tables you process. AI calls run under your Fabric identity for prebuilt models; BYOK uses your own key (store it in a secret store, never in code).
- **No PII.** Treat prompts and file content as data sent to a model. Use synthetic or masked data in demos and review each tenant's data-residency settings before enabling external or model calls. Calls on this page are illustrative and opt-in.

## ⚙️ How It Works

```mermaid
flowchart LR
    FILES["Files in a lakehouse<br/>(images, PDF, text)"] --> LIST["aifunc.list_file_paths /<br/>aifunc.load"]
    LIST --> DF["pandas or PySpark DataFrame"]
    DF --> AIF["ai.* functions<br/>(classify, extract, summarize ...)"]
    AIF --> MODEL["Foundry Tools model<br/>billed on Fabric capacity"]
    MODEL --> OUT["Structured result columns"]
```

AI Functions batch requests with high concurrency. Prebuilt model usage is reported on the **Copilot and AI** meter (AI Functions and AI Services appear as separate operations in the Capacity Metrics app since 2026-03-17), separately from the Spark compute that runs the notebook.

## 🛠️ Configuration Steps

### Multimodal AI Functions (preview)

The code below follows the official multimodal article. Replace the folder with a lakehouse path that contains **synthetic** documents.

```python
# This code uses AI. Always review output for mistakes.
folder_path = "/lakehouse/default/Files/synthetic_documents"  # pandas
# PySpark: folder_path = "Files/synthetic_documents"

# List the files, then classify each one
file_path_series = aifunc.list_file_paths(folder_path)
df = pd.DataFrame({"file_path": file_path_series}).reset_index(drop=True)

df["category"] = df["file_path"].ai.classify(
    "Invoice", "Report", "Other",
    column_type="path",
)
display(df)
```

To let the model propose a structure, call `df["file_path"].ai.infer_schema(column_type="path")` and pass the returned labels to `ai.extract`. For PySpark use `input_col="file_path", input_col_type="path"`.

### SynapseML

SynapseML is pre-installed in Fabric PySpark runtimes, so no `%pip install` is required for the default runtime. Use the [SynapseML overview](https://learn.microsoft.com/fabric/data-science/synapse-overview) and the Azure OpenAI with SynapseML how-to for current class names and parameters instead of copying code from older blog posts.

### Foundry Tools in Fabric and BYOK

1. Use the prebuilt models first: they authenticate with your Fabric identity and bill to your capacity (REST API, OpenAI Python SDK, SynapseML and AI Functions are all supported entry points).
2. For tools the prebuilt set does not cover, provision the resource in Azure and follow [Foundry Tools in SynapseML with bring your own key](https://learn.microsoft.com/fabric/data-science/ai-services/ai-services-in-synapseml-bring-your-own-key).

## ⚠️ Limitations

- Multimodal AI Functions: 50 MB per file; Office formats must be converted (docx and pptx to PDF, xlsx to CSV); do not set `api_type` to `chat_completions` for file-path inputs.
- Foundry Tools in Fabric is a limited tool set in listed regions; the Translator `2026-06-06` API's translate operation is not available through the prebuilt endpoint.
- AI output can be wrong. Use the AI Functions evaluation notebooks (LLM-as-a-judge) before promoting results.

## 💰 Cost Considerations

| Item | Rate (verified 2026-12-04, subject to change) |
|---|---|
| `gpt-5.1` | 42.02 CU seconds per 1,000 input tokens; 336.13 per 1,000 output tokens |
| `gpt-5-mini` | 8.40 CU seconds per 1,000 input tokens; 67.23 per 1,000 output tokens |
| `text-embedding-ada-002` | 3.36 CU seconds per 1,000 input tokens |
| Text Analytics | 33,613.45 CU seconds per 1,000 text records (summarization 67,226.89) |
| Translator | 336,134.45 CU seconds per 1M characters |

Spark compute for the notebook is billed separately. See [Billing for AI Functions](https://learn.microsoft.com/fabric/data-science/ai-functions/billing).

## 🔗 Related Documents

- [Data Agents](data-agents.md) -- conversational Q&A over governed data
- [RAG Patterns Deep Dive](rag-patterns-deep-dive.md) -- embeddings and retrieval patterns
- [Eventhouse Vector Database](eventhouse-vector-database.md) -- vector search in KQL
- [AutoML and Model Endpoints](automl-model-endpoints.md) -- classic ML on Fabric
- [AI Copilot Configuration](ai-copilot-configuration.md) -- tenant settings for Copilot and AI features

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
