"""Offline tests for the VA policy corpus, index builder and agent scripts."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parents[3]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, _ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


idx = _load("va_build_search_index", "scripts/va_ai/build_search_index.py")
agent = _load("va_create_foundry_agent", "scripts/va_ai/create_foundry_agent.py")
ask = _load("va_ask_agent", "scripts/va_ai/ask_agent.py")

from data_generation.generators.va import policy_corpus as pc

DISCLAIMER = (
    "Demo built with synthetic data. Not an official U.S. Department of "
    "Veterans Affairs system and not endorsed by VA."
)


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return pc.build(None, 42, pc.DEFAULT_COUNT)


def test_registry_attrs():
    assert pc.KEY == "va_benefitsqa"
    assert pc.STEMS == ["bronze_va_benefitsqa_documents", "bronze_va_benefitsqa_facts"]
    assert 0 < pc.DEFAULT_COUNT <= 500_000


def test_keys_match_stems(frames):
    assert set(frames) == set(pc.STEMS)


def test_deterministic(frames):
    again = pc.build(None, 42, 1)
    for stem in pc.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = pc.build(None, 7, pc.DEFAULT_COUNT)
    assert not frames[pc.STEMS[0]].equals(other[pc.STEMS[0]])


def test_about_forty_docs(frames):
    docs = frames[pc.STEMS[0]]
    assert len(docs) == 40
    assert docs["doc_id"].is_unique


def test_every_doc_has_header_and_disclaimer(frames):
    for body in frames[pc.STEMS[0]]["body"]:
        assert body.startswith("Sample – synthetic policy text")
        assert DISCLAIMER in body


def test_facts_reference_docs_and_answers_appear(frames):
    docs, facts = frames[pc.STEMS[0]], frames[pc.STEMS[1]]
    bodies = dict(zip(docs["doc_id"], docs["body"], strict=True))
    assert len(facts) >= 40
    for row in facts.itertuples(index=False):
        assert row.doc_id in bodies
        assert row.expected_answer in bodies[row.doc_id]


def test_write_markdown(tmp_path):
    paths = pc.write_markdown(tmp_path, 42)
    assert len(paths) == 40
    assert paths[0].read_text(encoding="utf-8").startswith("Sample –")


def test_build_writes_no_files(tmp_path):
    pc.build(tmp_path, 42, 10)
    assert list(tmp_path.iterdir()) == []


def test_chunker_overlap_and_bounds():
    text = " ".join(f"w{i}" for i in range(1000))
    chunks = idx.chunk_text(text, max_words=100, overlap=20)
    assert all(len(c.split()) <= 100 for c in chunks)
    assert chunks[0].split()[-20:] == chunks[1].split()[:20]
    assert chunks[-1].split()[-1] == "w999"
    assert idx.chunk_text("short text") == ["short text"]
    assert idx.chunk_text("") == []
    with pytest.raises(ValueError):
        idx.chunk_text("a b c", max_words=5, overlap=5)


def test_build_chunks_cover_docs(frames):
    chunks = idx.build_chunks(frames[pc.STEMS[0]])
    assert {c["doc_id"] for c in chunks} == set(frames[pc.STEMS[0]]["doc_id"])
    assert len({c["id"] for c in chunks}) == len(chunks)


def test_index_definition_has_vectorizer_and_dims():
    d = idx.build_index_definition(
        "va-benefits-policy", "https://x.example/", "va-embed"
    )
    vec = next(f for f in d["fields"] if f["name"] == "chunk_vector")
    assert vec["dimensions"] == 3072
    assert vec["vectorSearchProfile"] == "va-vector-profile"
    v = d["vectorSearch"]["vectorizers"][0]
    assert v["kind"] == "azureOpenAI"
    assert v["azureOpenAIParameters"]["deploymentId"] == "va-embed"
    assert v["azureOpenAIParameters"]["resourceUri"] == "https://x.example"
    assert d["vectorSearch"]["profiles"][0]["vectorizer"] == v["name"]
    assert d["semantic"]["configurations"]
    assert d["vectorSearch"]["algorithms"][0]["kind"] == "hnsw"


def test_dry_run_needs_no_network(capsys, monkeypatch):
    monkeypatch.setattr(idx, "_request", lambda *a, **k: pytest.fail("network call"))
    assert idx.main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "chunks=" in out and '"azureOpenAI"' in out


def test_embed_texts_batches(monkeypatch):
    calls = []

    class R:
        def __init__(self, n):
            self.n = n

        def json(self):
            return {"data": [{"index": i, "embedding": [0.0]} for i in range(self.n)]}

    def fake(method, url, token, **kw):
        calls.append(kw["json"]["input"])
        return R(len(kw["json"]["input"]))

    monkeypatch.setattr(idx, "_request", fake)
    vecs = idx.embed_texts(["t"] * 40, "https://x", "va-embed", "tok")
    assert len(vecs) == 40
    assert [len(c) for c in calls] == [16, 16, 8]


def test_agent_body_tools():
    body = agent.build_agent_body("gpt-5.2-chat", "conn-1", "va-benefits-policy", None)
    d = body["definition"]
    assert d["model"] == "gpt-5.2-chat"
    assert DISCLAIMER in d["instructions"]
    assert "cite sources" in d["instructions"].lower()
    assert [t["type"] for t in d["tools"]] == ["azure_ai_search"]
    url = agent.fabric_iq_server_url("ws-1", "agent-1")
    assert (
        url
        == "https://api.fabric.microsoft.com/v1/mcp/workspaces/ws-1/dataagents/agent-1/agent"
    )
    both = agent.build_agent_body("m", "c1", "i", ("c2", url))["definition"]["tools"]
    assert [t["type"] for t in both] == ["azure_ai_search", "fabric_iq_preview"]
    assert both[1]["project_connection_id"] == "c2" and both[1]["server_url"] == url
    assert both[1]["require_approval"] == "never"


def test_fabric_iq_connection_body():
    url = agent.fabric_iq_server_url("ws-1", "agent-1")
    props = agent.fabric_iq_connection_body(url)["properties"]
    assert props["category"] == "RemoteTool"
    assert props["authType"] == "UserEntraToken"  # caller's identity, no stored secret
    assert props["audience"] == "https://analysis.windows.net/powerbi/api"
    assert props["isSharedToAll"] is False
    with pytest.raises(SystemExit):
        agent.fabric_iq_connection_body("https://evil.example.com/v1/mcp/x")


def test_parse_project_endpoint():
    assert agent.parse_project_endpoint(
        "https://acct.services.ai.azure.com/api/projects/proj"
    ) == ("acct", "proj")
    with pytest.raises(ValueError):
        agent.parse_project_endpoint("https://acct.services.ai.azure.com/")


def test_ask_helpers(frames):
    qs = ask.pick_policy_questions(frames[pc.STEMS[0]], frames[pc.STEMS[1]])
    assert len(qs) == 2
    resp = {
        "output": [
            {
                "type": "message",
                "content": [
                    {
                        "type": "output_text",
                        "text": f"It is {qs[0]['expected']}.",
                        "annotations": [
                            {
                                "type": "url_citation",
                                "title": qs[0]["title"],
                                "url": "u",
                            }
                        ],
                    }
                ],
            }
        ]
    }
    text, cites = ask.extract_answer(resp)
    assert cites == [qs[0]["title"]]
    assert ask.check_policy(text, cites, qs[0]) == (True, True)
    assert ask.check_policy("no idea", [], qs[0]) == (False, False)
