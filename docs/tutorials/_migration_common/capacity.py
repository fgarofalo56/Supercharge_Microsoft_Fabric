"""The F-SKU ladder and table lookups. The tables themselves stay in each script."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .cli import CliError

if TYPE_CHECKING:
    from collections.abc import Sequence

F_SKUS: tuple[str, ...] = (
    "F2",
    "F4",
    "F8",
    "F16",
    "F32",
    "F64",
    "F128",
    "F256",
    "F512",
    "F1024",
    "F2048",
)

SIZING_NOTE = (
    "This F-SKU is a starting point, not a sizing result. Measure capacity use "
    "during coexistence and adjust before cutover."
)


def _index(sku: str) -> int:
    if sku not in F_SKUS:
        raise CliError(f"Unknown F-SKU: {sku}")
    return F_SKUS.index(sku)


def lookup_sku(value: float, table: Sequence[tuple[float, str]]) -> str:
    """Return the SKU of the first row whose upper bound covers ``value``.

    ``table`` is ``(upper bound, SKU)`` in ascending order. Values above the last
    bound get the last SKU. Prints ``SIZING_NOTE``.
    """
    if value < 0 or not table:
        raise CliError("Sizing needs a non-negative value and a non-empty table.")
    sku = next((s for upper, s in table if value <= upper), table[-1][1])
    _index(sku)
    print(SIZING_NOTE)
    return sku


def larger_sku(first: str, second: str) -> str:
    """Return the higher of two SKUs."""
    return max(first, second, key=_index)


def step_sku(sku: str, delta: int) -> str:
    """Move ``delta`` rungs up or down the ladder, stopping at either end."""
    return F_SKUS[max(0, min(len(F_SKUS) - 1, _index(sku) + delta))]
