"""Hygiene scan for the tracked ``demo-hub/`` tree (this repo is public).

Fails when a tracked file carries a real tenant/workspace/item GUID, a Fabric Apps host,
a ``ctid=`` tenant id, or a banned private-demo term. Failure messages name the
file and line and the match *category* only; the matched value is never printed.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
HUB = REPO_ROOT / "demo-hub"

PLACEHOLDER_PREFIX = "00000000-0000-0000-0000-"
GUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)
# Fabric appends a dash-less item GUID to auto-generated item names (e.g. ``*_ontology_eh_<32 hex>``).
DASHLESS_GUID_RE = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{32}(?![0-9a-fA-F])")
DASHLESS_PLACEHOLDER_PREFIX = "0" * 24
CTID_RE = re.compile(r"ctid=([^&\s\"'`)]*)")
HOST = "fabricapps" + ".net"  # assembled so this file never spells the host out

# Neutral wording only: identifiers of the removed private storyline, never a customer name.
BANNED_TERMS = [
    "Appointment Reminder",
    "pilot-storyline",
    "Innovation Program",
    "da_pilot_insights",
    "sm_pilot",
    "rpt_pilot",
    "lh_pilot",
    "wh_pilot_gold",
    "df_pilot_gold",
    "pl_pilot_site_tracker",
    "PilotKpis",
    "pilot-sources",
]
# The standalone word, so "Copilot" stays legal.
PILOT_WORD_RE = re.compile(r"(?<![A-Za-z])pilot(?![A-Za-z])", re.IGNORECASE)

SKIP_DIRS = {"node_modules", "dist", ".git", ".schema"}


def scan_text(text: str) -> list[tuple[int, str]]:
    """Return (line number, category) for every violation; never the matched value."""
    found: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if any(
            not m.group(0).lower().startswith(PLACEHOLDER_PREFIX)
            for m in GUID_RE.finditer(line)
        ):
            found.append((number, "non-placeholder GUID"))
        if any(
            not m.group(0).startswith(DASHLESS_PLACEHOLDER_PREFIX)
            for m in DASHLESS_GUID_RE.finditer(line)
        ):
            found.append((number, "non-placeholder dashless GUID"))
        if HOST in line.lower():
            found.append((number, "Fabric Apps host"))
        # A `${...}` interpolation is code, not a literal tenant id.
        if any(
            not m.group(1).startswith(("$", PLACEHOLDER_PREFIX))
            for m in CTID_RE.finditer(line)
        ):
            found.append((number, "non-placeholder ctid"))
        lowered = line.lower()
        if any(term.lower() in lowered for term in BANNED_TERMS):
            found.append((number, "banned private-demo term"))
        elif PILOT_WORD_RE.search(line):
            found.append((number, "private pilot wording"))
    return found


def hub_files() -> list[Path]:
    """Tracked files under demo-hub/; falls back to a walk when nothing is tracked yet."""
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", "demo-hub"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=False,
    )
    tracked = (
        [REPO_ROOT / p for p in result.stdout.decode("utf-8").split("\0") if p]
        if result.returncode == 0
        else []
    )
    if tracked:
        return [p for p in tracked if p.is_file()]
    if not HUB.is_dir():
        return []
    ignored = subprocess.run(
        [
            "git",
            "ls-files",
            "-z",
            "--others",
            "--ignored",
            "--exclude-standard",
            "--",
            "demo-hub",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        check=False,
    )
    ignored_paths = {
        REPO_ROOT / p for p in ignored.stdout.decode("utf-8").split("\0") if p
    }
    return [
        p
        for p in HUB.rglob("*")
        if p.is_file()
        and not (set(p.relative_to(HUB).parts) & SKIP_DIRS)
        and p not in ignored_paths
    ]


def read_text(path: Path) -> str | None:
    data = path.read_bytes()
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def test_scan_text_flags_categories_without_values() -> None:
    real = "-".join(["12345678", "1234", "1234", "1234", "123456789abc"])
    placeholder = PLACEHOLDER_PREFIX + "000000000001"
    sample = "\n".join(
        [
            f"id: {placeholder}",
            f"id: {real}",
            "https://x." + HOST,
            f"?ctid={real}",
            f"?ctid={PLACEHOLDER_PREFIX}000000000000&experience=fabric-developer",
            "Innovation Program",
            "the pilot sites",
            "Copilot Studio",
            "name: model_eh_" + real.replace("-", ""),
            "name: model_eh_" + "0" * 31 + "1",
        ]
    )
    assert scan_text(sample) == [
        (2, "non-placeholder GUID"),
        (3, "Fabric Apps host"),
        (4, "non-placeholder GUID"),
        (4, "non-placeholder ctid"),
        (6, "banned private-demo term"),
        (7, "private pilot wording"),
        (9, "non-placeholder dashless GUID"),
    ]


def test_demo_hub_tracked_files_are_scrubbed() -> None:
    files = hub_files()
    violations: list[str] = []
    for path in files:
        text = read_text(path)
        if text is None:
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        violations.extend(
            f"{rel}:{line}: {category}" for line, category in scan_text(text)
        )
    assert not violations, (
        "demo-hub hygiene violations (values withheld):\n" + "\n".join(violations)
    )
