"""Synthetic benefits-policy corpus for the VA benefits-assistant (RAG) demo.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

``build`` returns two tables:

* ``bronze_va_benefitsqa_documents`` -- ~40 invented policy documents.
* ``bronze_va_benefitsqa_facts`` -- ground-truth Q/A facts (question, expected
  answer substring, source ``doc_id``) used to rehearse and check the assistant.

Every number, form name and rule is invented from templates plus the seed. The
corpus size is fixed by the templates, so ``records`` is accepted for registry
compatibility but does not change the output.
"""

from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

KEY = "va_benefitsqa"
STEMS = ["bronze_va_benefitsqa_documents", "bronze_va_benefitsqa_facts"]
DEFAULT_COUNT = 40
REQUIRES_ENV: tuple[str, ...] = ()

HEADER = "Sample – synthetic policy text"
DISCLAIMER = (
    "Demo built with synthetic data. Not an official U.S. Department of "
    "Veterans Affairs system and not endorsed by VA."
)

DOC_COLUMNS = ["doc_id", "title", "category", "doc_type", "body"]
FACT_COLUMNS = ["fact_id", "question", "expected_answer", "doc_id", "category"]

# slug, display name, benefit noun phrase, form number base, applicant phrase
_CATEGORIES = [
    ("disability", "Disability Compensation", "monthly disability payment", 10),
    ("education", "Education Benefits", "tuition and housing support", 20),
    ("homeloan", "Home Loan Guaranty", "home loan guaranty certificate", 30),
    ("health", "Health Care Enrollment", "health care enrollment", 40),
    ("pension", "Pension", "needs-based pension payment", 50),
    ("burial", "Burial and Memorial Benefits", "burial allowance", 60),
]

_DOC_TYPES = ["guide", "faq", "steps", "appeal", "checklist", "tips"]


def _wrap(title: str, paragraphs: list[str]) -> str:
    body = "\n\n".join(paragraphs)
    return f"{HEADER}\n\n# {title}\n\n{body}\n\n{DISCLAIMER}\n"


def _category_docs(
    rng: random.Random, slug: str, name: str, noun: str, form_base: int
) -> list[dict]:
    """Six documents (and facts) for one benefit category."""
    form = f"Sample Form 21-X{form_base + rng.randint(1, 9)}"
    appeal_form = f"Sample Form 20-R{rng.randint(10, 99)}"
    target_days = rng.randint(60, 140)
    min_days = rng.randint(60, 180)
    window = rng.randint(30, 120)
    rate = rng.randint(120, 480) * 10
    upload_mb = rng.randint(8, 40)
    respond_days = rng.randint(10, 45)
    review_days = rng.randint(90, 300)
    lower = name.lower()
    out: list[dict] = []

    def add(
        dtype: str, title: str, paras: list[str], qa: list[tuple[str, str]]
    ) -> None:
        out.append(
            {
                "category": name,
                "doc_type": dtype,
                "title": title,
                "paras": paras,
                "qa": qa,
            }
        )

    add(
        "guide",
        f"Sample Guide: {name} Overview",
        [
            f"This invented guide explains the {lower} program in the demo scenario. "
            f"A {noun} is requested with {form}. The demo processing target for a "
            f"complete {lower} request is {target_days} days from the date the "
            "request is marked complete.",
            f"In this fictional program the sample monthly reference amount is "
            f"${rate:,}. Real programs set their own rules; nothing here is a "
            "statement about any real benefit.",
        ],
        [
            (
                f"What is the demo processing target for a complete {lower} request?",
                f"{target_days} days",
            ),
            (f"Which form starts a {lower} request?", form),
        ],
    )
    add(
        "faq",
        f"Sample FAQ: {name} Eligibility",
        [
            f"Q: Who can apply for {lower} in this scenario?\n"
            f"A: A fictional applicant needs at least {min_days} days of qualifying "
            "sample service and a discharge classified as Sample Class A or B.",
            f"Q: Is there a deadline to apply?\nA: Sample applicants have {window} "
            f"days after a sample separation date to file with {form} to keep the "
            "earliest effective date.",
        ],
        [
            (
                f"How many days of qualifying service does the {lower} FAQ require?",
                f"{min_days} days of qualifying sample service",
            ),
            (
                f"How many days after separation can an applicant file for {lower} "
                "and keep the earliest effective date?",
                f"{window} days after a sample separation date",
            ),
        ],
    )
    add(
        "steps",
        f"Sample Claim Process: {name} Steps",
        [
            f"Step 1: Submit {form} online or by mail.\n"
            "Step 2: The sample intake team confirms the request is complete.\n"
            f"Step 3: If evidence is missing, a Sample Evidence Request is sent and "
            f"the applicant has {respond_days} days to respond.\n"
            "Step 4: A sample reviewer prepares a decision.\n"
            "Step 5: A decision letter is issued with appeal options.",
            f"The demo processing target is {target_days} days after step 2.",
        ],
        [
            (
                f"How many days does an applicant have to respond to a Sample "
                f"Evidence Request in the {lower} process?",
                f"{respond_days} days to respond",
            )
        ],
    )
    add(
        "appeal",
        f"Sample Appeal Options: {name}",
        [
            "An applicant who disagrees with a sample decision may choose one of "
            "three invented paths: Sample Higher-Level Review, Sample Supplemental "
            "Submission, or Sample Board Hearing.",
            f"Each path starts with {appeal_form} filed within {window} days of "
            f"the decision letter. The demo review target is {review_days} days.",
        ],
        [
            (
                f"Which form starts an appeal of a {lower} decision?",
                appeal_form,
            ),
            (
                f"What is the demo review target for a {lower} appeal?",
                f"{review_days} days",
            ),
        ],
    )
    add(
        "checklist",
        f"Sample Document Checklist: {name}",
        [
            f"Gather these invented items before filing {form}: a sample service "
            "record summary, a sample identity statement, and any sample supporting "
            "statements.",
            f"Uploaded files may not exceed {upload_mb} MB each and must be PDF or "
            "image format in this scenario.",
        ],
        [
            (
                f"What is the maximum upload size for {lower} documents?",
                f"{upload_mb} MB each",
            )
        ],
    )
    add(
        "tips",
        f"Sample Tips: Avoiding Delays in {name}",
        [
            f"The most common invented cause of delay is an incomplete {form}. "
            "Check every section and sign the sample declaration.",
            f"Respond to any Sample Evidence Request within {respond_days} days. "
            f"A request that stays incomplete past {target_days} days is closed "
            "without a decision in this scenario.",
        ],
        [
            (
                f"What is the most common cause of delay for {lower} requests?",
                f"an incomplete {form}",
            )
        ],
    )
    return out


def _general_docs(rng: random.Random) -> list[dict]:
    hours = rng.randint(6, 12)
    wait = rng.randint(5, 25)
    pages = rng.randint(200, 900)
    retain = rng.randint(3, 9)
    return [
        {
            "category": "General",
            "doc_type": "glossary",
            "title": "Sample Glossary of Benefit Terms",
            "paras": [
                "Sample Evidence Request: a notice asking for more information. "
                "Effective date: the date a sample benefit starts. Sample Class A "
                "and B: invented discharge classes used only in this demo."
            ],
            "qa": [
                (
                    "What is a Sample Evidence Request?",
                    "a notice asking for more information",
                )
            ],
        },
        {
            "category": "General",
            "doc_type": "contact",
            "title": "Sample Contact Options",
            "paras": [
                f"The fictional help line is open {hours} hours a day and the "
                f"average invented wait is {wait} minutes. Chat is available in "
                "the sample portal at all hours."
            ],
            "qa": [
                (
                    "How long is the average wait on the sample help line?",
                    f"{wait} minutes",
                )
            ],
        },
        {
            "category": "General",
            "doc_type": "accessibility",
            "title": "Sample Accessibility and Language Support",
            "paras": [
                "Sample forms are offered in large print and screen-reader "
                f"friendly formats. Printed guides run about {pages} pages in "
                "this scenario; the online version is searchable."
            ],
            "qa": [
                (
                    "What formats are sample forms offered in for accessibility?",
                    "large print and screen-reader friendly formats",
                )
            ],
        },
        {
            "category": "General",
            "doc_type": "records",
            "title": "Sample Records Retention Notice",
            "paras": [
                f"Sample case files are kept for {retain} years after a final "
                "decision in this scenario. Applicants may request a copy of "
                "their sample file at any time."
            ],
            "qa": [
                (
                    "How long are sample case files kept after a final decision?",
                    f"{retain} years",
                )
            ],
        },
    ]


def _all_docs(seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = random.Random(seed)
    specs: list[dict] = []
    for slug, name, noun, base in _CATEGORIES:
        specs.extend(_category_docs(rng, slug, name, noun, base))
    specs.extend(_general_docs(rng))

    docs: list[dict] = []
    facts: list[dict] = []
    for i, spec in enumerate(specs, start=1):
        doc_id = f"VA-POL-{i:03d}"
        docs.append(
            {
                "doc_id": doc_id,
                "title": spec["title"],
                "category": spec["category"],
                "doc_type": spec["doc_type"],
                "body": _wrap(spec["title"], spec["paras"]),
            }
        )
        for q, a in spec["qa"]:
            facts.append(
                {
                    "fact_id": f"VA-FACT-{len(facts) + 1:03d}",
                    "question": q,
                    "expected_answer": a,
                    "doc_id": doc_id,
                    "category": spec["category"],
                }
            )
    return (
        pd.DataFrame(docs, columns=DOC_COLUMNS),
        pd.DataFrame(facts, columns=FACT_COLUMNS),
    )


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``. Writes nothing; ``records`` is ignored."""
    docs, facts = _all_docs(seed)
    return {STEMS[0]: docs, STEMS[1]: facts}


def write_markdown(out_dir: Path | str, seed: int = 42) -> list[Path]:
    """Emit each document as ``<doc_id>.md`` under ``out_dir``."""
    docs, _ = _all_docs(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for row in docs.itertuples(index=False):
        p = out / f"{row.doc_id}.md"
        p.write_text(str(row.body), encoding="utf-8")
        paths.append(p)
    return paths
