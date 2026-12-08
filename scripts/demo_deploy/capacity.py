"""Capacity get / resume / scale through ``az`` and ARM. IDs come from the environment."""

from __future__ import annotations

import os
from typing import Any

from . import fabric as f

TARGET_SKU_AT_CLOSE = "F16"
BUILD_SKU = "F64"
ENV_RESOURCE_ID = "DEMO_CAPACITY_RESOURCE_ID"
API_VERSION = "2023-11-01"


def resource_id() -> str:
    rid = os.environ.get(ENV_RESOURCE_ID, "")
    if not rid:
        raise RuntimeError(f"{ENV_RESOURCE_ID} is not set")
    return rid


def get(rid: str | None = None) -> dict[str, Any]:
    """Return ``{"sku": ..., "state": ...}`` for the capacity."""
    doc = f.az_json(["resource", "show", "--ids", rid or resource_id()])
    return {"sku": doc["sku"]["name"], "state": doc["properties"]["state"]}


def resume(rid: str | None = None) -> None:
    f.az_json(
        [
            "resource",
            "invoke-action",
            "--ids",
            rid or resource_id(),
            "--action",
            "resume",
        ]
    )


def scale(sku: str, rid: str | None = None) -> None:
    f.az_json(
        [
            "resource",
            "update",
            "--ids",
            rid or resource_id(),
            "--set",
            f"sku.name={sku}",
        ]
    )


def close_out(rid: str | None = None) -> dict[str, Any]:
    """Scale back to the standing close-out SKU and report the result."""
    scale(TARGET_SKU_AT_CLOSE, rid)
    return get(rid)
