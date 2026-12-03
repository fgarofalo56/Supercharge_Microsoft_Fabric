#!/usr/bin/env python3
"""Ask the ``va-benefits-assistant`` Foundry agent its rehearsal questions.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

``--all`` runs three questions: two policy questions taken from the corpus facts
table (checked against the expected answer and cited document title) and one
data question for the Fabric data agent tool (skipped with a notice when that
tool is not attached). Writes a markdown transcript to ``--out``.

Environment: ``FOUNDRY_PROJECT_ENDPOINT``. Auth is Entra only.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

AGENT_NAME = "va-benefits-assistant"
AGENT_API = "v1"
AGENT_SCOPE = "https://ai.azure.com/.default"
DEFAULT_OUT = "temp/va-showcase/evidence/va-benefits-assistant/ask_agent.md"
DATA_QUESTION = (
    "How many claims are pending and how many are in the backlog right now, "
    "by processing center?"
)


def pick_policy_questions(docs: Any, facts: Any) -> list[dict[str, str]]:
    """Two facts from the corpus: a disability guide fact and a home loan appeal fact."""
    titles = dict(zip(docs["doc_id"], docs["title"], strict=True))
    wanted = [
        "Sample Guide: Disability Compensation Overview",
        "Sample Appeal Options: Home Loan Guaranty",
    ]
    picked = []
    for title in wanted:
        for row in facts.itertuples(index=False):
            if titles[row.doc_id] == title:
                picked.append(
                    {
                        "question": row.question,
                        "expected": row.expected_answer,
                        "doc_id": row.doc_id,
                        "title": title,
                    }
                )
                break
    return picked


def extract_answer(response: dict[str, Any]) -> tuple[str, list[str]]:
    """Return ``(text, citations)`` from a Responses API payload."""
    texts: list[str] = []
    cites: list[str] = []
    for item in response.get("output", []):
        if item.get("type") != "message":
            continue
        for part in item.get("content", []):
            if part.get("type") != "output_text":
                continue
            texts.append(part.get("text", ""))
            for ann in part.get("annotations", []) or []:
                if ann.get("type") == "url_citation":
                    label = ann.get("title") or ann.get("url") or ""
                    if label and label not in cites:
                        cites.append(label)
    return "\n".join(texts).strip(), cites


def check_policy(answer: str, cites: list[str], q: dict[str, str]) -> tuple[bool, bool]:
    """(answer contains expected substring, cited or named the source title)."""
    ok = q["expected"].lower() in answer.lower()
    low = answer.lower()
    cited = (
        any(q["title"].lower() in c.lower() or q["doc_id"] in c for c in cites)
        or q["title"].lower() in low
    )
    return ok, cited


def _token() -> str:
    from azure.identity import DefaultAzureCredential

    return (
        DefaultAzureCredential(exclude_interactive_browser_credential=True)
        .get_token(AGENT_SCOPE)
        .token
    )


def _safe_out(raw: str) -> Path:
    """Transcripts may only be written under the working directory (no traversal)."""
    base = Path.cwd().resolve()
    out = (base / raw).resolve()
    if base not in out.parents:
        raise SystemExit(f"--out must stay under {base}")
    return out


def _http(method: str, url: str, token: str, **kw: Any) -> dict[str, Any]:
    from urllib.parse import urlparse

    import requests

    host = (urlparse(url).hostname or "").lower()
    if not url.startswith("https://") or not host.endswith(".services.ai.azure.com"):
        raise SystemExit(f"refusing non-Foundry endpoint: {host}")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    resp = requests.request(method, url, headers=headers, timeout=180, **kw)
    if resp.status_code >= 400:
        raise RuntimeError(
            f"{method} {url.split('?')[0]} -> {resp.status_code}: {resp.text[:500]}"
        )
    return resp.json()


def agent_tool_types(project: str, token: str) -> set[str]:
    data = _http("GET", f"{project}/agents/{AGENT_NAME}?api-version={AGENT_API}", token)
    definition = (data.get("versions", {}).get("latest", {}) or {}).get(
        "definition", {}
    )
    return {t.get("type", "") for t in definition.get("tools", [])}


def ask(project: str, token: str, question: str) -> dict[str, Any]:
    body = {
        "input": question,
        "agent_reference": {"name": AGENT_NAME, "type": "agent_reference"},
    }
    return _http("POST", f"{project}/openai/v1/responses", token, json=body)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "--all", action="store_true", help="run the three rehearsal questions"
    )
    ap.add_argument("--question", help="ask a single ad hoc question")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    if not (args.all or args.question):
        ap.error("pass --all or --question")

    project = os.environ.get("FOUNDRY_PROJECT_ENDPOINT", "").rstrip("/")
    if not project:
        raise SystemExit("Set FOUNDRY_PROJECT_ENDPOINT")
    token = _token()

    lines = [
        "# va-benefits-assistant transcript",
        "",
        "Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.",
        "",
    ]
    if args.question:
        text, cites = extract_answer(ask(project, token, args.question))
        print(text)
        lines += [f"## {args.question}", "", text, "", f"Citations: {cites}", ""]
    else:
        from data_generation.generators.va import policy_corpus

        frames = policy_corpus.build(None, args.seed, policy_corpus.DEFAULT_COUNT)
        questions = pick_policy_questions(
            frames["bronze_va_benefitsqa_documents"],
            frames["bronze_va_benefitsqa_facts"],
        )
        for n, q in enumerate(questions, start=1):
            text, cites = extract_answer(ask(project, token, q["question"]))
            ok, cited = check_policy(text, cites, q)
            print(
                f"[{n}] {q['question']}\n{text}\ncitations: {cites}\nexpected '{q['expected']}': {'PASS' if ok else 'MISS'}; source cited: {'yes' if cited else 'no'}\n"
            )
            lines += [
                f"## Q{n} (policy): {q['question']}",
                "",
                text,
                "",
                f"- Citations: {cites}",
                f"- Expected substring `{q['expected']}` ({q['doc_id']}): {'PASS' if ok else 'MISS'}",
                f"- Source title cited: {'yes' if cited else 'no'}",
                "",
            ]
        if "fabric_iq_preview" in agent_tool_types(project, token):
            text, cites = extract_answer(ask(project, token, DATA_QUESTION))
            print(f"[3] {DATA_QUESTION}\n{text}\n")
            lines += [f"## Q3 (data): {DATA_QUESTION}", "", text, ""]
        else:
            notice = "Fabric data agent tool is not attached; data question skipped."
            print(f"[3] SKIPPED: {notice}")
            lines += ["## Q3 (data)", "", f"SKIPPED: {notice}", ""]

    out = _safe_out(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"transcript: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
