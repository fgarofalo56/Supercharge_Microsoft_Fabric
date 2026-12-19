"""Vector, full-text and fused (RRF) ranking over ten documents, simulated.

LOCAL SIMULATION - not executed in Fabric. Cited to Microsoft Learn (read 2026-12-19):

* https://learn.microsoft.com/fabric/database/cosmos-db/full-text-indexing (BM25, GA)
* https://learn.microsoft.com/fabric/database/cosmos-db/index-vector-data (cosine, dot product, euclidean)
* https://learn.microsoft.com/fabric/database/cosmos-db/hybrid-search
* https://learn.microsoft.com/cosmos-db/query/rrf (weights array goes last)

Demo assumptions (Learn does not state them, so they are printed and listed):

* BM25_K1 and BM25_B: Learn names BM25 and its factors (term frequency, inverse
  document frequency, document length) and gives no parameters.
* ASSUME_TOKENS: lower-case words only, no stemming and no stop words. Learn says
  the real index does stemming, stop-word removal and tokenization.
* RRF_K: the formula weight / (RRF_K + rank), summed over the scores. Learn gives
  neither the formula nor the constant. 60 is the value in the original RRF paper.
* ASSUME_TIES: a document with no matching term still gets a full-text rank, after
  every match, ties broken by id. Learn does not say.
* The default weights, when none are given, are taken as equal. Learn does not say.
"""

from __future__ import annotations

import json
import math
import re
from fractions import Fraction
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

BM25_K1 = 1.2
BM25_B = 0.75
RRF_K = 60
QUERY_VECTOR = [0.9, 0.3, 0.1]
QUERY_TERMS = ["mountain", "bike"]
WEIGHTS_DEFAULT = [1, 1]
WEIGHTS_VECTOR_HEAVY = [2, 1]
ASSUME_TOKENS = "lower-case words, no stemming, no stop words"
ASSUME_TIES = "documents with no match are ranked after matches, ties by id"


def load_documents(path: Path) -> list[dict[str, object]]:
    """Read the JSON-lines document file."""
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def tokens(text: str) -> list[str]:
    """Tokenize (ASSUME_TOKENS)."""
    return re.findall(r"[a-z0-9]+", text.lower())


def bm25_scores(docs: list[dict[str, object]], terms: list[str]) -> dict[str, float]:
    """BM25 score per document for the query terms."""
    toks = {str(d["id"]): tokens(str(d["text"])) for d in docs}
    n = len(docs)
    avg = sum(len(t) for t in toks.values()) / n
    scores = {}
    for doc_id, words in toks.items():
        total = 0.0
        for term in terms:
            df = sum(1 for w in toks.values() if term in w)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            tf = words.count(term)
            total += (
                idf
                * tf
                * (BM25_K1 + 1)
                / (tf + BM25_K1 * (1 - BM25_B + BM25_B * len(words) / avg))
            )
        scores[doc_id] = total
    return scores


def cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity (1 is most similar)."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def vector_scores(
    docs: list[dict[str, object]], query: list[float]
) -> dict[str, float]:
    """Cosine similarity per document."""
    return {str(d["id"]): cosine(d["vector"], query) for d in docs}  # type: ignore[arg-type]


def ranks(scores: dict[str, float]) -> dict[str, int]:
    """Rank 1 is the highest score; ties go to the lower id (ASSUME_TIES)."""
    ordered = sorted(scores, key=lambda k: (-round(scores[k], 9), k))
    return {doc_id: i + 1 for i, doc_id in enumerate(ordered)}


def rrf(rank_lists: list[dict[str, int]], weights: list[int]) -> dict[str, Fraction]:
    """Reciprocal rank fusion: sum of weight / (RRF_K + rank)."""
    ids = rank_lists[0]
    return {
        i: sum(
            Fraction(w, RRF_K + r[i]) for r, w in zip(rank_lists, weights, strict=True)
        )
        for i in ids
    }


def fused_ranks(
    docs: list[dict[str, object]], weights: list[int]
) -> dict[str, dict[str, object]]:
    """Per document: vector rank, full-text rank, fused score and fused rank."""
    v = ranks(vector_scores(docs, QUERY_VECTOR))
    t = ranks(bm25_scores(docs, QUERY_TERMS))
    fused = rrf([v, t], weights)
    f = ranks({k: float(s) for k, s in fused.items()})
    return {
        i: {"vector": v[i], "text": t[i], "score": fused[i], "fused": f[i]} for i in v
    }


def order(table: dict[str, dict[str, object]]) -> list[str]:
    """Document ids in fused order."""
    return sorted(table, key=lambda k: table[k]["fused"])  # type: ignore[arg-type,return-value]


def tsql(weights: list[int] | None) -> str:
    """The Cosmos DB query the table stands for (weights last, per the RRF article)."""
    tail = "" if weights is None else f", {weights}"
    return (
        "SELECT TOP 10 *\nFROM c\n"
        "ORDER BY RANK RRF(VECTORDISTANCE(c.vector, [0.9, 0.3, 0.1]),\n"
        f'                  FULLTEXTSCORE(c.text, "mountain", "bike"){tail})'
    )
