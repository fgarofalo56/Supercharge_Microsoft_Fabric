"""DAX smoke under a service principal: executeQueries is documented as unsupported
for SPs on SSO-enabled (Direct Lake) models, so a 401 there is skipped, not fatal."""

from __future__ import annotations

import base64
import json
from typing import TYPE_CHECKING, Any

import pytest

from scripts.demo_deploy import model

if TYPE_CHECKING:
    from collections.abc import Callable

UNAUTHORIZED = {"error": {"code": "PowerBINotAuthorizedException"}}
OK = {"results": [{"tables": [{"rows": [{"[x]": 1}]}]}]}


def _jwt(claims: dict[str, Any]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"h.{body}.s"


def _patch(
    monkeypatch: pytest.MonkeyPatch,
    status: int,
    res: dict[str, Any],
    claims: dict[str, Any],
) -> None:
    pbi: Callable[..., tuple[int, dict[str, Any]]] = lambda *a, **k: (status, res)  # noqa: E731
    monkeypatch.setattr(model.f, "pbi", pbi)
    monkeypatch.setattr(model.f, "token", lambda resource="": _jwt(claims))


def test_rows_reported_on_success(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, 200, OK, {"idtyp": "app"})
    assert model.smoke_dax("ws", "m", "EVALUATE {1}") == "rows: 1"


def test_401_as_service_principal_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, 401, UNAUTHORIZED, {"idtyp": "app", "tid": "t"})
    assert model.smoke_dax("ws", "m", "EVALUATE {1}") == model.SP_DAX_SKIP


def test_401_as_user_still_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, 401, UNAUTHORIZED, {"upn": "u@example.test"})
    with pytest.raises(RuntimeError, match="DAX failed: 401"):
        model.smoke_dax("ws", "m", "EVALUATE {1}")


def test_other_errors_as_service_principal_still_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch(
        monkeypatch,
        400,
        {"error": {"code": "DatasetExecuteQueriesError"}},
        {"idtyp": "app"},
    )
    with pytest.raises(RuntimeError, match="DAX failed: 400"):
        model.smoke_dax("ws", "m", "EVALUATE {1}")
