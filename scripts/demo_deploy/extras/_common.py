"""Shared helpers for the extras deployers (sample fetch, state recording, T-SQL)."""

from __future__ import annotations

import base64
import io
import json
import re
import shutil
import struct
import urllib.request
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .. import fabric
from ..state import REPO_ROOT, DeployState

if TYPE_CHECKING:
    from collections.abc import Callable

# Public third-party sample repo (never vendored; fetched at a pinned commit).
SAMPLES_REPO = "isinghrana/fabric-samples-healthcare"
SAMPLES_COMMIT = "b06c0abedaaaca4bdcc9b070bdec1bd88ab285a0"
SAMPLES_ZIP_URL = f"https://codeload.github.com/{SAMPLES_REPO}/zip/{SAMPLES_COMMIT}"
DEFAULT_CACHE_DIR = REPO_ROOT / "temp" / "demo_deploy" / "cache"

# Item types a service principal cannot create (Fabric limitation).
USER_ONLY_TYPES = frozenset(
    {
        "MirroredDatabase",
        "MirroredAzureDatabricksCatalog",
        "Reflex",
        "MLModel",
        "MLExperiment",
        "DigitalTwinBuilder",
        "Dashboard",
        "Datamart",
    }
)
USER_ONLY_REASON = "user-identity-only"


def download_zip(url: str) -> bytes:
    """Download ``url`` (kept separate so tests can mock it)."""
    if not url.startswith("https://"):
        raise ValueError(f"refusing non-https url: {url}")
    with urllib.request.urlopen(url, timeout=300) as resp:
        return bytes(resp.read())


def fetch_samples(
    cache_dir: Path | None = None,
    *,
    download: Callable[[str], bytes] | None = None,
) -> Path:
    """Fetch the sample repo at ``SAMPLES_COMMIT`` into the cache; return its root.

    The extracted tree is cached under ``<cache>/<name>-<sha>/``; a repeat call
    is a no-op.
    """
    cache = Path(cache_dir) if cache_dir else DEFAULT_CACHE_DIR
    root = cache / f"fabric-samples-healthcare-{SAMPLES_COMMIT}"
    if (root / ".complete").is_file():
        return root
    data = (download or download_zip)(SAMPLES_ZIP_URL)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            parts = Path(info.filename).parts[1:]  # drop the archive's top folder
            if not parts or ".." in parts or info.is_dir() or "Images" in parts:
                continue
            dest = root.joinpath(*parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(zf.read(info))
    (root / ".complete").write_text(SAMPLES_COMMIT, encoding="utf-8")
    return root


def extract_zip(zip_path: Path, dest: Path) -> Path:
    """Extract an artifacts zip once (rejects path traversal)."""
    if dest.is_dir() and any(dest.iterdir()):
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    base = dest.resolve()
    with zipfile.ZipFile(zip_path) as zf:
        members = []
        for info in zf.infolist():
            target = (base / info.filename).resolve()
            if not target.is_relative_to(base):
                raise ValueError(f"unsafe path in archive: {info.filename}")
            members.append((info, target))
        for info, target in members:
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
    return dest


def folder_parts(
    root: Path,
    skip_platform: bool = False,
    edits: dict[str, Callable[[str], str]] | None = None,
) -> list[dict[str, str]]:
    """Read an item folder into inline-base64 definition parts."""
    parts: list[dict[str, str]] = []
    for path in sorted(Path(root).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if skip_platform and rel == ".platform":
            continue
        content = path.read_bytes()
        if edits and rel in edits:
            content = edits[rel](content.decode("utf-8")).encode("utf-8")
        parts.append(fabric.part(rel, content))
    return parts


def notebook_definition(
    ipynb_path: Path, ws: str, lh_id: str, lh_name: str
) -> dict[str, Any]:
    """Notebook definition with its default lakehouse bound."""
    nb = json.loads(Path(ipynb_path).read_text(encoding="utf-8"))
    nb.setdefault("metadata", {}).setdefault("dependencies", {})["lakehouse"] = {
        "default_lakehouse": lh_id,
        "default_lakehouse_name": lh_name,
        "default_lakehouse_workspace_id": ws,
        "known_lakehouses": [{"id": lh_id}],
    }
    return {
        "format": "ipynb",
        "parts": [fabric.part("notebook-content.ipynb", json.dumps(nb))],
    }


def decode_part(p: dict[str, str]) -> str:
    return base64.b64decode(p["payload"]).decode("utf-8")


def pipeline_definition(content: dict[str, Any]) -> dict[str, Any]:
    return {
        "parts": [fabric.part("pipeline-content.json", json.dumps(content, indent=2))]
    }


def rebind_sql_database(txt: str, connection_string: str, item_id: str) -> str:
    """Point a Direct Lake ``Sql.Database(...)`` expression at a new endpoint."""
    return re.sub(
        r'Sql\.Database\("[^"]+",\s*"[^"]+"\)',
        lambda _m: f'Sql.Database("{connection_string}", "{item_id}")',
        txt,
    )


def sql_exec(
    connection_string: str, database: str, batches: list[str]
) -> list[tuple[Any, ...]]:
    """Run T-SQL batches over pyodbc with an Entra token (no ``az`` subprocess)."""
    import pyodbc  # lazy: optional dependency

    tok = fabric.token(fabric.RES_SQL).encode("utf-16-le")
    attrs = {1256: struct.pack("=i", len(tok)) + tok}  # SQL_COPT_SS_ACCESS_TOKEN
    cn = pyodbc.connect(
        f"Driver={{ODBC Driver 18 for SQL Server}};Server={connection_string},1433;"
        f"Database={database};Encrypt=yes;TrustServerCertificate=no;",
        attrs_before=attrs,
        autocommit=True,
        timeout=60,
    )
    rows_out: list[tuple[Any, ...]] = []
    try:
        cur = cn.cursor()
        for batch in batches:
            cur.execute(batch)
            try:
                while True:
                    rows_out.extend(tuple(r) for r in cur.fetchall())
                    if not cur.nextset():
                        break
            except pyodbc.ProgrammingError:
                pass
    finally:
        cn.close()
    return rows_out


class Recorder:
    """Creates items in one workspace and records them (or skips) in state."""

    def __init__(
        self,
        state: DeployState,
        ws_id: str,
        ws_name: str,
        *,
        is_service_principal: bool = False,
        dry_run: bool = False,
    ) -> None:
        self.state = state
        self.ws_id = ws_id
        self.ws_name = ws_name
        self.sp = is_service_principal
        self.dry_run = dry_run
        self.plan: list[str] = []

    def item(
        self,
        typ: str,
        name: str,
        definition: dict[str, Any] | None = None,
        description: str = "",
    ) -> str | None:
        """Ensure an item; returns its id, or ``None`` if skipped / dry-run."""
        if self.sp and typ in USER_ONLY_TYPES:
            self.state.record_skip(self.ws_name, name, USER_ONLY_REASON)
            return None
        self.plan.append(f"{typ} {name}")
        if self.dry_run:
            return None
        iid = fabric.ensure_item(self.ws_id, name, typ, definition, description)
        self.state.record_item(self.ws_name, typ, name, iid)
        return iid
