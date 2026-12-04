---
hero: assets/heroes/healthcare.svg
hero_alt: Grounded benefits assistant combining policy search and claims data for a federal benefits agency
type: feature
---
# Benefits Assistant with Grounded RAG (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The policy documents, form names ("Sample Form 21-X..."), processing targets, and amounts in this demo are invented. Nothing here describes real VA benefits, eligibility rules, or processing times, and the assistant must never be used to give real benefits advice.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in (Entra only; no keys are used anywhere)
    az login

    # 2. Generate the synthetic policy corpus (documents + ground-truth facts)
    python data_generation/generate.py --dataset va_benefitsqa

    # 3. Preview the index JSON and chunk counts (no network)
    python scripts/va_ai/build_search_index.py --dry-run

    # 4. Build the AI Search index (chunk, embed with va-embed, push, smoke query)
    export AOAI_ENDPOINT=https://<your-aoai-account>.cognitiveservices.azure.com/
    export AOAI_EMBED_DEPLOYMENT=va-embed
    export SEARCH_ENDPOINT=https://<your-search-service>.search.windows.net
    python scripts/va_ai/build_search_index.py

    # 5. Create the Foundry agent with the Azure AI Search tool
    export FOUNDRY_PROJECT_ENDPOINT=https://<account>.services.ai.azure.com/api/projects/<project>
    export FOUNDRY_RESOURCE_GROUP=<resource-group>
    python scripts/va_ai/create_foundry_agent.py
    #    Later, once the claims data agent is published and a Fabric connection exists:
    python scripts/va_ai/create_foundry_agent.py --fabric-connection <connection-name>

    # 6. Rehearse
    python scripts/va_ai/ask_agent.py --all
    ```
    **Prerequisite:** the identity of the Foundry account must hold *Search Index Data Reader* and *Search Service Contributor* on the search service, and the search service's managed identity must hold *Cognitive Services OpenAI User* on the Azure OpenAI account so the index vectorizer can embed queries. Scripts use `DefaultAzureCredential` and never print tokens.

## Executive Summary

Benefits organizations publish a great deal of guidance: eligibility rules, form instructions, claim-process steps, and appeal options. People who need an answer, whether beneficiaries or the staff who help them, rarely want a 40-page guide. They want a correct answer with a pointer to where it came from. A chat assistant can deliver that experience, but only if every answer is grounded in approved content. An assistant that answers from model memory is a liability in a benefits setting.

This showcase builds a grounded benefits assistant on Microsoft Foundry and Azure AI Search. A synthetic corpus of 40 policy documents is chunked, embedded, and pushed into an Azure AI Search index that supports keyword, vector, and semantic ranking in one hybrid query. A Foundry agent uses the Azure AI Search tool to retrieve policy text, and, once the claims data agent from the Fabric showcase is published, a Fabric data agent tool to answer numeric questions such as "how many claims were completed last month in the Southeast?" The agent is instructed to answer only from what it retrieved, to cite the document title for every policy statement, and to say it does not know when retrieval comes back empty.

What the audience sees in a ten-minute walkthrough:

1. A policy question answered with a specific, checkable number and the document title as the citation.
2. The same question with the retrieved chunk shown, proving the answer is a quote and not a guess.
3. A question outside the corpus, answered with "I don't know" and a pointer to a fictional advisor.
4. A data question that is routed to the Fabric data agent instead of the policy index (when that tool is attached).

| Attribute | Detail |
|-----------|--------|
| **Domain** | Federal benefits guidance (synthetic) |
| **Corpus** | 40 invented documents: guides, eligibility FAQs, claim-process steps, appeal options, checklists, tips |
| **Ground truth** | Q/A facts table (question, expected answer substring, source `doc_id`) for rehearsal |
| **Index** | `va-benefits-policy` on Azure AI Search, 3072-dimension HNSW vectors, integrated `azureOpenAI` vectorizer, semantic ranker |
| **Embeddings** | Azure OpenAI deployment `va-embed` (text-embedding-3-large) |
| **Agent** | Foundry agent `va-benefits-assistant` on the `gpt-5.2-chat` deployment |
| **Tools** | Azure AI Search tool; optional Fabric data agent tool |
| **Auth** | Microsoft Entra ID throughout; local (key) authentication is disabled on the model account |

---

## Architecture

```mermaid
flowchart LR
    C["Synthetic policy corpus<br/>policy_corpus.py<br/>40 documents + facts"] --> K["Chunk + embed<br/>~800-token chunks<br/>va-embed (3072-d)"]
    K --> S["Azure AI Search<br/>va-benefits-policy<br/>HNSW + azureOpenAI vectorizer<br/>+ semantic ranker"]
    S --> A["Foundry agent<br/>va-benefits-assistant<br/>Azure AI Search tool"]
    F["Fabric data agent<br/>(claims lakehouse)"] -.-> A
    A --> U["User<br/>(Foundry playground / app)"]
    CS["Copilot Studio fallback<br/>AI Search knowledge + Fabric data agent"] -.-> U
```

The dashed paths are optional: the Fabric data agent tool is attached with a flag once the claims data agent exists, and the Copilot Studio path is the documented fallback if the Foundry agent surface is unavailable in a given tenant.

### Push model, not an indexer

Many Azure AI Search tutorials point an indexer at a blob container and let integrated vectorization chunk and embed during ingestion. This demo uses the **push model** instead. In the environment this showcase was built in, a tenant policy forces public network access off on every storage account, so an indexer data source reachable from a developer laptop is not possible. The script therefore chunks locally, calls the embedding deployment over REST, and uploads documents with their vectors through the Search REST API.

The index still defines an `azureOpenAI` **vectorizer** on the vector field. That keeps *query-time* vectorization integrated: a client sends the user's text and the service embeds it with the same `va-embed` deployment, so callers never manage embeddings or risk a model mismatch between indexing and querying. Learn more in [integrated vectorization](https://learn.microsoft.com/azure/search/vector-search-integrated-vectorization) and [how to configure a vectorizer](https://learn.microsoft.com/azure/search/vector-search-how-to-configure-vectorizer).

### Why hybrid plus semantic ranking

Policy questions mix exact terms ("Sample Form 21-X14", a day count) with paraphrased intent ("how long do I have to challenge a decision"). Keyword search wins on the first, vectors win on the second. A hybrid query runs both and fuses the results, and the semantic ranker re-orders the top results with a language model that reads each candidate. The agent's Azure AI Search tool is configured with the `vector_semantic_hybrid` query type so it gets this behaviour by default.

---

## Implementation

### The synthetic corpus

`data_generation/generators/va/policy_corpus.py` follows the VA registry contract and is deterministic for a given seed. Six benefit areas (disability compensation, education, home loan guaranty, health care enrollment, pension, burial and memorial) each produce six document types: an overview guide, an eligibility FAQ, a claim-process steps document, appeal options, a document checklist, and a tips page. Four general documents (glossary, contact options, accessibility, records retention) bring the total to 40.

Every body starts with `Sample – synthetic policy text` and ends with the demo disclaimer. Numbers are invented from the seed (processing targets, upload limits, response windows) and form names use a clearly fictional pattern. A second table holds ground-truth facts: each row carries a question, the answer substring that must appear, and the `doc_id` that contains it. A unit test verifies every expected answer actually appears in its document.

```bash
python data_generation/generate.py --dataset va_benefitsqa
```

To get the documents as markdown files, for example to upload to a Copilot Studio knowledge source, call `policy_corpus.write_markdown(out_dir, seed)`.

### Index schema

`scripts/va_ai/build_search_index.py` creates or updates the index `va-benefits-policy`. It never lists, alters, or deletes any other index.

| Field | Type | Purpose |
|-------|------|---------|
| `id` | `Edm.String` (key) | `<doc_id>-<chunk number>` |
| `doc_id` | `Edm.String`, filterable | Joins back to the facts table |
| `title` | `Edm.String`, searchable | Document title; used as the semantic title field |
| `category` | `Edm.String`, searchable, filterable, facetable | Benefit area |
| `chunk` | `Edm.String`, searchable | Chunk text; the semantic content field |
| `source` | `Edm.String`, retrievable | Citation label (the document title) |
| `chunk_vector` | `Collection(Edm.Single)`, 3072 dimensions | HNSW (cosine) via profile `va-vector-profile` |

The vector profile references the vectorizer, which points at the Azure OpenAI account and the `va-embed` deployment:

```json
{
  "name": "va-embed-vectorizer",
  "kind": "azureOpenAI",
  "azureOpenAIParameters": {
    "resourceUri": "https://<aoai-account>.cognitiveservices.azure.com",
    "deploymentId": "va-embed",
    "modelName": "text-embedding-3-large"
  }
}
```

No `apiKey` is set, so the search service authenticates to Azure OpenAI with its system-assigned managed identity. A semantic configuration named `va-semantic` prioritizes `title`, `chunk`, and `category`.

### Chunking and upload

The chunker is a simple word-window splitter: 600 words per chunk (roughly 800 tokens) with an 80-word overlap. The synthetic documents are short, so most produce a single chunk, but the splitter is exercised by unit tests so the same script works unchanged on a real corpus. Embeddings are requested in batches of 16 against `/openai/deployments/va-embed/embeddings?api-version=2024-10-21` with an Entra token for `https://cognitiveservices.azure.com`. Documents are uploaded with `mergeOrUpload`, so rerunning the script is idempotent. The script finishes with a smoke query: the question text goes in both the keyword `search` parameter and a `text` vector query (embedded by the service-side vectorizer), with `queryType` set to `semantic`.

### Agent configuration

`scripts/va_ai/create_foundry_agent.py` uses plain REST with an Entra token for `https://ai.azure.com/.default`, so no SDK dependency is added to the repository.

1. **Project connection.** It looks for a project connection named `va-search-connection`. If missing, it creates one through Azure Resource Manager with `category: CognitiveSearch` and `authType: AAD`, so no keys are stored.
2. **Agent version.** It posts a prompt-agent definition to `agents/va-benefits-assistant/versions` with model `gpt-5.2-chat`, the instructions below, and the Azure AI Search tool bound to the index with `vector_semantic_hybrid` and `top_k` 5. Each run creates a new version, so the script doubles as "update".
3. **Claims data through Fabric IQ.** `--fabric-iq <workspace-id> <data-agent-id>` attaches the published claims backlog data agent through the **Fabric IQ** tool (`fabric_iq_preview`). The script creates or updates a project connection, `va-claims-fabric-iq`, with `category: RemoteTool`, `authType: UserEntraToken` and the Power BI API audience, pointing at the data agent's MCP endpoint (`https://api.fabric.microsoft.com/v1/mcp/workspaces/<ws>/dataagents/<agent>/agent`). The tool is set to `require_approval: never`: it only runs read-only queries, and without that setting every call stops at an approval request and the agent returns no answer. Calls run as the signed-in user (on-behalf-of), so each presenter needs read access to the data agent and its lakehouse. No key or secret is stored.

!!! note "Why Fabric IQ and not the Fabric data agent tool"
    The older Foundry `fabric_dataagent_preview` tool was retired on 6 November 2026. Microsoft's migration path is the Fabric IQ tool, which reaches the same published data agent through its MCP endpoint. See [Connect agents to Microsoft Fabric with Fabric IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/fabric-iq).

The instructions carry the disclaimer verbatim and three behavioural rules:

- Answer only from retrieved policy text or the data tool; otherwise say you don't know.
- Cite sources with document titles for every policy statement.
- Say when a number came from the claims data, and never request or repeat personal information.

Reference: [Azure AI Search tool](https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/azure-ai-search) and [Fabric IQ tool](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/fabric-iq).

---

## Rehearsal Questions

`scripts/va_ai/ask_agent.py --all` runs three questions through the agent's Responses endpoint and writes a markdown transcript (default `temp/va-showcase/evidence/va-benefits-assistant/ask_agent.md`).

| # | Type | Question (from the facts table or fixed) | Expected |
|---|------|-------------------------------------------|----------|
| 1 | Policy | What is the demo processing target for a complete disability compensation request? | The invented day count from the facts table, cited to "Sample Guide: Disability Compensation Overview" |
| 2 | Policy | What is the demo review target for a home loan guaranty appeal? | The invented day count, cited to "Sample Appeal Options: Home Loan Guaranty" |
| 3 | Data | How many claims are pending and how many are in the backlog right now, by processing center? | Pending and backlog counts for all 12 processing centers from the claims data agent, matching the gold table; skipped with a notice when the Fabric IQ tool is not attached |

For the two policy questions the script checks two things: that the expected answer substring appears in the response, and that the source document title appears in the citations or the answer text. Because the facts are regenerated from the seed, the expected values are always consistent with the indexed documents. If you change the seed, rebuild the index.

Good follow-ups for a live session: ask something the corpus does not contain (for example about a benefit that is not modelled) and show the assistant declining; ask which form starts a pension request and show the invented form name; ask for a number and click through to the cited document.

---

## Responsible AI and Grounding

Benefits guidance is a high-stakes domain even in a demo, so the design leans on a few concrete controls rather than slogans.

- **Grounding by construction.** The instructions restrict the agent to retrieved text and tool output. Retrieval returns the top five chunks with their titles, and the agent must cite them. The rehearsal script turns that into a repeatable check against known facts.
- **Honest refusal.** The agent is told to say it does not know when retrieval is empty or off-topic. Test this deliberately before presenting; a grounded agent that never refuses is probably not grounded.
- **No personal data.** The corpus is synthetic and the agent is instructed never to ask for or repeat personal information. Do not paste real beneficiary details into the playground.
- **Transparent identity.** Every first answer starts with the disclaimer, so a screenshot cannot be mistaken for official guidance.
- **Least privilege and no keys.** Entra authentication is used from the laptop to Search, Azure OpenAI, and Foundry. The search service reaches Azure OpenAI through its managed identity, and the Foundry project reaches Search through a keyless connection.
- **Identity passthrough for data.** The Fabric data agent tool runs queries as the signed-in user, so row- and object-level security in Fabric still applies to the chat experience.
- **Evaluate before you trust.** The facts table is a starter regression set. For anything beyond a demo, add groundedness and relevance evaluators, red-team prompts, and content-safety filters, and review the [Responsible AI framework](../../best-practices/responsible-ai-framework.md).

Known limits: the chat model can still paraphrase loosely, citations depend on the tool returning a usable title, and a synthetic corpus of 40 short documents is far easier than a real policy library. Treat the demo as a pattern, not a performance claim.

---

## Fallback: Copilot Studio

If the Foundry agent surface or the AI Search tool is blocked in your tenant (for example by network isolation or a model that is not yet available in the region), the same architecture works in Copilot Studio:

1. Create a copilot and add the `va-benefits-policy` index as a **knowledge source** using Azure AI Search with the same Entra-based connection, or upload the markdown files from `write_markdown` as file knowledge.
2. Add the published Fabric data agent as a tool or connected agent so numeric questions are routed to Fabric.
3. Paste the instructions from `scripts/va_ai/create_foundry_agent.py` (including the verbatim disclaimer) into the copilot's instructions and enable citations.
4. Rehearse with the same three questions and compare against the facts table.

You lose the code-first deployment path and the exact retrieval configuration (query type, `top_k`), but the narrative and the grounding rules are identical.

---

## Cost and Operations Notes

- Embedding 40 short documents costs a negligible amount of tokens; the dominant costs are the Search service tier and chat tokens during rehearsal.
- The semantic ranker and the vectorizer run on the Search service; a Standard tier service is more than sufficient, and the demo index is a few hundred kilobytes.
- Delete older agent versions in the Foundry portal if the version list grows; deleting the index or the connection is a manual step and the scripts never do it.
- If a role assignment was just granted, allow a few minutes for propagation before the agent can query the index.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about the performance of any real system.

The U.S. Department of Veterans Affairs publicly describes a set of benefit programs, including disability compensation, education benefits, home loan guaranty, health care enrollment, pension, and burial and memorial benefits, and publishes guidance, forms, and appeal-option information on its public websites. The Department has also described, in public materials, efforts to improve how beneficiaries find information and track claims through online services. Readers who want authoritative program details should consult the official VA website and published regulations, not this synthetic demo.

Federal guidance on AI use in government, such as the NIST AI Risk Management Framework and Office of Management and Budget memoranda on federal AI governance, describes expectations for transparency, human oversight, and testing that are relevant to any assistant of this kind. This showcase does not implement or attest to compliance with any of them.

---

## Related Documentation

- [RAG Patterns Deep Dive](../../features/rag-patterns-deep-dive.md): chunking, retrieval, and grounding patterns
- [Data Agents](../../features/data-agents.md): publishing the Fabric data agent that the optional tool attaches to
- [AI Copilot Configuration](../../features/ai-copilot-configuration.md): Copilot options in Fabric
- [Responsible AI Framework](../../best-practices/responsible-ai-framework.md): evaluation and safety practices
- [Network Security](../../best-practices/network-security.md): private networking context behind the push-model choice
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
