---
hero: assets/heroes/healthcare.svg
hero_alt: Document intelligence over synthetic benefits claim forms
type: feature
---
# Claims Document Intelligence (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The claim forms use an invented layout titled "Sample Disability Claim Intake Form" and are not a replica of any real VA form. Every name, claim number, and file number is made up, every page is stamped "SAMPLE - synthetic", and nothing here describes real claims, real claimants, or real processing performance.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in, then deploy the Fabric workspace "VA - AI Agents" (lakehouses, notebooks, model, report, agent)
    az login
    python -m scripts.demo_deploy deploy va-claims-document-intelligence
    python -m scripts.demo_deploy validate va-claims-document-intelligence

    # 2. Optional: run the whole medallion locally in Docker, no Azure calls (uses the simulated extraction)
    FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run va-claims-document-intelligence --rerun

    # 3. Live extraction: render synthetic PDFs, extract with Document Intelligence, score, upload
    PYTHONPATH=data_generation python -m generators.va.claims_forms --out-dir temp/va-mission-showcase/pdfs --count 200
    python data_generation/generate.py --dataset va_claimsdi --output temp/va-mission-showcase/gt --format parquet
    python scripts/va_ai/doc_intel_extract.py --pdf-dir temp/va-mission-showcase/pdfs \
        --endpoint https://<your-resource>.cognitiveservices.azure.com \
        --score --ground-truth temp/va-mission-showcase/gt/bronze_va_claimsdi_ground_truth.parquet \
        --upload --workspace-id <workspace-guid> --lakehouse-id <lh_bronze-guid>
    ```
    **Then** rerun the bronze, silver and gold notebooks (or the pipeline) so the live extraction replaces the simulated one. No keys are used anywhere: both the extractor and the uploader authenticate with `DefaultAzureCredential`.

## Executive Summary

Benefits organizations receive enormous volumes of semi-structured paper and PDF forms. Someone, or something, has to turn "Date Received: 2025-03-14" printed on page one into a column in a database before the claim can be routed, prioritized, or reported on. Document intelligence services do that reading automatically, but they are only useful if you can answer two questions with evidence: how accurate is the extraction, field by field, and which forms should a person look at before the data is trusted?

This showcase builds that measurement loop end to end on Microsoft Fabric. A seeded generator creates 200 synthetic disability-claim-style intake forms with a known answer key. The forms are rendered as two-page PDFs and read by Azure AI Document Intelligence (prebuilt layout with key-value pair extraction). The extraction lands in a Fabric lakehouse next to the answer key, a medallion pipeline scores every field, and a Power BI report and a Fabric Data Agent expose accuracy, confidence, intake volumes, and a human-review queue.

What the audience sees in a ten-minute walkthrough:

1. A generated PDF with its "SAMPLE - synthetic" stamp and plain `Label: value` lines.
2. The extractor CLI reading the PDFs with bounded concurrency and printing per-field accuracy.
3. A Direct Lake report whose lead visual is field accuracy by field, with the weakest fields obvious at a glance.
4. A review queue of forms whose lowest-confidence field fell under the threshold, grouped by processing center.
5. A Data Agent answering "Which field has the lowest accuracy?" with a query the audience can read.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Benefits claims intake, document AI |
| **Workspace** | `VA - AI Agents` |
| **Dataset key** | `va_claimsdi` (200 synthetic forms, 10 fields each, 2,000 extracted values) |
| **Fabric items** | 3 notebooks (NN 62), 3 gold tables, Direct Lake model, report, Data Agent |
| **Azure dependency** | Azure AI Document Intelligence (optional; a simulated extraction ships for offline use) |
| **Auth** | Microsoft Entra ID only; no keys or connection strings |

---

## Business Context

Claims intake is a pipeline of small, error-prone steps. A form arrives, a clerk or a service reads the fields, and a record is created that drives everything downstream: which processing center handles the claim, which service era and conditions apply, and how the work is counted in operational reports. A single misread digit in a file number can strand a claim, and a misread date can distort volume reporting by a month.

Automated extraction reduces manual keying, but it shifts the question from "did someone type it?" to "how often is the machine wrong, and where?". Three practical needs follow:

- **Measure accuracy against a known answer key,** per field rather than as one blended number, because a service that reads dates perfectly and names poorly needs different handling than the reverse.
- **Use confidence to triage.** Services return a confidence score per extracted value. A threshold turns that score into a review queue, so people spend time on the uncertain minority instead of rechecking everything.
- **Keep the evidence queryable.** Accuracy, volumes, and the queue should live in the same governed lakehouse as the rest of the analytics, so an analyst or an agent can ask follow-up questions.

The demo addresses all three with synthetic forms so that the answer key is exact and nothing sensitive is involved.

---

## Architecture

```mermaid
flowchart LR
    G[Seeded generator<br/>claims_forms.py] -->|render_pdfs| P[Synthetic PDFs<br/>SAMPLE - synthetic]
    G -->|ground truth + simulated extraction| B1[(lh_bronze<br/>ground_truth, extracted)]
    P -->|uploaded to lh_bronze Files/input| N[Pipeline step 1:<br/>bronze_62_va_claimsdi_extract]
    KV[Azure Key Vault] -->|key at run time| N
    N -->|prebuilt-layout + keyValuePairs| D[Azure AI Document Intelligence]
    D --> N
    N -->|extracted parquet| B1
    P -.->|or from a workstation| X[doc_intel_extract.py<br/>Entra auth]
    X -.-> D
    X -.->|parquet upload via OneLake DFS| B1
    B1 --> S[(lh_silver<br/>normalised, pivoted,<br/>per-field match flags)]
    S --> GL[(lh_gold<br/>quality, intake, review queue)]
    GL --> M[Direct Lake semantic model]
    M --> R[Power BI report]
    GL --> A[Fabric Data Agent]
```

### Component Roles

| Component | Role |
|-----------|------|
| `data_generation/generators/va/claims_forms.py` | Builds the answer key, the simulated extraction, and renders the PDFs |
| Notebook `62_va_claimsdi_extract` | First pipeline activity: reads the PDFs from `lh_bronze/Files/input/va_claimsdi/pdfs`, calls Document Intelligence with a key read from Key Vault at run time (`notebookutils.credentials.getSecret`), and writes the extracted parquet. Settings (endpoint, vault URI, secret name; nothing secret) come from `Files/config/va_claimsdi.json`. Without them it reports why and keeps the existing extraction. |
| `scripts/va_ai/doc_intel_extract.py` | The same extraction from a workstation, with Entra auth; also scores and uploads |
| `scripts/va_ai/_auth.py` | Tiny `DefaultAzureCredential` helper (non-interactive; never prints tokens) |
| Notebooks `62_va_claimsdi*` | Bronze landing, Silver normalise/pivot/score, Gold KPIs |
| Direct Lake model | Four measures over the three gold tables |
| Data Agent | Answers questions over the gold tables with lakehouse SQL few-shots |

### Why two extraction sources

The simulated extraction means the full medallion, model, report, and agent can be built and demonstrated with no Azure AI resource at all, which is what `local-run` and the first deployment use. The live extractor writes a file with the identical schema and the identical name, so replacing the simulation is a single upload followed by a notebook rerun. Nothing downstream changes.

---

## Synthetic Data Model

All values are invented from syllable and word lists with a fixed seed. Dates are pinned to fiscal years 2024 through 2026 and never use the current clock, so the same seed always yields the same forms.

### Ground truth: `bronze_va_claimsdi_ground_truth`

One row per form. Ten fields are printed on the PDF:

| Field | Example shape | Notes |
|-------|---------------|-------|
| `claim_id` | `CLM-2025-004217` | Year plus six digits |
| `veteran_name` | `Alden Ashgrove` | Made-up first and last name |
| `file_number` | `SYN-01234567` | Clearly fake prefix; not a real file-number pattern |
| `claim_type` | `Original`, `Increase`, `Supplemental`, `Secondary Condition` | Weighted mix |
| `date_received` | `2025-03-14` | Within FY24 to FY26 |
| `conditions_claimed` | `Tinnitus; Migraine` | One to three from a generic list, semicolon separated |
| `service_branch` | `Army` | From the shared synthetic dimension |
| `service_era` | `Post-9/11` | From the shared synthetic dimension |
| `processing_center` | `Northgate Claims Center` | Invented center names |
| `signature_date` | `2025-03-09` | On or before the received date |

A `doc_id` such as `doc_0001` ties each row to its PDF name.

### Extraction: `bronze_va_claimsdi_extracted`

The same long shape the live extractor writes: `doc_id, field_name, value, confidence, page`. In the simulated version about 4 percent of values carry OCR-style corruption (look-alike character swaps such as `0` for `O`, dropped or doubled characters, stray spaces) and receive a visibly lower confidence. A further one percent are correct but reported with middling confidence, which is realistic and gives the review queue some forms that were fine after all.

### PDF layout

Page one carries the identity and routing fields; page two carries conditions and the signature date. Every field is a single `Label: value` line in a plain font, and every page has a footer and a light watermark reading "SAMPLE - synthetic". The prebuilt layout model's key-value pair feature is built for exactly this shape.

---

## Implementation in Fabric

### Step 1: Generate and render

```bash
PYTHONPATH=data_generation python -m generators.va.claims_forms \
    --out-dir temp/va-mission-showcase/pdfs --count 200
```

PDF rendering uses `fpdf2`, imported lazily so the generator module still imports in environments without it. The `render_pdfs(out_dir, seed, count)` function is also callable from Python.

### Step 2: Extract with Document Intelligence

The extractor posts each PDF to the prebuilt layout model with key-value pairs enabled:

```text
POST {endpoint}/documentintelligence/documentModels/prebuilt-layout:analyze
     ?api-version=2024-11-30&features=keyValuePairs
```

It then polls the `Operation-Location` URL until the status is `succeeded`. Design choices worth pointing out to an audience:

- **Entra only.** The token is requested for `https://cognitiveservices.azure.com`. The resource needs a custom subdomain, and the signed-in identity needs the *Cognitive Services User* role.
- **Bounded concurrency.** At most four documents are in flight, and a 429 response is retried honoring `Retry-After`.
- **Normalisation.** Each returned key is trimmed, lower-cased, stripped of its trailing colon, and mapped to a field name; unknown keys are ignored, and if a label appears twice the higher-confidence pair wins. The page number comes from the value's bounding region.

### Step 3: Score

`--score --ground-truth <parquet>` compares each extracted value to the answer key after normalisation (case-folded, whitespace collapsed). A missing field counts as wrong. The CLI prints per-field and overall accuracy and writes a markdown report next to the extracted parquet.

### Step 4: Upload to OneLake

`--upload --workspace-id <guid> --lakehouse-id <guid>` writes `bronze_va_claimsdi_extracted.parquet` to `Files/output/va_claimsdi/` using the OneLake ADLS Gen2 endpoint (`https://onelake.dfs.fabric.microsoft.com`) with a token for `https://storage.azure.com`. The IDs can also come from the `FABRIC_WORKSPACE_ID` and `FABRIC_LAKEHOUSE_ID` environment variables. `--dry-run` prints the plan without any network call.

### Step 5: Medallion notebooks (NN 62)

| Layer | Notebook | What it does |
|-------|----------|--------------|
| Bronze | `62_va_claimsdi.py` | Lands the answer key and the extraction with enforced schemas and lineage columns |
| Silver | `62_va_claimsdi_cleansed.py` | Deduplicates, parses dates, normalises extracted values, pivots long to wide per document, joins the answer key, and computes per-field match flags and a needs-review flag |
| Gold | `62_va_claimsdi_kpis.py` | Writes the three gold tables, each row labelled `data_label = 'SYNTHETIC'` |

A form needs review when any of its ten fields has a confidence under 0.80 or is missing. Note that this flag deliberately uses only what a production system would know (confidence), not the answer key, so the review queue's precision and recall against true errors is itself a good discussion point.

| Gold table | Grain | Key columns |
|------------|-------|-------------|
| `gold_va_claimsdi_extraction_quality` | One row per field | `forms`, `correct`, `field_accuracy`, `avg_confidence`, `low_confidence_count` |
| `gold_va_claimsdi_claims_intake` | Claim type x service era x processing center x month | `forms`, `needs_review`, `fields_correct` |
| `gold_va_claimsdi_review_queue` | One row per form needing review | `claim_id`, `processing_center`, `low_conf_fields`, `min_confidence` |

### Step 6: Model, report, and agent

The manifest defines four DAX measures: **Field Accuracy %**, **Avg Field Confidence**, **Forms Processed**, and **Needs Review**. The deployment binds them to the gold tables in a Direct Lake model, builds a report whose lead visual is field accuracy by field, and publishes a Data Agent over the same tables.

---

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "96.9% of fields are extracted correctly; conditions_claimed is the weak spot" | KPI row (Field Accuracy %, Avg Field Confidence, Forms Processed, Needs Review); gauge of overall accuracy; bar of Field Accuracy % by field; line of forms received by month; donut of forms by claim type | Executive summary with the weakest field as the first conversation |
| Quality | Combo of low-confidence field counts (columns) and accuracy (line) by field; scatter of confidence against accuracy; field scorecard matrix with a color scale | Whether confidence tracks accuracy, field by field |
| Intake | Stacked column of monthly intake by claim type; bar of review rate by claim type; matrix of processing center by service era; decomposition tree of what drives human review | Volume context and where the review workload lands |
| Worklist: "39 forms are waiting in the human-review queue" | Claim type and processing center slicers; KPI row (Needs Review, low-confidence fields, lowest confidence); review-queue table with data bars and color scale | The documents a person should open first |

A good talking point: compare the quality scorecard with `avg_confidence`. If the service is well calibrated, low-accuracy fields also show lower average confidence, which is what makes a confidence-based review queue effective.

---

## Data Agent Sample Questions

The agent's instructions carry the synthetic-data disclaimer and few-shot lakehouse SQL for these questions:

- What is the overall field extraction accuracy?
- Which field has the lowest extraction accuracy?
- How many forms need human review by processing center?
- How many claims were received by claim type?
- How many claims were received per month?

Follow-ups that work well: "Show accuracy for the date fields only", "Which processing center has the lowest average minimum confidence in its review queue?", and "How many Original claims needed review?". The agent states that accuracy is measured against the generated answer key and that the extraction may be simulated.

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Show the warning banner and say plainly that all data is synthetic and the form is invented.
2. **Show a PDF (1 min).** Open one generated form; point at the stamp and the label-value lines. Then open `lh_bronze` and browse `Files/input/va_claimsdi/pdfs` to show all 200 forms in OneLake.
3. **Show the pipeline (2 min).** Open `va-claims-document-intelligence_pipeline`: extraction first, then bronze, silver and gold. Open the extraction notebook and point at the Key Vault and Document Intelligence cells. Show the last run rather than running it live; the first activity's output reports how many PDFs were extracted.
4. **Optional: the workstation path (2 min).** `scripts/va_ai/doc_intel_extract.py --score` runs the same extraction with Entra auth and prints the per-field table.
5. **Walk the report (3 min).** Lead with field accuracy, then the review queue by processing center.
6. **Ask the agent (1 min).** Ask for the lowest-accuracy field and read the generated SQL.

---

## Cost and Operations Notes

- Document Intelligence is billed per page analyzed. Two hundred two-page forms is 400 pages; keep `--count` small while rehearsing.
- The extractor never runs unbounded: concurrency is capped at four and polling has a timeout.
- Fabric notebooks can't request an Entra token for Cognitive Services (`notebookutils.credentials.getToken` covers storage, Power BI, Key Vault and Kusto only), so the in-pipeline step uses the resource key. Keep that key only in Key Vault, store it with a command that never prints it, and give the identity that runs the pipeline read access to the secret. The workstation script stays Entra-only; if you disable key auth on the resource, the pipeline step reports that it was skipped and keeps the existing extraction.
- The `temp/va-mission-showcase/` folder holds PDFs and reports and is gitignored. Do not commit generated artifacts.
- Role summary: Cognitive Services User on the Document Intelligence resource; Contributor on the Fabric workspace for the upload.

---

## Program Background (Public Sources)

This section gives general context only. It is not data in this demo and makes no claims about the performance of any real organization.

The U.S. Department of Veterans Affairs publicly describes disability compensation as a monthly benefit for Veterans with service-connected conditions, administered by the Veterans Benefits Administration (VBA). VA publishes information about how to file a claim, which evidence types support it, and where claims are processed, and it releases aggregate claims-processing statistics on its public benefits and data pages. Public reporting from the VA Office of Inspector General and the Government Accountability Office has discussed claims-processing modernization, including efforts to automate parts of evidence intake. Readers who want program facts should consult those official sources rather than infer anything from this synthetic demo.

Public Microsoft documentation describes the Azure AI Document Intelligence prebuilt layout model, its key-value pair extraction feature, and Microsoft Entra authentication for the service.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the other VA use cases
- [Data Agents](../../features/data-agents.md): publishing and configuring a Fabric Data Agent
- [Direct Lake](../../features/direct-lake.md): the connectivity mode used by the model
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, gold conventions
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
