"""model._query_schema: retry when the SQL endpoint picks us as the deadlock victim."""

from __future__ import annotations

from unittest import mock

import pytest

from scripts.demo_deploy import model

ROWS = [("gold_a", "id", "int")]
DEADLOCK = Exception("40001", "[40001] Transaction was deadlocked on lock resources")


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(model.time, "sleep", lambda _s: None)


def _connection(*outcomes: Exception | None) -> mock.Mock:
    cn = mock.Mock()
    cn.cursor.return_value.execute.side_effect = list(outcomes)
    cn.cursor.return_value.fetchall.return_value = ROWS
    return cn


def test_retries_after_a_deadlock() -> None:
    cn = _connection(DEADLOCK, None)
    assert model._query_schema(cn) == ROWS
    assert cn.cursor.return_value.execute.call_count == 2


def test_gives_up_after_the_last_attempt() -> None:
    cn = _connection(*[DEADLOCK] * 3)
    with pytest.raises(Exception, match="deadlocked"):
        model._query_schema(cn, attempts=3)
    assert cn.cursor.return_value.execute.call_count == 3


def test_other_errors_are_not_retried() -> None:
    cn = _connection(Exception("28000", "login failed"))
    with pytest.raises(Exception, match="login failed"):
        model._query_schema(cn)
    assert cn.cursor.return_value.execute.call_count == 1
