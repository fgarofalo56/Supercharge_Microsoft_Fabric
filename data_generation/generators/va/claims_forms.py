"""Synthetic disability-claim intake forms for the VA claims document-intelligence flagship.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. The form layout is invented ("Sample Disability
Claim Intake Form") and is NOT a replica of any real VA form.

Three outputs share one deterministic generator:

* ``bronze_va_claimsdi_ground_truth`` - one row per form (the answer key).
* ``bronze_va_claimsdi_extracted`` - a *simulated* extraction in the same long
  shape the live extractor writes (``doc_id, field_name, value, confidence,
  page``) with ~4% OCR-style noise, so ``local-run`` works without Azure.
* ``render_pdfs`` - renders the same forms as PDFs (fpdf2, imported lazily),
  each page stamped "SAMPLE - synthetic", for Document Intelligence.

CLI (from the repo root)::

    PYTHONPATH=data_generation python -m generators.va.claims_forms \
        --out-dir temp/va-mission-showcase/pdfs --count 200
"""

from __future__ import annotations

import argparse
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from . import _dims

KEY = "va_claimsdi"
STEMS = ["bronze_va_claimsdi_ground_truth", "bronze_va_claimsdi_extracted"]
DEFAULT_COUNT = 200

FORM_TITLE = "Sample Disability Claim Intake Form"
STAMP = "SAMPLE - synthetic"  # latin-1 safe for the PDF core fonts
NOISE_RATE = 0.04

# field_name -> (printed label, page)
FIELDS: dict[str, tuple[str, int]] = {
    "claim_id": ("Claim ID", 1),
    "veteran_name": ("Veteran Name", 1),
    "file_number": ("File Number", 1),
    "claim_type": ("Claim Type", 1),
    "date_received": ("Date Received", 1),
    "service_branch": ("Service Branch", 1),
    "service_era": ("Service Era", 1),
    "processing_center": ("Processing Center", 1),
    "conditions_claimed": ("Conditions Claimed", 2),
    "signature_date": ("Signature Date", 2),
}
LABEL_TO_FIELD = {label.lower(): name for name, (label, _) in FIELDS.items()}

CLAIM_TYPES = ("Original", "Increase", "Supplemental", "Secondary Condition")
CLAIM_TYPE_WEIGHTS = (0.34, 0.30, 0.20, 0.16)
CONDITIONS = (
    "Tinnitus",
    "Hearing loss",
    "Lumbar strain",
    "Knee instability",
    "Migraine",
    "Sleep apnea",
    "Anxiety disorder",
    "Shoulder impingement",
    "Plantar fasciitis",
    "Sinusitis",
    "Hypertension",
    "Radiculopathy",
)
PROCESSING_CENTERS = (
    "Northgate Claims Center",
    "Riverbend Claims Center",
    "Cedarfield Claims Center",
    "Stonebrook Claims Center",
    "Lakemont Claims Center",
    "Pinehurst Claims Center",
    "Westvale Claims Center",
    "Eastmoor Claims Center",
)
_FIRST = (
    "Alden", "Briar", "Corin", "Dara", "Elias", "Fenn", "Greta", "Hollis",
    "Ines", "Jorin", "Kessa", "Lorne", "Mira", "Navin", "Odell", "Petra",
    "Quill", "Rhea", "Soren", "Tamsin", "Ulric", "Vesna", "Wren", "Yara",
)  # fmt: skip
_LAST = (
    "Ashgrove", "Bellwether", "Carrow", "Dunmore", "Ellery", "Fairbank",
    "Garrow", "Holloway", "Ironside", "Jessamy", "Kingsley", "Lockridge",
    "Marlowe", "Northcott", "Oakhurst", "Pemberly", "Quartermain", "Rookwood",
    "Stanhope", "Thornbury", "Underhill", "Vance", "Whitlock", "Yarrow",
)  # fmt: skip

_OCR_SWAPS = {"0": "O", "O": "0", "1": "l", "l": "1", "S": "5", "5": "S", "B": "8"}


def _rng(seed: int, stream: int) -> np.random.Generator:
    return np.random.default_rng([seed, 62, stream])


def normalize(value: object) -> str:
    """Scoring normalisation: casefold and collapse whitespace."""
    return " ".join(str(value).casefold().split())


def ground_truth(seed: int = 42, records: int = DEFAULT_COUNT) -> pd.DataFrame:
    """One row per form; every value is invented."""
    n = int(records)
    rng = _rng(seed, 1)
    days = (pd.Timestamp(_dims.FY_END) - pd.Timestamp(_dims.FY_START)).days
    start = pd.Timestamp(_dims.FY_START)
    rows = []
    for i in range(n):
        received = start + timedelta(days=int(rng.integers(10, days + 1)))
        signed = received - timedelta(days=int(rng.integers(0, 11)))
        n_cond = int(rng.integers(1, 4))
        conds = rng.choice(len(CONDITIONS), size=n_cond, replace=False)
        rows.append(
            {
                "doc_id": f"doc_{i + 1:04d}",
                "claim_id": f"CLM-{received.year}-{int(rng.integers(0, 10**6)):06d}",
                "veteran_name": (
                    f"{_FIRST[int(rng.integers(len(_FIRST)))]} "
                    f"{_LAST[int(rng.integers(len(_LAST)))]}"
                ),
                "file_number": f"SYN-{int(rng.integers(0, 10**8)):08d}",
                "claim_type": str(rng.choice(CLAIM_TYPES, p=CLAIM_TYPE_WEIGHTS)),
                "date_received": received.strftime("%Y-%m-%d"),
                "conditions_claimed": "; ".join(CONDITIONS[int(c)] for c in conds),
                "service_branch": str(
                    rng.choice(_dims.BRANCHES, p=_dims.BRANCH_WEIGHTS)
                ),
                "service_era": str(
                    rng.choice(_dims.SERVICE_ERAS, p=_dims.SERVICE_ERA_WEIGHTS)
                ),
                "processing_center": str(rng.choice(PROCESSING_CENTERS)),
                "signature_date": signed.strftime("%Y-%m-%d"),
            }
        )
    cols = ["doc_id", *FIELDS]
    return pd.DataFrame(rows, columns=cols)


def _ocr_noise(value: str, rng: np.random.Generator) -> str:
    """Corrupt ``value`` the way a scan might; always returns a different string."""
    mode = int(rng.integers(0, 4))
    chars = list(value)
    if mode == 0:
        idx = [i for i, c in enumerate(chars) if c in _OCR_SWAPS]
        if idx:
            j = idx[int(rng.integers(len(idx)))]
            chars[j] = _OCR_SWAPS[chars[j]]
            return "".join(chars)
        mode = 1
    if mode == 1 and len(chars) > 2:
        del chars[int(rng.integers(len(chars)))]
    elif mode == 2:
        j = int(rng.integers(len(chars)))
        chars.insert(j, chars[j])
    else:
        chars.insert(int(rng.integers(1, len(chars) + 1)), " ")
    out = "".join(chars)
    return out if out != value else value + "."


def simulated_extraction(
    truth: pd.DataFrame, seed: int = 42, noise_rate: float = NOISE_RATE
) -> pd.DataFrame:
    """Long-shape extraction with OCR-style noise on ~``noise_rate`` of values."""
    rng = _rng(seed, 2)
    rows = []
    for rec in truth.to_dict("records"):
        for name, (_, page) in FIELDS.items():
            value = str(rec[name])
            if rng.random() < noise_rate:
                value = _ocr_noise(value, rng)
                conf = float(rng.uniform(0.42, 0.84))
            elif rng.random() < 0.01:
                conf = float(rng.uniform(0.70, 0.85))  # unsure but correct
            else:
                conf = float(rng.uniform(0.90, 0.995))
            rows.append(
                {
                    "doc_id": rec["doc_id"],
                    "field_name": name,
                    "value": value,
                    "confidence": round(conf, 3),
                    "page": page,
                }
            )
    df = pd.DataFrame(
        rows, columns=["doc_id", "field_name", "value", "confidence", "page"]
    )
    df["confidence"] = df["confidence"].astype("float64")
    df["page"] = df["page"].astype("int64")
    return df


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    truth = ground_truth(seed, records)
    return {
        "bronze_va_claimsdi_ground_truth": truth,
        "bronze_va_claimsdi_extracted": simulated_extraction(truth, seed),
    }


def render_pdfs(
    out_dir: Path | str, seed: int = 42, count: int = DEFAULT_COUNT
) -> list[Path]:
    """Render ``count`` two-page forms to ``out_dir`` (``doc_NNNN.pdf``).

    Labels are printed as ``Label: value`` lines so prebuilt-layout key-value
    extraction can read them. fpdf2 is imported lazily.
    """
    try:
        from fpdf import FPDF
    except ImportError as exc:  # pragma: no cover - exercised only without fpdf2
        raise RuntimeError(
            "fpdf2 is required to render PDFs: pip install fpdf2"
        ) from exc

    class _Form(FPDF):
        def footer(self) -> None:
            self.set_y(-15)
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(170, 30, 30)
            self.cell(0, 8, f"{STAMP} - not an official VA form", align="C")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    truth = ground_truth(seed, count)
    paths: list[Path] = []
    for rec in truth.to_dict("records"):
        pdf = _Form(format="Letter")
        pdf.set_compression(False)  # keep text greppable for the stamp check
        pdf.set_auto_page_break(auto=False)
        pdf.set_title(f"{FORM_TITLE} - {STAMP}")
        for page in (1, 2):
            pdf.add_page()
            pdf.set_font("Helvetica", "B", 15)
            pdf.set_text_color(0, 0, 0)
            pdf.cell(0, 10, f"{FORM_TITLE} - {STAMP}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(
                0, 6, f"Page {page} of 2. Fictional layout, synthetic data.",
                new_x="LMARGIN", new_y="NEXT",
            )  # fmt: skip
            pdf.ln(6)
            pdf.set_font("Helvetica", "", 12)
            for name, (label, fpage) in FIELDS.items():
                if fpage != page:
                    continue
                pdf.cell(0, 11, f"{label}: {rec[name]}", new_x="LMARGIN", new_y="NEXT")
            # diagonal-free mid-page watermark (light grey)
            pdf.set_y(150)
            pdf.set_font("Helvetica", "B", 28)
            pdf.set_text_color(210, 210, 210)
            pdf.cell(0, 20, STAMP, align="C")
        path = out / f"{rec['doc_id']}.pdf"
        pdf.output(str(path))
        paths.append(path)
    return paths


def _safe_path(raw: str) -> Path:
    """CLI paths must stay under the working directory (no traversal)."""
    base = Path.cwd().resolve()
    path = (base / raw).resolve()
    if base not in path.parents:
        raise SystemExit(f"--out-dir must stay under {base}")
    return path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Render synthetic claim-form PDFs.")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--count", type=int, default=DEFAULT_COUNT)
    args = p.parse_args(argv)
    if not 1 <= args.count <= 5000:
        p.error("--count must be between 1 and 5000")
    out_dir = _safe_path(args.out_dir)
    paths = render_pdfs(out_dir, args.seed, args.count)
    print(f"Rendered {len(paths)} PDFs to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
