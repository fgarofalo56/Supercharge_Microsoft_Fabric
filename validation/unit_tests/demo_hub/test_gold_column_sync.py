"""model.sync_gold_columns: sync again when a gold table is missing (#259)."""

from __future__ import annotations

from typing import Any

import pytest

from scripts.demo_deploy import fabric, model

SQL = {"id": "ep", "connectionString": "server"}
TABLES = ["gold_a", "gold_b"]
COL = [("id", "int")]


class Endpoint:
    """Plays one (sync statuses, tables with columns) pair per attempt."""

    def __init__(self, *rounds: tuple[dict[str, str], list[str]]) -> None:
        self.rounds = list(rounds)
        self.syncs = 0
        self.sleeps: list[float] = []

    def refresh(self, _ws: str, _ep: str) -> dict[str, str]:
        self.syncs += 1
        return self.rounds[self.syncs - 1][0]

    def fetch(self, _server: str, _db: str, _tables: list[str]) -> model.Columns:
        return {t: COL for t in self.rounds[self.syncs - 1][1]}


def _play(monkeypatch: pytest.MonkeyPatch, *rounds: Any) -> Endpoint:
    ep = Endpoint(*rounds)
    monkeypatch.setattr(fabric, "refresh_sql_metadata", ep.refresh)
    monkeypatch.setattr(model, "fetch_columns_sql", ep.fetch)
    monkeypatch.setattr(model.time, "sleep", ep.sleeps.append)
    return ep


def test_one_sync_is_enough_when_every_table_has_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # NotRun is a normal status, not a failure, so it must not cost a retry.
    ep = _play(monkeypatch, ({"gold_a": "Success", "gold_b": "NotRun"}, TABLES))
    assert model.sync_gold_columns("ws", SQL, "lh_gold", TABLES).keys() == set(TABLES)
    assert (ep.syncs, ep.sleeps) == (1, [])


def test_table_that_appears_on_the_second_try(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ep = _play(monkeypatch, ({}, ["gold_a"]), ({}, TABLES))
    assert model.sync_gold_columns("ws", SQL, "lh_gold", TABLES).keys() == set(TABLES)
    assert (ep.syncs, ep.sleeps) == (2, [30])
    assert "gold_b" in capsys.readouterr().out


def test_failed_sync_is_retried_even_when_old_columns_exist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ep = _play(monkeypatch, ({"gold_b": "Failure"}, TABLES), ({}, TABLES))
    model.sync_gold_columns("ws", SQL, "lh_gold", TABLES)
    assert ep.syncs == 2


def test_failure_of_a_table_the_use_case_does_not_need_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ep = _play(monkeypatch, ({"scratch": "Failure"}, TABLES))
    model.sync_gold_columns("ws", SQL, "lh_gold", TABLES)
    assert ep.syncs == 1


def test_gives_up_after_three_tries_and_returns_what_it_has(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ep = _play(monkeypatch, *[({}, ["gold_a"])] * 3)
    assert model.sync_gold_columns("ws", SQL, "lh_gold", TABLES) == {"gold_a": COL}
    assert (ep.syncs, ep.sleeps) == (3, [30, 30])
    assert "warning" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("result", "want"),
    [
        (
            {
                "value": [
                    {"tableName": "gold_a", "status": "Success"},
                    {"tableName": "dbo.gold_b", "status": "Failure"},
                ]
            },
            {"gold_a": "Success", "gold_b": "Failure"},
        ),
        ({"status": "Succeeded"}, {}),  # poll_lro can return the operation itself
        ("", {}),
    ],
)
def test_refresh_returns_the_status_of_each_table(
    monkeypatch: pytest.MonkeyPatch, result: Any, want: dict[str, str]
) -> None:
    monkeypatch.setattr(fabric, "lro", lambda *_a, **_k: result)
    assert fabric.refresh_sql_metadata("ws", "ep") == want
