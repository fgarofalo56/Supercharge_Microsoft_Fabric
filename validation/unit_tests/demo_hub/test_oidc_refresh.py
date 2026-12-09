"""GitHub OIDC re-login: azure/login's assertion expires in minutes, so a long
`hub up` must re-login with a fresh id token before fetching new tokens."""

from __future__ import annotations

import io
import json
import subprocess
from typing import TYPE_CHECKING, Any

from scripts.demo_deploy import fabric

if TYPE_CHECKING:
    import pytest

OIDC_ENV = {
    "GITHUB_ACTIONS": "true",
    "ACTIONS_ID_TOKEN_REQUEST_URL": "https://example.invalid/idtoken?api-version=2.0",
    "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "request-token",
    "AZURE_CLIENT_ID": "00000000-0000-0000-0000-0000000000c1",
    "AZURE_TENANT_ID": "00000000-0000-0000-0000-0000000000a1",
}


class _Resp(io.BytesIO):
    def __enter__(self) -> _Resp:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def _completed(
    rc: int, stdout: str = "", stderr: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=[], returncode=rc, stdout=stdout, stderr=stderr
    )


def _oidc(monkeypatch: pytest.MonkeyPatch) -> tuple[list[list[str]], list[str]]:
    for k, v in OIDC_ENV.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(fabric, "_oidc_login_at", 0.0)
    monkeypatch.setattr(fabric, "_tokens", {})
    seen_urls: list[str] = []

    def fake_urlopen(req: Any, timeout: int = 0) -> _Resp:
        seen_urls.append(req.full_url)
        assert req.get_header("Authorization") == "Bearer request-token"
        return _Resp(json.dumps({"value": "fresh-id-token"}).encode())

    monkeypatch.setattr(fabric.urllib.request, "urlopen", fake_urlopen)
    calls: list[list[str]] = []
    return calls, seen_urls


def test_noop_outside_github_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in OIDC_ENV:
        monkeypatch.delenv(k, raising=False)

    def boom(*a: Any, **k: Any) -> Any:
        raise AssertionError("must not call az or the token endpoint locally")

    monkeypatch.setattr(fabric.subprocess, "run", boom)
    monkeypatch.setattr(fabric.urllib.request, "urlopen", boom)
    assert fabric.refresh_oidc_login(force=True) is False


def test_relogin_uses_fresh_id_token_and_masks_it(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls, urls = _oidc(monkeypatch)

    def fake_run(cmd: list[str], **kw: Any) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return _completed(0)

    monkeypatch.setattr(fabric.subprocess, "run", fake_run)
    assert fabric.refresh_oidc_login(force=True) is True
    login = calls[-1]
    assert login[1:3] == ["login", "--service-principal"]
    assert login[login.index("--federated-token") + 1] == "fresh-id-token"
    assert "--allow-no-subscriptions" in login
    assert "audience=api%3A%2F%2FAzureADTokenExchange" in urls[0]
    out = capsys.readouterr().out
    assert "::add-mask::fresh-id-token" in out
    assert "fresh-id-token" not in out.replace("::add-mask::fresh-id-token", "")
    # Within the refresh window a non-forced call does not log in again.
    n = len(calls)
    assert fabric.refresh_oidc_login() is True
    assert len(calls) == n


def test_token_retries_after_expired_assertion(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, _ = _oidc(monkeypatch)
    state = {"expired": True}

    def fake_run(cmd: list[str], **kw: Any) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        if cmd[1] == "login":
            state["expired"] = False
            return _completed(0)
        if state["expired"]:
            return _completed(
                1,
                stderr="AADSTS700024: Client assertion is not within its valid time range.",
            )
        return _completed(
            0, stdout=json.dumps({"accessToken": "tok", "expires_on": 9e12})
        )

    monkeypatch.setattr(fabric.subprocess, "run", fake_run)
    # Pretend the proactive refresh is still inside its window so the first
    # get-access-token hits the expired assertion and forces a re-login.
    monkeypatch.setattr(fabric, "_oidc_login_at", fabric.time.time())
    assert fabric.token("https://database.windows.net/") == "tok"
    verbs = [c[1] for c in calls]
    assert verbs == ["account", "login", "account"]


def test_az_failure_surfaces_aadsts_code_only(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in OIDC_ENV:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(
        fabric.subprocess,
        "run",
        lambda *a, **k: _completed(
            1, stderr="AADSTS700024: tenant 1234 app 5678 details"
        ),
    )
    try:
        fabric.az_json(["account", "get-access-token"])
    except RuntimeError as exc:
        assert "AADSTS700024" in str(exc)
        assert "1234" not in str(exc) and "5678" not in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected RuntimeError")
