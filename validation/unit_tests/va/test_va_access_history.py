"""History window for the veteran access demo (generator key ``va_access``).

``--dataset va_access`` resolves to ``programs/va_access.py``, not ``va/health_access.py``.
The metrics are synthetic and stay labelled as such at every window length.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest  # noqa: TC002

from data_generation.generators.programs.va_access import ENV_VAR, VaAccessGenerator

FIXTURE = (
    Path(__file__).parent.parent / "programs" / "fixtures" / "va_facilities_fixture.csv"
)


def test_210_day_window_gives_at_least_six_months(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(ENV_VAR, str(FIXTURE))
    end = datetime(2026, 12, 17)
    gen = VaAccessGenerator(seed=1, start_date=end - timedelta(days=210), end_date=end)
    m = gen.generate_all()["bronze_va_access_metrics"]
    assert m["metric_month"].nunique() >= 6
    assert m["is_synthetic"].all()
    # one row per facility and month: no near-empty month
    assert m.groupby("metric_month").size().nunique() == 1
