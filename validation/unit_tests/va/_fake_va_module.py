"""Test-only fixture: a valid VA generator module (copied into a temp package)."""

from __future__ import annotations

import pandas as pd

KEY = "va_fake"
STEMS = ["bronze_va_fake_rows"]
DEFAULT_COUNT = 10
REQUIRES_ENV = ("VA_FAKE_ENV",)


def build(output_dir, seed: int, records: int) -> dict[str, pd.DataFrame]:
    return {STEMS[0]: pd.DataFrame({"n": range(records), "seed": seed})}
