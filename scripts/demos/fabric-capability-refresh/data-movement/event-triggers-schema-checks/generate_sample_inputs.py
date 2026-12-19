"""Synthetic inputs for the event triggers and schema checks demo (data-movement group 09).

The events are fictional CloudEvents-shaped JSON lines kept in ``fixtures/events.jsonl``.
This script copies them with fixed line endings, writes the demo rules from
``event_rules.py`` as ``rules.json`` and records a SHA-256 per file in ``manifest.json``.
There is no randomness, no clock and no personal data.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/generate_sample_inputs.py --out <output-dir>

Output is byte-identical on every run. Nothing here makes a network call.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "sample_inputs" / "generated"
FIXTURE = HERE / "fixtures" / "events.jsonl"


def load_rules() -> Any:
    """Load the sibling rule module by path."""
    spec = importlib.util.spec_from_file_location(
        "_event_rules", HERE / "event_rules.py"
    )
    if spec is None or spec.loader is None:
        raise ImportError("event_rules")
    module = importlib.util.module_from_spec(spec)
    sys.modules["_event_rules"] = module
    spec.loader.exec_module(module)
    return module


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 text with LF line endings."""
    path.write_bytes(text.encode("utf-8"))


def write(out: Path) -> list[str]:
    """Write the input files and return their names."""
    rules = load_rules()
    raw = FIXTURE.read_text(encoding="utf-8")
    lines = [line for line in raw.splitlines() if line.strip()]
    write_text(out / "events.jsonl", "\n".join(lines) + "\n")
    write_text(
        out / "rules.json",
        json.dumps(rules.rules_document(), indent=2, sort_keys=True) + "\n",
    )
    return ["events.jsonl", "rules.json"]


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic inputs."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    names = write(args.out)
    manifest = {
        n: hashlib.sha256((args.out / n).read_bytes()).hexdigest() for n in names
    }
    write_text(
        args.out / "manifest.json",
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
    )
    total = sum((args.out / n).stat().st_size for n in [*names, "manifest.json"])
    print(f"wrote {len(names) + 1} files ({total} bytes) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
