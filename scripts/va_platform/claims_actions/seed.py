"""Deterministic synthetic claims worklist for the "Act from the report" demo.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Processing centers are invented.

``build_worklist(seed)`` is a pure function: the same seed always returns the
same ~600 pending disability claims. Centers, states and networks come from the
disability claims generator, so the worklist lines up with the backlog dashboard.
The two backlog-heavy centers (Ravenhaven and Maplevale) dominate the rows that
have waited more than 125 days.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

DEFAULT_SEED = 42
ROW_COUNT = 600
BACKLOG_DAYS = 125
ANCHOR = date(
    2026, 9, 30
)  # fixed "as of" date (end of the synthetic FY26), never now()

HEAVY_PREFIXES = ("Ravenhaven", "Maplevale")
HEAVY_SHARE = 0.40  # share of rows at the two backlog-heavy centers
HEAVY_OVER_125 = 0.75  # share of a heavy center's rows older than 125 days
OTHER_OVER_125 = 0.12

CLAIM_TYPES = ("Original", "Supplemental", "Increase")
CLAIM_TYPE_WEIGHTS = (0.22, 0.38, 0.40)
PRIORITIES = ("Standard", "PACT Act", "Homeless", "Terminally Ill")
PRIORITY_WEIGHTS = (0.66, 0.24, 0.07, 0.03)
STATUSES = ("Pending", "In Review")

COLUMNS = (
    "claim_id",
    "veteran_ref",
    "center_name",
    "network_id",
    "claim_type",
    "received_date",
    "days_pending",
    "priority",
    "status",
    "assigned_to",
    "last_action_at",
)

INSERT_SQL = (
    "INSERT INTO dbo.claim_worklist "
    "(claim_id, veteran_ref, center_name, network_id, claim_type, received_date, "
    "days_pending, priority, status, assigned_to, last_action_at) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)


def load_centers(seed: int = DEFAULT_SEED) -> list[dict[str, str]]:
    """Processing centers (name, state, network) from the disability claims generator."""
    from data_generation.generators.va import disability_claims

    frame, _ = disability_claims._centers(seed)
    return [
        {
            "center_name": str(row.center_name),
            "primary_state": str(row.primary_state),
            "network_id": str(row.network_id),
        }
        for row in frame.itertuples(index=False)
    ]


def heavy_centers(centers: Sequence[dict[str, str]]) -> list[dict[str, str]]:
    """The backlog-heavy centers: named ones if present, else the generator's outliers."""
    named = [c for c in centers if c["center_name"].startswith(HEAVY_PREFIXES)]
    if len(named) >= 2:
        return named
    from data_generation.generators.va import disability_claims

    return [centers[i] for i in disability_claims.OUTLIER_CENTERS]


def build_worklist(
    seed: int = DEFAULT_SEED,
    count: int = ROW_COUNT,
    centers: Sequence[dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Return ``count`` synthetic pending claims, oldest first. Deterministic per seed."""
    rng = random.Random(f"va-claims-worklist-{seed}")
    pool = list(centers) if centers is not None else load_centers(seed)
    heavy = heavy_centers(pool)
    heavy_names = {c["center_name"] for c in heavy}
    others = [c for c in pool if c["center_name"] not in heavy_names]

    rows: list[dict[str, Any]] = []
    for i in range(count):
        is_heavy = rng.random() < HEAVY_SHARE
        center = rng.choice(heavy if is_heavy else others)
        over = rng.random() < (HEAVY_OVER_125 if is_heavy else OTHER_OVER_125)
        if over:
            days = BACKLOG_DAYS + 1 + int(rng.expovariate(1 / 55.0))
            days = min(days, 420)
        else:
            days = rng.randint(8, BACKLOG_DAYS)
        rows.append(
            {
                "claim_id": f"CLM-{100000 + i}",
                "veteran_ref": f"VREF-{rng.randrange(16**6):06X}",
                "center_name": center["center_name"],
                "network_id": center["network_id"],
                "claim_type": rng.choices(CLAIM_TYPES, CLAIM_TYPE_WEIGHTS)[0],
                "received_date": (ANCHOR - timedelta(days=days)).isoformat(),
                "days_pending": days,
                "priority": rng.choices(PRIORITIES, PRIORITY_WEIGHTS)[0],
                "status": rng.choices(STATUSES, (0.85, 0.15))[0],
                "assigned_to": (
                    f"Rater {rng.randint(1, 40):02d}" if rng.random() < 0.7 else None
                ),
                "last_action_at": None,
            }
        )
    rows.sort(key=lambda r: (-r["days_pending"], r["claim_id"]))
    return rows


def backlog_share(rows: Iterable[dict[str, Any]]) -> dict[str, float]:
    """Share of the over-125-day rows held by each center (for tests and the doc)."""
    over = [r for r in rows if r["days_pending"] > BACKLOG_DAYS]
    total = len(over) or 1
    shares: dict[str, float] = {}
    for r in over:
        shares[r["center_name"]] = shares.get(r["center_name"], 0.0) + 1 / total
    return shares


def to_params(row: dict[str, Any]) -> tuple[Any, ...]:
    """One row as a parameter tuple in INSERT_SQL column order."""
    return tuple(row[c] for c in COLUMNS)


def write_worklist(
    conn: Any, rows: Sequence[dict[str, Any]], reseed: bool = False
) -> int:
    """Insert the worklist through a DB-API connection. Returns rows inserted.

    Seeds only an empty table unless ``reseed`` is set (which clears the action
    history too, so a demo can be reset between runs). All SQL is parameterized.
    """
    cur = conn.cursor()
    if reseed:
        cur.execute("DELETE FROM dbo.claim_actions")
        cur.execute("DELETE FROM dbo.claim_worklist")
    cur.execute("SELECT COUNT(*) FROM dbo.claim_worklist")
    existing = int(cur.fetchone()[0])
    if existing:
        conn.commit()
        return 0
    cur.executemany(INSERT_SQL, [to_params(r) for r in rows])
    conn.commit()
    return len(rows)
