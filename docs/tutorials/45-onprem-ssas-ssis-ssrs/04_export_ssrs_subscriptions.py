"""Export SSRS subscriptions to a JSON manifest (Tutorial 45, Step 8.4).

Reads the SSRS REST API v2.0 (SQL Server 2017 Reporting Services and later) with
Windows (NTLM) authentication. The manifest is a checklist for recreating the
subscriptions in the Power BI service. It holds recipient addresses, so keep it
out of source control. The other Tutorial 45 scripts reuse ``SsrsClient``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

if TYPE_CHECKING:
    import argparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

_SECRET_SETTING = re.compile(r"password|pwd|secret", re.IGNORECASE)

MOCK_SUBSCRIPTIONS: list[dict[str, Any]] = [
    {
        "Report": "/Finance/Monthly PnL",
        "Description": "Month-end PnL to controllers",
        "Owner": "CONTOSO\\jdoe",
        "IsDataDriven": False,
        "IsActive": True,
        "EventType": "TimedSubscription",
        "ScheduleDescription": "At 07:00 on day 1 of each month",
        "DeliveryExtension": "Report Server Email",
        "ExtensionSettings": {
            "ParameterValues": [
                {"Name": "TO", "Value": "controllers@contoso.com"},
                {"Name": "RenderFormat", "Value": "PDF"},
            ]
        },
        "ParameterValues": [{"Name": "Region", "Value": "All"}],
    },
    {
        "Report": "/Sales/Regional Summary",
        "Description": "Per manager",
        "Owner": "CONTOSO\\svc_reports",
        "IsDataDriven": True,
        "IsActive": True,
        "EventType": "TimedSubscription",
        "ScheduleDescription": "At 06:00 every Monday",
        "DeliveryExtension": "Report Server Email",
        "ExtensionSettings": {
            "ParameterValues": [
                {"Name": "TO", "Value": "ManagerEmail", "IsValueFieldReference": True}
            ]
        },
        "ParameterValues": [
            {"Name": "Region", "Value": "Region", "IsValueFieldReference": True}
        ],
    },
]


def portal_url(url: str) -> str:
    """Validate the web portal URL (``http://server/reports``)."""
    parts = urlsplit(url or "")
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or parts.username
        or parts.query
        or parts.fragment
    ):
        raise cli.CliError("The SSRS URL must look like http://server/reports.")
    path = parts.path.rstrip("/")
    if path.lower().rsplit("/", 1)[-1].startswith("reportserver"):
        raise cli.CliError(
            "That is the report server URL. The REST API is on the web portal URL, "
            "for example http://server/reports."
        )
    return f"{parts.scheme}://{parts.netloc}{path}"


def ntlm_session(user: str, password_env: str) -> Any:
    """A ``requests`` session signed in with NTLM. Loads the libraries on first use."""
    password = cli.read_secret(password_env)
    requests = cli.require_module("requests", "requests")
    ntlm = cli.require_module("requests_ntlm", "requests-ntlm")
    session = requests.Session()
    session.auth = ntlm.HttpNtlmAuth(user, password)
    return session


class SsrsClient:
    """GET calls against ``<portal>/api/v2.0``."""

    def __init__(self, url: str, session: Any) -> None:
        self.base = f"{portal_url(url)}/api/v2.0"
        self.session = session

    def _get(self, url: str) -> Any:
        try:
            reply = self.session.get(url, timeout=60, allow_redirects=False)
        except Exception as exc:
            raise cli.CliError(f"Could not reach {url}: {exc}") from exc
        if reply.status_code != 200:
            raise cli.CliError(f"SSRS returned {reply.status_code} for {url}")
        return reply

    def get_bytes(self, path: str) -> bytes:
        return self._get(f"{self.base}/{path}").content

    def get_all(self, path: str) -> list[dict[str, Any]]:
        """Return every entry of ``value``, following ``@odata.nextLink``."""
        url: str | None = f"{self.base}/{path}"
        entries: list[dict[str, Any]] = []
        while url:
            try:
                page = self._get(url).json()
            except ValueError as exc:
                raise cli.CliError(f"SSRS did not return JSON for {url}") from exc
            entries.extend(page.get("value", []))
            url = page.get("@odata.nextLink")
            if url and not url.startswith(f"{self.base}/"):
                raise cli.CliError(f"Refusing to follow a link off the server: {url}")
        return entries


def _values(entries: list[dict[str, Any]] | None) -> dict[str, str]:
    """Name/value pairs, with secrets removed and query fields marked."""
    result = {}
    for entry in entries or []:
        name = str(entry.get("Name", ""))
        if _SECRET_SETTING.search(name):
            continue
        value = str(entry.get("Value") or "")
        if entry.get("IsValueFieldReference"):
            value = f"(query field) {value}"
        result[name] = value
    return result


def build_manifest(subscriptions: list[dict[str, Any]]) -> dict[str, Any]:
    items = []
    for sub in subscriptions:
        data_driven = bool(sub.get("IsDataDriven"))
        items.append(
            {
                "report": sub.get("Report", ""),
                "description": sub.get("Description", ""),
                "owner": sub.get("Owner", ""),
                "data_driven": data_driven,
                "active": bool(sub.get("IsActive", True)),
                "event_type": sub.get("EventType", ""),
                "schedule": sub.get("ScheduleDescription", ""),
                "delivery": sub.get("DeliveryExtension", ""),
                "delivery_settings": _values(
                    (sub.get("ExtensionSettings") or {}).get("ParameterValues")
                ),
                "report_parameters": _values(sub.get("ParameterValues")),
                "action": (
                    "Data-driven: rebuild with Power Automate"
                    if data_driven
                    else "Recreate in the Power BI service"
                ),
                "recreated": False,
            }
        )
    items.sort(key=lambda item: (item["report"], item["description"]))
    return {
        "subscription_count": len(items),
        "data_driven_count": sum(item["data_driven"] for item in items),
        "subscriptions": items,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Export SSRS subscriptions to a JSON manifest.")
    parser.add_argument("--ssrs-url", help="Web portal URL, http://server/reports")
    parser.add_argument("--ssrs-user", help="DOMAIN\\user")
    parser.add_argument(
        "--ssrs-password-env",
        default="SSRS_PASSWORD",
        help="Name of the environment variable holding the password.",
    )
    parser.add_argument("--output", default="./ssrs-subscriptions.json")
    return parser


def _run(args: argparse.Namespace) -> int:
    cli.require_args(args, "ssrs_url", "ssrs_user")
    if args.mock_mode:
        subscriptions = MOCK_SUBSCRIPTIONS
    else:
        url = portal_url(args.ssrs_url)
        session = ntlm_session(args.ssrs_user, args.ssrs_password_env)
        subscriptions = SsrsClient(url, session).get_all("Subscriptions")
    manifest = build_manifest(subscriptions)
    path = outputs.write_json(args.output, manifest)
    print(
        f"{manifest['subscription_count']} subscriptions "
        f"({manifest['data_driven_count']} data-driven) written to {path}"
    )
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
