"""capacity.py: close-out SKU and env-driven IDs."""

import pytest

from scripts.demo_deploy import capacity


def test_close_sku() -> None:
    assert capacity.TARGET_SKU_AT_CLOSE == "F16"


def test_resource_id_from_env_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(capacity.ENV_RESOURCE_ID, raising=False)
    with pytest.raises(RuntimeError):
        capacity.resource_id()
    monkeypatch.setenv(capacity.ENV_RESOURCE_ID, "/subscriptions/x")
    assert capacity.resource_id() == "/subscriptions/x"


def test_close_out_scales_to_target(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_az(args: list[str]) -> dict:
        calls.append(args)
        return {"sku": {"name": "F16"}, "properties": {"state": "Active"}}

    monkeypatch.setattr(capacity.f, "az_json", fake_az)
    result = capacity.close_out("/rid")
    assert result == {"sku": "F16", "state": "Active"}
    assert "sku.name=F16" in calls[0]
