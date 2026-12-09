"""Deployed-state record: which workspaces/items a deploy created (JSON, atomic writes).

The hub catalog is generated from this file only (an allow-list), never from a
sweep of workspace names. State lives under ``temp/`` (gitignored) because it
holds real workspace and item IDs.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "temp" / "demo_deploy" / "state"
KINDS = ("usecase", "va", "jumpstart", "showcase", "hub")


def ci_mask(value: str | None) -> None:
    """In GitHub Actions, register ``value`` as a secret so the runner masks it in logs.

    Workflow logs of a public repo (and of its public forks) are world-readable, and
    deploy errors can echo workspace, item, capacity or tenant IDs and the hub host.
    Outside Actions this is a no-op, so local runs print nothing extra.
    """
    if not value or os.environ.get("GITHUB_ACTIONS") != "true":
        return
    # Masks match exact strings: also cover the dash-less and case variants of an id.
    variants = {value, value.lower(), value.upper(), value.replace("-", "")}
    for v in sorted(v for v in variants if v):
        print(f"::add-mask::{v}", flush=True)


def prefix_slug(prefix: str) -> str:
    """Filesystem-safe slug of a workspace prefix; empty -> ``default``."""
    slug = re.sub(r"[^a-z0-9]+", "-", prefix.lower()).strip("-")
    return slug or "default"


def default_path(prefix: str = "") -> Path:
    return STATE_DIR / f"{prefix_slug(prefix)}.json"


class DeployState:
    """In-memory state with idempotent ``record_*`` methods and atomic ``save``."""

    def __init__(self, path: Path, data: dict[str, Any] | None = None) -> None:
        self.path = Path(path)
        self.data: dict[str, Any] = data or {}
        self.data.setdefault("prefix", "")
        self.data.setdefault("workspaces", {})
        self.data.setdefault("app", None)

    @classmethod
    def load(cls, path: Path | str) -> DeployState:
        """Load ``path``; a missing file yields an empty state."""
        p = Path(path)
        if not p.is_file():
            return cls(p)
        return cls(p, json.loads(p.read_text(encoding="utf-8")))

    @property
    def prefix(self) -> str:
        return str(self.data["prefix"])

    @prefix.setter
    def prefix(self, value: str) -> None:
        self.data["prefix"] = value

    @property
    def workspaces(self) -> dict[str, dict[str, Any]]:
        return dict(self.data["workspaces"])

    def _ws(self, name: str) -> dict[str, Any]:
        try:
            return self.data["workspaces"][name]  # type: ignore[no-any-return]
        except KeyError:
            raise KeyError(f"workspace '{name}' not recorded in state") from None

    def record_workspace(
        self,
        name: str,
        id: str,
        kind: str,
        source: str,
        description: str = "",
        jumpstart: dict[str, Any] | None = None,
    ) -> None:
        if kind not in KINDS:
            raise ValueError(f"unknown workspace kind {kind!r} (known: {KINDS})")
        ci_mask(id)
        ws = self.data["workspaces"].setdefault(name, {"items": [], "skipped": []})
        ws.update(id=id, kind=kind, source=source)
        if description:
            ws["description"] = description
        if jumpstart is not None:
            ws["jumpstart"] = jumpstart
        ws.setdefault("description", "")
        ws.setdefault("jumpstart", None)

    def record_item(self, ws_name: str, type: str, name: str, id: str) -> None:
        ci_mask(id)
        items = self._ws(ws_name)["items"]
        for it in items:
            if it["type"] == type and it["name"] == name:
                it["id"] = id
                return
        items.append({"type": type, "name": name, "id": id})

    def record_skip(self, ws_name: str, name: str, reason: str) -> None:
        skipped = self._ws(ws_name)["skipped"]
        for s in skipped:
            if s["name"] == name:
                s["reason"] = reason
                return
        skipped.append({"name": name, "reason": reason})

    def record_app(self, hosting_url: str, item_id: str, workspace_id: str) -> None:
        for value in (hosting_url, urlparse(hosting_url).netloc, item_id, workspace_id):
            ci_mask(value)
        self.data["app"] = {
            "hosting_url": hosting_url,
            "item_id": item_id,
            "workspace_id": workspace_id,
        }

    def save(self) -> None:
        """Write atomically: temp file in the same directory, then ``os.replace``."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=self.path.parent, prefix=self.path.name + ".", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, indent=2, sort_keys=True)
                fh.write("\n")
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


def load(path: Path | str) -> DeployState:
    return DeployState.load(path)
