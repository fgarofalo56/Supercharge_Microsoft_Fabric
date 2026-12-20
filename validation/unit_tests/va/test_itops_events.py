"""Offline tests for the VA IT-ops generator and Event Hubs producer."""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "va_itops_producer", _ROOT / "scripts" / "va_ai" / "itops_producer.py"
)
prod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prod)

from data_generation.generators.va import itops_events as ev

# `datetime.UTC` is Python 3.11+ only; the lint target is still py310.
UTC = timezone.utc

COLS = [
    "event_id",
    "event_time",
    "service",
    "facility_id",
    "region",
    "severity",
    "latency_ms",
    "error_rate",
    "incident_flag",
]


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return ev.generate(seed=42, records=20_000)


def test_registry_attrs():
    assert ev.KEY == "va_itops_events"
    assert ev.STEMS == ["bronze_va_itops_events"]
    assert 0 < ev.DEFAULT_COUNT <= 500_000


def test_deterministic(df):
    pd.testing.assert_frame_equal(df, ev.generate(seed=42, records=20_000))
    assert not df.equals(ev.generate(seed=7, records=20_000))


def test_schema_and_dtypes(df):
    assert list(df.columns) == COLS
    assert df["latency_ms"].dtype == "int64"
    assert df["error_rate"].dtype == "float64"
    assert df["incident_flag"].dtype == bool
    assert df["event_id"].is_unique
    assert df["error_rate"].between(0, 1).all()
    assert (df["latency_ms"] > 0).all()
    assert set(df["service"]) == set(ev.SERVICES)


def test_severity_values(df):
    assert set(df["severity"]) <= set(ev.SEVERITIES)
    assert {"Info", "Error"} <= set(df["severity"])


def test_error_episodes_present(df):
    frac = (df["error_rate"] > 0.05).mean()
    assert 0.005 < frac < 0.25
    bad = df[df["error_rate"] > 0.05]
    assert bad["severity"].isin(["Error", "Critical"]).all()


def test_batch_window_pinned(df):
    t = pd.to_datetime(df["event_time"], utc=True)
    assert t.min() >= pd.Timestamp("2026-09-01", tz="UTC")
    assert t.max() <= pd.Timestamp("2026-09-30 23:59:59", tz="UTC")
    assert t.is_monotonic_increasing


def test_build_writes_parquet(tmp_path):
    out = ev.build(tmp_path, seed=1, records=500)
    assert (tmp_path / "bronze_va_itops_events.parquet").exists()
    assert len(out["bronze_va_itops_events"]) == 500
    assert len(pd.read_parquet(tmp_path / "bronze_va_itops_events.parquet")) == 500


def test_iter_events_valid_and_deterministic():
    start = datetime(2026, 12, 1, tzinfo=UTC)
    a = list(islice(ev.iter_events(seed=3, start=start, rate_per_sec=5), 2000))
    b = list(islice(ev.iter_events(seed=3, start=start, rate_per_sec=5), 2000))
    assert a == b
    assert set(a[0]) == set(COLS)
    assert a[0]["event_time"].endswith("Z")
    assert any(e["error_rate"] > 0.05 for e in a)
    json.dumps(a[0])


def test_iter_events_default_uses_current_time():
    first = next(ev.iter_events(seed=1))
    assert first["event_time"][:4] >= "2026"


# --- producer -------------------------------------------------------------


def test_minutes_required():
    with pytest.raises(SystemExit):
        prod.build_parser().parse_args(["--dry-run"])


@pytest.mark.parametrize("flag", [["--minutes", "0"], ["--minutes", "121"]])
def test_minutes_capped(flag):
    with pytest.raises(SystemExit):
        prod.build_parser().parse_args(["--dry-run", *flag])


def test_rate_capped():
    with pytest.raises(SystemExit):
        prod.build_parser().parse_args(["--minutes", "1", "--rate", "51"])
    args = prod.build_parser().parse_args(["--minutes", "1", "--rate", "50"])
    assert args.rate == 50


def test_dry_run_emits_json_without_azure(monkeypatch, capsys):
    boom = MagicMock(side_effect=AssertionError("Azure touched"))
    monkeypatch.setattr(prod, "EventHubProducerClient", boom)
    monkeypatch.setattr(prod, "DefaultAzureCredential", boom)
    assert prod.main(["--dry-run", "--minutes", "1", "--rate", "2"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 120
    assert set(json.loads(lines[0])) == set(COLS)
    boom.assert_not_called()


def test_missing_namespace_errors(monkeypatch):
    monkeypatch.delenv(prod.NAMESPACE_ENV, raising=False)
    assert prod.main(["--minutes", "1"]) == 2


def test_sends_batches_and_closes(monkeypatch):
    client = MagicMock()
    batch = MagicMock()
    client.create_batch.return_value = batch
    factory = MagicMock(return_value=client)
    cred = MagicMock(return_value="cred")
    monkeypatch.setattr(prod, "EventHubProducerClient", factory)
    monkeypatch.setattr(prod, "DefaultAzureCredential", cred)
    monkeypatch.setattr(prod, "EventData", lambda body: body)
    monkeypatch.setattr(prod.time, "sleep", lambda _s: None)
    rc = prod.main(
        ["--namespace", "ns.example.invalid", "--minutes", "1", "--rate", "3"]
    )
    assert rc == 0
    factory.assert_called_once_with(
        fully_qualified_namespace="ns.example.invalid",
        eventhub_name="va-itops",
        credential="cred",
    )
    assert client.send_batch.call_count == 60
    assert batch.add.call_count == 180
    client.close.assert_called_once()


def test_keyboard_interrupt_closes_client(monkeypatch):
    client = MagicMock()
    client.send_batch.side_effect = KeyboardInterrupt
    monkeypatch.setattr(prod, "EventHubProducerClient", MagicMock(return_value=client))
    monkeypatch.setattr(prod, "DefaultAzureCredential", MagicMock())
    monkeypatch.setattr(prod, "EventData", lambda body: body)
    assert prod.main(["--namespace", "ns.example.invalid", "--minutes", "1"]) == 0
    client.close.assert_called_once()
