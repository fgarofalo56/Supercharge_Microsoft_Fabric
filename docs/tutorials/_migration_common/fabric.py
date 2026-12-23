"""Fabric REST client, warehouse connection and dry-run create calls.

None of this has been run against a real Fabric tenant. Request and response
shapes follow the Microsoft Learn REST reference.
"""

from __future__ import annotations

import base64
import json
import logging
import re
import struct
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from .cli import CliError, require_module
from .outputs import write_json

if TYPE_CHECKING:
    import argparse
    from pathlib import Path

FABRIC_API = "https://api.fabric.microsoft.com/v1"
FABRIC_SCOPE = "https://api.fabric.microsoft.com/.default"
SQL_SCOPE = "https://database.windows.net/.default"

# The token is only ever sent to these hosts (LRO Location headers can be regional).
_TRUSTED_SUFFIXES = (".fabric.microsoft.com", ".analysis.windows.net")
_GUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")
_HOSTNAME = re.compile(r"^[A-Za-z0-9.-]+$")
_SQL_COPT_SS_ACCESS_TOKEN = 1256

logger = logging.getLogger("migration.fabric")


@dataclass
class Response:
    status: int
    headers: Mapping[str, str] = field(default_factory=dict)  # lower-case names
    body: bytes = b""

    def json(self) -> Any:
        if not self.body.strip():
            return {}
        try:
            return json.loads(self.body.decode("utf-8-sig"))
        except ValueError as exc:
            raise CliError(f"Fabric returned a non-JSON body ({self.status})") from exc


Transport = Callable[[str, str, Mapping[str, str], "bytes | None"], Response]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None  # never forward the Authorization header to another host


def _urllib_transport(
    method: str, url: str, headers: Mapping[str, str], body: bytes | None
) -> Response:
    request = urllib.request.Request(
        url, data=body, headers=dict(headers), method=method
    )
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=60) as reply:
            return Response(
                reply.status,
                {k.lower(): v for k, v in reply.headers.items()},
                reply.read(),
            )
    except urllib.error.HTTPError as exc:
        return Response(
            exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()
        )
    except (urllib.error.URLError, TimeoutError) as exc:
        raise CliError(f"Could not connect to {url}: {exc}") from exc


def get_token(scope: str, credential: Any = None) -> str:
    """Get a Microsoft Entra token. ``azure-identity`` loads on first use."""
    if credential is None:
        identity = require_module("azure.identity", "azure-identity")
        credential = identity.DefaultAzureCredential()
    try:
        return credential.get_token(scope).token
    except Exception as exc:
        raise CliError(f"Could not sign in to Microsoft Entra: {exc}") from exc


def require_guid(value: str, name: str) -> str:
    """Reject anything but a GUID before it goes into a URL path."""
    if not _GUID.match(value or ""):
        raise CliError(f"{name} must be a GUID (the ID, not the display name).")
    return value


def _retry_after(response: Response, default: float) -> float:
    try:
        return max(0.0, float(response.headers.get("retry-after", default)))
    except ValueError:
        return default


class FabricClient:
    """A small Fabric REST client with throttling and long-running operations."""

    def __init__(
        self,
        credential: Any = None,
        *,
        transport: Transport = _urllib_transport,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        max_retries: int = 5,
        timeout_seconds: float = 600.0,
    ) -> None:
        self._credential = credential
        self._transport = transport
        self._sleep = sleep
        self._clock = clock
        self._max_retries = max_retries
        self._timeout = timeout_seconds
        self._token: str | None = None

    def _send(self, method: str, url: str, body: Any = None) -> Response:
        """Send one call, retrying on 429 and honouring Retry-After."""
        if "://" not in url:
            url = f"{FABRIC_API}/{url.lstrip('/')}"
        parts = urlsplit(url)
        host = parts.hostname or ""
        if parts.scheme != "https" or not f".{host}".endswith(_TRUSTED_SUFFIXES):
            raise CliError(f"Refusing to send a Fabric token to {url}")
        if self._token is None:
            self._token = get_token(FABRIC_SCOPE, self._credential)
        headers = {"Authorization": f"Bearer {self._token}"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        waited = 0.0
        for attempt in range(self._max_retries + 1):
            response = self._transport(method, url, headers, data)
            if response.status != 429:
                return response
            delay = _retry_after(response, 2.0**attempt)
            waited += delay
            if attempt == self._max_retries or waited > self._timeout:
                break
            logger.info("Throttled by Fabric; waiting %.0f s", delay)
            self._sleep(delay)
        raise CliError(f"Fabric is still throttling {method} {url}; try again later.")

    def request(self, method: str, path: str, body: Any = None) -> Any:
        """Call Fabric and return the JSON result, waiting out a 202 operation."""
        response = self._send(method, path, body)
        if response.status == 202:
            return self._wait(response)
        return self._checked(method, path, response)

    @staticmethod
    def _checked(method: str, path: str, response: Response) -> Any:
        if not 200 <= response.status < 300:
            detail = response.body.decode("utf-8", errors="replace")[:500]
            raise CliError(f"{method} {path} failed with {response.status}: {detail}")
        return response.json()

    def _wait(self, accepted: Response) -> Any:
        url = accepted.headers.get("location")
        operation = accepted.headers.get("x-ms-operation-id")
        if not url and operation:
            url = f"{FABRIC_API}/operations/{operation}"
        if not url:
            raise CliError("Fabric accepted the request but gave no operation URL.")
        deadline = self._clock() + self._timeout
        delay = _retry_after(accepted, 5.0)
        while self._clock() + delay <= deadline:
            self._sleep(delay)
            poll = self._send("GET", url)
            state = self._checked("GET", url, poll)
            status = state.get("status")
            if status == "Succeeded":
                result_url = poll.headers.get("location")
                if not result_url or result_url == url:
                    result_url = url.rstrip("/") + "/result"
                result = self._send("GET", result_url)
                # Some operations finish without a result to fetch.
                return result.json() if result.status == 200 else state
            if status == "Failed":
                raise CliError(f"Fabric operation failed: {state.get('error')}")
            delay = max(1.0, _retry_after(poll, delay))
        raise CliError(
            f"Fabric operation did not finish in {self._timeout:.0f} s: {url}"
        )

    def get(self, path: str) -> Any:
        return self.request("GET", path)

    def post(self, path: str, body: Any = None) -> Any:
        return self.request("POST", path, body)

    def get_all(self, path: str) -> list[Any]:
        """Follow ``continuationUri`` and return every entry of ``value``."""
        entries: list[Any] = []
        url: str | None = path
        while url:
            page = self.get(url)
            entries.extend(page.get("value", []))
            url = page.get("continuationUri")
        return entries

    def warehouse_endpoint(
        self, workspace_id: str, warehouse_id: str
    ) -> tuple[str, str]:
        """Return ``(server, database)`` for a warehouse (Items - Get Warehouse)."""
        require_guid(workspace_id, "Workspace ID")
        require_guid(warehouse_id, "Warehouse ID")
        item = self.get(f"workspaces/{workspace_id}/warehouses/{warehouse_id}")
        server = (item.get("properties") or {}).get("connectionString")
        database = item.get("displayName")
        if not server or not database:
            raise CliError("The warehouse response had no SQL connection string.")
        return server, database


def connect_warehouse(
    server: str,
    database: str,
    *,
    credential: Any = None,
    driver: str = "ODBC Driver 18 for SQL Server",
) -> Any:
    """Open a pyodbc connection to a Fabric SQL endpoint with an Entra token."""
    if not _HOSTNAME.match(server):
        raise CliError(f"Not a SQL endpoint host name: {server}")
    pyodbc = require_module("pyodbc", "pyodbc")
    token = get_token(SQL_SCOPE, credential).encode("utf-16-le")
    packed = struct.pack(f"<I{len(token)}s", len(token), token)
    quoted = database.replace("}", "}}")
    connection_string = (
        f"Driver={{{driver}}};Server={server},1433;Database={{{quoted}}};"
        "Encrypt=yes;TrustServerCertificate=no"
    )
    try:
        return pyodbc.connect(
            connection_string, attrs_before={_SQL_COPT_SS_ACCESS_TOKEN: packed}
        )
    except Exception as exc:
        raise CliError(f"Could not connect to {server}: {exc}") from exc


def add_apply_option(parser: argparse.ArgumentParser) -> None:
    """Add ``--apply``. Without it a create call is only written to a file."""
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Send the create request. By default it is only written to a file.",
    )


def definition_part(path: str, content: Any) -> dict[str, str]:
    """One ``InlineBase64`` part of an item definition. Dictionaries become JSON."""
    text = content if isinstance(content, str) else json.dumps(content, indent=2)
    return {
        "path": path,
        "payload": base64.b64encode(text.encode("utf-8")).decode("ascii"),
        "payloadType": "InlineBase64",
    }


@dataclass
class CreateResult:
    sent: bool
    request_file: Path
    response: Any = None


def submit_create(
    path: str,
    body: Mapping[str, Any],
    request_file: str | Path,
    *,
    apply: bool = False,
    client: FabricClient | None = None,
) -> CreateResult:
    """Write a POST request to ``request_file``; send it only when ``apply`` is true.

    The file holds the method, URL and body, never a token. Do not put secrets in
    ``body``: reference a Fabric connection ID instead.
    """
    url = f"{FABRIC_API}/{path.lstrip('/')}"
    written = write_json(
        request_file, {"method": "POST", "url": url, "body": dict(body)}
    )
    if not apply:
        logger.info("Dry run: request written to %s. Use --apply to send it.", written)
        return CreateResult(sent=False, request_file=written)
    response = (client or FabricClient()).post(url, dict(body))
    return CreateResult(sent=True, request_file=written, response=response)
