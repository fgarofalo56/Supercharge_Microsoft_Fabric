"""Fabric Jumpstart installer, run from this machine (not from a Fabric notebook).

Uses the ``fabric-jumpstart`` Python API (optional ``demo-hub`` dependency group)
as ``fabric_jumpstart.jumpstart.install(logical_id, workspace_id=..., ...)``.
Each Jumpstart lands in its own workspace named ``<prefix>JS - <name>``.
"""

from __future__ import annotations

import contextlib
import importlib
import os
import shutil
import stat
import sys
import traceback
from typing import TYPE_CHECKING, Any

from .. import fabric

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ..state import DeployState

CREDENTIAL_ENV = "FABRIC_JUMPSTART_TOKEN_CREDENTIAL"
CREDENTIAL_VALUE = "AzureCliCredential"

# Explicit English-only allow-list (logical id -> catalog name) for
# fabric-jumpstart 0.1.12. Deliberately a constant, not a language heuristic:
# the catalog's German "hochschul-insights" entry is intentionally absent.
JUMPSTARTS: dict[str, str] = {
    "analytics-roadshow-lab": "Analytics Roadshow Lab",
    "banking-loan-fraud": "Real-Time Banking Loan Fraud Detection",
    "fabcon-rti-workshop": "Fabcon RTI Workshop",
    "fabric-cost-analysis": "Fabric Cost Analysis",
    "fpm-activity-events": "Fabric Platform Monitoring - Activity Events",
    "fpm-capacity-events": "Fabric Platform Monitoring - Capacity Events",
    "fpm-fabric-inventory": "Fabric Platform Monitoring - Fabric Inventory",
    "fpm-gateway-monitoring": "Fabric Platform Monitoring - Gateway Monitoring",
    "fpm-workspace-item-events": "Fabric Platform Monitoring - Workspace Item Events",
    "getting-started-data-agents": "Getting Started with Data Agents",
    "grid-intelligence": "Real-Time Grid Intelligence",
    "healthcare-billing-system": "Real-Time Healthcare Billing System",
    "materialized-lake-views": "Getting Started with Materialized Lake Views",
    "multivariate-anomaly-detection": "Multivariate Anomaly Detection",
    "payer-provider-healthcare": "Payer/Provider Healthcare",
    "real-time-manufacturing": "Real-Time Manufacturing",
    "retail-sales": "Real-Time Retail Sales Monitoring",
    "spark-monitoring-and-optimization": "Spark Monitoring and Optimization",
    "spark-performance-engineering": "Spark Performance Engineering",
    "stateful-streaming-lakehouse": "Stateful Streaming Lakehouse",
    "stateful-streaming-rocksdb": "Spark Stateful Streaming with RocksDB",
    "telecom-call-data-records": "Real-Time Telecom Call Data Records",
}
JUMPSTART_ALLOW_LIST: tuple[str, ...] = tuple(JUMPSTARTS)


def workspace_name(logical_id: str, prefix: str = "") -> str:
    """``<prefix>JS - <catalog name>`` (Fabric display names cap at 256 chars)."""
    return f"{prefix}JS - {JUMPSTARTS[logical_id]}"[:256]


@contextlib.contextmanager
def _credential_env() -> Iterator[None]:
    """Set the Jumpstart credential override only for the duration of the block."""
    old = os.environ.get(CREDENTIAL_ENV)
    os.environ[CREDENTIAL_ENV] = CREDENTIAL_VALUE
    try:
        yield
    finally:
        if old is None:
            os.environ.pop(CREDENTIAL_ENV, None)
        else:
            os.environ[CREDENTIAL_ENV] = old


@contextlib.contextmanager
def _windows_rmtree_patch() -> Iterator[None]:
    """On Windows, let ``shutil.rmtree`` delete read-only git pack files.

    fabric-jumpstart clones repos and then removes the clone; git marks pack
    files read-only, which makes the stock ``rmtree`` fail on Windows. Scoped to
    the install; a no-op elsewhere.
    """
    if sys.platform != "win32":
        yield
        return
    orig = shutil.rmtree

    def _handler(func: Any, path: str, _exc: Any) -> None:
        os.chmod(path, stat.S_IWRITE)
        func(path)

    def rmtree(path: Any, ignore_errors: bool = False, *args: Any, **kw: Any) -> Any:
        if ignore_errors:
            return orig(path, ignore_errors=True)
        if sys.version_info >= (3, 12):
            return orig(path, onexc=_handler)
        return orig(path, onerror=_handler)

    shutil.rmtree = rmtree  # type: ignore[assignment]
    try:
        yield
    finally:
        shutil.rmtree = orig  # type: ignore[assignment]


def _load_jumpstart() -> Any:
    """Import the singleton lazily so this module works without the package."""
    try:
        mod = importlib.import_module("fabric_jumpstart")
    except ImportError as err:
        raise RuntimeError(
            "fabric-jumpstart is not installed; run `uv sync --group demo-hub`"
        ) from err
    return mod.jumpstart


def install_jumpstarts(
    capacity_id: str,
    state: DeployState,
    *,
    prefix: str = "",
    ids: list[str] | None = None,
    dry_run: bool = False,
    is_service_principal: bool = False,
    update_existing: bool = True,
) -> dict[str, dict[str, Any]]:
    """Install Jumpstarts (default: the whole allow-list), one workspace each.

    ``ids`` must all be in ``JUMPSTART_ALLOW_LIST`` or ``ValueError`` is raised
    before anything is created. Returns ``{logical_id: {"status", ...}}``; a
    failed install is recorded in the result and the loop continues.
    ``is_service_principal`` is accepted for CLI symmetry: Jumpstart installs use
    the signed-in Azure CLI identity and cannot be redirected to an SP.
    """
    wanted = list(ids) if ids else list(JUMPSTART_ALLOW_LIST)
    unknown = [i for i in wanted if i not in JUMPSTARTS]
    if unknown:
        raise ValueError(f"not in the Jumpstart allow-list: {unknown}")
    results: dict[str, dict[str, Any]] = {}
    if dry_run:
        for lid in wanted:
            results[lid] = {
                "status": "planned",
                "workspace": workspace_name(lid, prefix),
            }
        return results

    with _credential_env(), _windows_rmtree_patch():
        js = _load_jumpstart()
        for lid in wanted:
            ws_name = workspace_name(lid, prefix)
            try:
                ws_id = fabric.ensure_workspace(ws_name, capacity_id)
                state.record_workspace(
                    ws_name,
                    ws_id,
                    "jumpstart",
                    f"fabric-jumpstart:{lid}",
                    description=f"Fabric Jumpstart '{lid}'",
                    jumpstart={"logical_id": lid},
                )
                # AzureCliCredential shells out to az itself: give it a fresh
                # OIDC login in GitHub Actions (no-op elsewhere).
                fabric.refresh_oidc_login(force=True)
                js.install(
                    lid,
                    workspace_id=ws_id,
                    unattended=True,
                    item_prefix=None,
                    update_existing=update_existing,
                )
                installed = fabric.items(ws_id)
                for it in installed:
                    state.record_item(
                        ws_name, it["type"], it["displayName"], str(it["id"])
                    )
                results[lid] = {
                    "status": "installed",
                    "workspace": ws_name,
                    "items": len(installed),
                }
            except Exception as err:
                results[lid] = {
                    "status": "failed",
                    "workspace": ws_name,
                    "error": f"{type(err).__name__}: {err}"[:1500],
                    "trace": traceback.format_exc()[-1500:],
                }
            state.save()
    return results
