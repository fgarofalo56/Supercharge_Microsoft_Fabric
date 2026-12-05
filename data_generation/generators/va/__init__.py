"""VA Mission Showcase generators: auto-registered synthetic dataset modules.

Every module in this package (names not starting with ``_``) that follows the
module contract below is discovered at import time, so lanes add a file without
editing any shared registry.

Module contract (the first four are required, ``REQUIRES_ENV`` is optional)::

    KEY: str                      # dataset key, e.g. "va_claims"
    STEMS: list[str]              # output file stems, e.g. ["bronze_va_claims_events"]
    DEFAULT_COUNT: int            # default primary-entity record count (<= 500_000)
    REQUIRES_ENV: tuple[str, ...] = ()   # optional: env vars needed to run

    def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
        '''Return {stem: DataFrame} with exactly the keys in STEMS.

        Must be deterministic for a fixed seed, must NOT write files (generate.py
        writes the frames; ``output_dir`` is informational and may be None), and
        must pin dates to ``_dims.FY_START`` / ``_dims.FY_END`` (never now()).
        '''

``VA_BUILDERS[key]`` adapts ``build`` to the ``generate.py`` dispatch signature
``(n, seed, start, end) -> dict[str, DataFrame]`` used by ``PROGRAM_BUILDERS``.
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pandas as pd

if TYPE_CHECKING:
    from types import ModuleType

Frames = dict[str, pd.DataFrame]
Builder = Callable[..., Frames]

MAX_DEFAULT_COUNT = 500_000
_REQUIRED_ATTRS = ("KEY", "STEMS", "DEFAULT_COUNT", "build")


class VaModuleError(ImportError):
    """Raised when a VA generator module does not follow the module contract."""


def validate_module(module: ModuleType) -> None:
    """Raise :class:`VaModuleError` unless ``module`` satisfies the contract."""
    name = module.__name__
    missing = [a for a in _REQUIRED_ATTRS if not hasattr(module, a)]
    if missing:
        raise VaModuleError(
            f"VA module {name!r} is missing required attribute(s): {missing}"
        )
    if not isinstance(module.KEY, str) or not module.KEY:
        raise VaModuleError(f"VA module {name!r}: KEY must be a non-empty str")
    stems = module.STEMS
    if (
        not isinstance(stems, list)
        or not stems
        or not all(isinstance(s, str) and s for s in stems)
    ):
        raise VaModuleError(f"VA module {name!r}: STEMS must be a non-empty list[str]")
    count = module.DEFAULT_COUNT
    if not isinstance(count, int) or isinstance(count, bool) or count <= 0:
        raise VaModuleError(f"VA module {name!r}: DEFAULT_COUNT must be a positive int")
    if not callable(module.build):
        raise VaModuleError(f"VA module {name!r}: build must be callable")
    env = getattr(module, "REQUIRES_ENV", ())
    if not isinstance(env, tuple) or not all(isinstance(e, str) for e in env):
        raise VaModuleError(
            f"VA module {name!r}: REQUIRES_ENV must be a tuple[str, ...]"
        )


def _adapt(module: ModuleType) -> Builder:
    key, stems = module.KEY, list(module.STEMS)

    def builder(n: int, seed: int, start: object = None, end: object = None) -> Frames:
        frames = module.build(None, seed, n)
        if set(frames) != set(stems):
            raise VaModuleError(
                f"VA module {module.__name__!r} build() returned {sorted(frames)}, "
                f"expected exactly {sorted(stems)}"
            )
        # build() is untyped on the module object; the key check above enforces the Frames contract.
        return cast("Frames", frames)

    builder.__name__ = f"build_{key}"
    return builder


def discover(
    package_name: str, package_path: list[str] | None = None
) -> dict[str, ModuleType]:
    """Import and validate every public module of a package; return ``{KEY: module}``."""
    if package_path is None:
        package_path = list(importlib.import_module(package_name).__path__)
    found: dict[str, ModuleType] = {}
    for info in sorted(pkgutil.iter_modules(package_path), key=lambda i: i.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{package_name}.{info.name}")
        validate_module(module)
        if module.KEY in found:
            raise VaModuleError(
                f"duplicate VA dataset KEY {module.KEY!r} in {module.__name__!r}"
            )
        found[module.KEY] = module
    return found


def build_registry(
    modules: dict[str, ModuleType],
) -> tuple[
    dict[str, Builder],
    dict[str, list[str]],
    dict[str, int],
    dict[str, tuple[str, ...]],
]:
    """Derive (builders, stems, default counts, required env) from modules."""
    builders = {k: _adapt(m) for k, m in modules.items()}
    stems = {k: list(m.STEMS) for k, m in modules.items()}
    counts = {k: int(m.DEFAULT_COUNT) for k, m in modules.items()}
    env = {
        k: tuple(getattr(m, "REQUIRES_ENV", ()))
        for k, m in modules.items()
        if getattr(m, "REQUIRES_ENV", ())
    }
    return builders, stems, counts, env


_MODULES = discover(__name__, [str(Path(__file__).parent)])
VA_BUILDERS, VA_STEMS, VA_DEFAULT_COUNTS, VA_REQUIRES_ENV = build_registry(_MODULES)

__all__ = [
    "VA_BUILDERS",
    "VA_DEFAULT_COUNTS",
    "VA_REQUIRES_ENV",
    "VA_STEMS",
    "VaModuleError",
    "build_registry",
    "discover",
    "validate_module",
]
