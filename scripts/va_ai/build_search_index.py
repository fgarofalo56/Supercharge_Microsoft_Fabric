#!/usr/bin/env python3
"""Build the ``va-benefits-policy`` Azure AI Search index (push model).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Steps: chunk the synthetic policy corpus, embed chunks with the Azure OpenAI
``va-embed`` deployment (REST, Entra token), create/update the index with an
``azureOpenAI`` vectorizer on the vector field, upload documents with vectors,
then run a smoke hybrid + semantic query.

A tenant policy turns storage public network access off, so a blob data
source/indexer is not used; this script pushes documents directly instead.
Add-only: it only creates or updates the one index named by ``SEARCH_INDEX``.

Environment (endpoints are never hard-coded)::

    AOAI_ENDPOINT, AOAI_EMBED_DEPLOYMENT (default va-embed)
    SEARCH_ENDPOINT, SEARCH_INDEX (default va-benefits-policy)

Auth is Microsoft Entra only (``DefaultAzureCredential``); no keys.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

DEFAULT_INDEX = "va-benefits-policy"
DEFAULT_EMBED_DEPLOYMENT = "va-embed"
EMBED_MODEL = "text-embedding-3-large"
DIMENSIONS = 3072
SEARCH_API = "2024-07-01"
EMBED_API = "2024-10-21"
CHUNK_WORDS = 600  # roughly 800 tokens
CHUNK_OVERLAP = 80
EMBED_BATCH = 16
UPLOAD_BATCH = 100
SEARCH_SCOPE = "https://search.azure.com/.default"
AOAI_SCOPE = "https://cognitiveservices.azure.com/.default"
SEMANTIC_CONFIG = "va-semantic"
VECTOR_PROFILE = "va-vector-profile"
VECTORIZER = "va-embed-vectorizer"


def chunk_text(
    text: str, max_words: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    """Split ``text`` into word windows of ``max_words`` with ``overlap`` words."""
    if max_words <= 0 or overlap < 0 or overlap >= max_words:
        raise ValueError("require 0 <= overlap < max_words")
    words = text.split()
    if not words:
        return []
    if len(words) <= max_words:
        return [" ".join(words)]
    step = max_words - overlap
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            break
    return chunks


def build_chunks(docs: Any) -> list[dict[str, Any]]:
    """Turn the documents frame into chunk records (without vectors)."""
    out = []
    for row in docs.itertuples(index=False):
        for n, chunk in enumerate(chunk_text(row.body)):
            out.append(
                {
                    "id": f"{row.doc_id}-{n:02d}",
                    "doc_id": row.doc_id,
                    "title": row.title,
                    "category": row.category,
                    "chunk": chunk,
                    "source": row.title,
                }
            )
    return out


def build_index_definition(
    index_name: str, aoai_endpoint: str, embed_deployment: str
) -> dict[str, Any]:
    """Index JSON: HNSW vector field with an integrated azureOpenAI vectorizer."""
    return {
        "name": index_name,
        "fields": [
            {"name": "id", "type": "Edm.String", "key": True, "filterable": True},
            {"name": "doc_id", "type": "Edm.String", "filterable": True},
            {
                "name": "title",
                "type": "Edm.String",
                "searchable": True,
                "retrievable": True,
            },
            {
                "name": "category",
                "type": "Edm.String",
                "searchable": True,
                "filterable": True,
                "facetable": True,
            },
            {"name": "chunk", "type": "Edm.String", "searchable": True},
            {"name": "source", "type": "Edm.String", "retrievable": True},
            {
                "name": "chunk_vector",
                "type": "Collection(Edm.Single)",
                "searchable": True,
                "retrievable": False,
                "dimensions": DIMENSIONS,
                "vectorSearchProfile": VECTOR_PROFILE,
            },
        ],
        "vectorSearch": {
            "algorithms": [
                {
                    "name": "va-hnsw",
                    "kind": "hnsw",
                    "hnswParameters": {"metric": "cosine"},
                }
            ],
            "profiles": [
                {
                    "name": VECTOR_PROFILE,
                    "algorithm": "va-hnsw",
                    "vectorizer": VECTORIZER,
                }
            ],
            "vectorizers": [
                {
                    "name": VECTORIZER,
                    "kind": "azureOpenAI",
                    "azureOpenAIParameters": {
                        "resourceUri": aoai_endpoint.rstrip("/"),
                        "deploymentId": embed_deployment,
                        "modelName": EMBED_MODEL,
                    },
                }
            ],
        },
        "semantic": {
            "defaultConfiguration": SEMANTIC_CONFIG,
            "configurations": [
                {
                    "name": SEMANTIC_CONFIG,
                    "prioritizedFields": {
                        "titleField": {"fieldName": "title"},
                        "prioritizedContentFields": [{"fieldName": "chunk"}],
                        "prioritizedKeywordsFields": [{"fieldName": "category"}],
                    },
                }
            ],
        },
    }


def _token(scope: str) -> str:
    from azure.identity import DefaultAzureCredential

    cred = DefaultAzureCredential(exclude_interactive_browser_credential=True)
    return cred.get_token(scope).token


def _request(method: str, url: str, token: str, **kw: Any) -> Any:
    import requests

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    for attempt in range(5):
        resp = requests.request(method, url, headers=headers, timeout=120, **kw)
        if resp.status_code in (429, 503) and attempt < 4:
            time.sleep(float(resp.headers.get("Retry-After", 2 * (attempt + 1))))
            continue
        if resp.status_code >= 400:
            raise RuntimeError(
                f"{method} {url.split('?')[0]} -> {resp.status_code}: {resp.text[:500]}"
            )
        return resp
    raise RuntimeError("unreachable")


def embed_texts(
    texts: list[str], aoai_endpoint: str, deployment: str, token: str
) -> list[list[float]]:
    url = (
        f"{aoai_endpoint.rstrip('/')}/openai/deployments/{deployment}"
        f"/embeddings?api-version={EMBED_API}"
    )
    vectors: list[list[float]] = []
    for i in range(0, len(texts), EMBED_BATCH):
        batch = texts[i : i + EMBED_BATCH]
        data = _request("POST", url, token, json={"input": batch}).json()["data"]
        vectors.extend(d["embedding"] for d in sorted(data, key=lambda d: d["index"]))
    return vectors


def upload(
    search_endpoint: str, index: str, records: list[dict[str, Any]], token: str
) -> int:
    url = f"{search_endpoint.rstrip('/')}/indexes/{index}/docs/index?api-version={SEARCH_API}"
    done = 0
    for i in range(0, len(records), UPLOAD_BATCH):
        batch = [
            {"@search.action": "mergeOrUpload", **r}
            for r in records[i : i + UPLOAD_BATCH]
        ]
        _request("POST", url, token, json={"value": batch})
        done += len(batch)
    return done


def smoke_query(
    search_endpoint: str,
    index: str,
    token: str,
    query: str = "How do I appeal a disability decision?",
) -> list[dict[str, Any]]:
    url = f"{search_endpoint.rstrip('/')}/indexes/{index}/docs/search?api-version={SEARCH_API}"
    body = {
        "search": query,
        "vectorQueries": [
            {"kind": "text", "text": query, "fields": "chunk_vector", "k": 5}
        ],
        "queryType": "semantic",
        "semanticConfiguration": SEMANTIC_CONFIG,
        "select": "doc_id,title,category",
        "top": 5,
    }
    return _request("POST", url, token, json=body).json().get("value", [])


def _env(name: str, default: str | None = None) -> str:
    val = os.environ.get(name, default)
    if not val:
        raise SystemExit(f"Missing environment variable {name}")
    return val


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="print index JSON and chunk counts; no network",
    )
    args = ap.parse_args(argv)

    from data_generation.generators.va import policy_corpus

    docs = policy_corpus.build(None, args.seed, policy_corpus.DEFAULT_COUNT)[
        "bronze_va_benefitsqa_documents"
    ]
    records = build_chunks(docs)
    index = os.environ.get("SEARCH_INDEX", DEFAULT_INDEX)
    deployment = os.environ.get("AOAI_EMBED_DEPLOYMENT", DEFAULT_EMBED_DEPLOYMENT)

    if args.dry_run:
        aoai = os.environ.get(
            "AOAI_ENDPOINT", "https://<aoai-account>.openai.azure.com"
        )
        print(json.dumps(build_index_definition(index, aoai, deployment), indent=2))
        print(f"documents={len(docs)} chunks={len(records)}")
        return 0

    aoai = _env("AOAI_ENDPOINT")
    search = _env("SEARCH_ENDPOINT")
    s_tok = _token(SEARCH_SCOPE)
    a_tok = _token(AOAI_SCOPE)

    idx_url = f"{search.rstrip('/')}/indexes/{index}?api-version={SEARCH_API}"
    _request(
        "PUT", idx_url, s_tok, json=build_index_definition(index, aoai, deployment)
    )
    print(f"index {index}: created/updated")

    vectors = embed_texts([r["chunk"] for r in records], aoai, deployment, a_tok)
    for rec, vec in zip(records, vectors, strict=True):
        rec["chunk_vector"] = vec
    n = upload(search, index, records, s_tok)
    print(f"uploaded {n} chunks from {len(docs)} documents")

    time.sleep(3)  # let the index settle before the smoke query
    for hit in smoke_query(search, index, s_tok):
        print(f"  {hit.get('@search.score', 0):.3f}  {hit['doc_id']}  {hit['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
