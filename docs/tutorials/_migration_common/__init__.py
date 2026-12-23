"""Shared helpers for the migration tutorials' companion scripts (Tutorials 41-45).

A script in a tutorial folder imports the package like this::

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _migration_common import cli, outputs  # noqa: E402

Only the standard library and PyYAML load at import time. Vendor SDKs load when a
live path first needs them. See README.md for the public API.
"""
