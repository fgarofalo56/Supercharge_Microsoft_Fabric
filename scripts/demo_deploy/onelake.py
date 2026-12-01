"""OneLake DFS upload (create -> append -> flush), chunked for large files."""

from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from typing import TYPE_CHECKING

from .fabric import RES_STORAGE, token

if TYPE_CHECKING:
    from pathlib import Path

DFS = "https://onelake.dfs.fabric.microsoft.com"
CHUNK = 4 * 1024 * 1024


def file_url(ws: str, lh_id: str, rel_path: str) -> str:
    """DFS URL for ``rel_path`` (e.g. ``Files/output/x.parquet``) in a lakehouse."""
    rel = urllib.parse.quote(rel_path.strip("/"))
    return f"{DFS}/{ws}/{lh_id}/{rel}"


def _put(url: str, method: str, data: bytes | None = None) -> None:
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token(RES_STORAGE))
    req.add_header("x-ms-version", "2023-01-03")
    req.add_header("Content-Length", str(len(data) if data else 0))
    if data:
        req.add_header("Content-Type", "application/octet-stream")
    try:
        with urllib.request.urlopen(req, timeout=300):
            return
    except urllib.error.HTTPError as err:
        raise RuntimeError(
            f"OneLake {method} {err.code}: {err.read().decode()[:300]}"
        ) from err


def upload_bytes(ws: str, lh_id: str, rel_path: str, content: bytes) -> int:
    """Upload ``content``; overwrites any existing file. Returns bytes written."""
    url = file_url(ws, lh_id, rel_path)
    _put(url + "?resource=file&overwrite=true", "PUT")
    pos = 0
    while pos < len(content):
        chunk = content[pos : pos + CHUNK]
        _put(f"{url}?action=append&position={pos}", "PATCH", chunk)
        pos += len(chunk)
    _put(f"{url}?action=flush&position={pos}", "PATCH")
    return pos


def upload_file(ws: str, lh_id: str, local: Path, rel_path: str) -> int:
    return upload_bytes(ws, lh_id, rel_path, local.read_bytes())
