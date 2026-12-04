"""Entra authentication helpers for the VA AI scripts.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

``DefaultAzureCredential`` only (``az login`` locally, a managed identity in
Azure) with interactive browser sign-in excluded. Tokens are returned to the
caller and never printed or logged.
"""

from __future__ import annotations

from azure.identity import DefaultAzureCredential


def credential() -> DefaultAzureCredential:
    """Return a non-interactive ``DefaultAzureCredential``."""
    return DefaultAzureCredential(exclude_interactive_browser_credential=True)


def get_token(resource: str) -> str:
    """Return a bearer token for ``resource`` (e.g. ``https://storage.azure.com``)."""
    scope = resource.rstrip("/") + "/.default"
    return credential().get_token(scope).token
