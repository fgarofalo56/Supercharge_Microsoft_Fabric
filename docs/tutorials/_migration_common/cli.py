"""Command line plumbing shared by the companion scripts."""

from __future__ import annotations

import argparse
import importlib
import logging
import os
import re
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from types import ModuleType

EXIT_OK = 0
EXIT_ERROR = 1  # bad input, missing SDK or failed connection
EXIT_USAGE = 2  # raised by argparse itself
EXIT_VALIDATION_FAILED = 3  # validation ran and failed

LIVE_PATH_NOTE = (
    "The live path (without --mock-mode) has not been run against a real source. "
    "Test it on a nonproduction system first."
)

_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# Only names written in the usual upper case are echoed back, so a token pasted
# where the variable name belongs never reaches a log.
_ECHOABLE_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]*$")

logger = logging.getLogger("migration")


class CliError(Exception):
    """An expected failure. ``run_main`` prints the message and returns 1."""


def ensure_utf8_stdout() -> None:
    """Stop Windows cp1252 consoles from raising on non-ASCII output."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def setup_logging(verbose: bool = False) -> None:
    """Configure root logging once, at INFO or DEBUG."""
    logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger().setLevel(logging.DEBUG if verbose else logging.INFO)


def add_common_options(parser: argparse.ArgumentParser) -> None:
    """Add ``--mock-mode`` and ``--verbose``."""
    parser.add_argument(
        "--mock-mode",
        action="store_true",
        help="Use built-in sample data. No network, credentials or vendor SDK.",
    )
    parser.add_argument("--verbose", action="store_true", help="Debug logging.")


def build_parser(
    description: str, *, live_path: bool = True
) -> argparse.ArgumentParser:
    """Return a parser with the common options and, for live scripts, the label."""
    note = LIVE_PATH_NOTE if live_path else None
    text = f"{description} {note}" if note else description
    parser = argparse.ArgumentParser(description=text)
    add_common_options(parser)
    return parser


def require_args(args: argparse.Namespace, *names: str) -> None:
    """Raise unless each option has a value. Skipped in mock mode.

    Use this instead of argparse ``required=True``, so a mock run needs no source
    options. ``names`` are attribute names such as ``"target_workspace"``.
    """
    if getattr(args, "mock_mode", False):
        return
    missing = [
        "--" + name.replace("_", "-")
        for name in names
        if getattr(args, name, None) in (None, "")
    ]
    if missing:
        raise CliError(f"Missing {', '.join(missing)}. Pass them, or use --mock-mode.")


def read_secret(env_var: str) -> str:
    """Read a secret from the NAMED environment variable. Never logs the value."""
    if not _ENV_NAME.match(env_var or ""):
        raise CliError(
            "Expected the NAME of an environment variable, not a secret value."
        )
    value = os.environ.get(env_var, "").strip()
    if not value:
        label = env_var if _ECHOABLE_ENV_NAME.match(env_var) else "that you named"
        raise CliError(
            f"The environment variable {label} is not set or is empty. "
            "Set it, or use --mock-mode."
        )
    return value


def missing_sdk(package: str) -> CliError:
    """Build the error for a vendor SDK that is not installed."""
    return CliError(
        f"This live path needs {package}. Install it with: pip install {package}\n"
        "Or pass --mock-mode to run without it."
    )


def require_module(module: str, package: str) -> ModuleType:
    """Import a vendor SDK on first use, or raise the missing-SDK error."""
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise missing_sdk(package) from exc


def run_main(
    parser: argparse.ArgumentParser,
    body: Callable[[argparse.Namespace], int | None],
    argv: Sequence[str] | None = None,
) -> int:
    """Parse ``argv``, run ``body`` and turn expected failures into exit 1."""
    ensure_utf8_stdout()
    args = parser.parse_args(argv)
    setup_logging(getattr(args, "verbose", False))
    try:
        result = body(args)
    except (CliError, OSError, UnicodeDecodeError) as exc:
        logger.error("%s", exc, exc_info=getattr(args, "verbose", False))
        return EXIT_ERROR
    return EXIT_OK if result is None else result
