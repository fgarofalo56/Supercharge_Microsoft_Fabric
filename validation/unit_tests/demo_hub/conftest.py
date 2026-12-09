"""Make ``scripts.demo_deploy`` importable from the repo root."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def _not_in_github_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    """CI sets GITHUB_ACTIONS=true, which makes state.ci_mask print ``::add-mask::``
    lines. Tests assert exact stdout, so run them as a local process; the masking
    test opts back in with monkeypatch.setenv."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
