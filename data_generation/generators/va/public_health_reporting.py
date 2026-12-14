"""Synthetic person-level records for a fictional federal public health reporting program.

This module lives in the ``va`` package only because the package auto-registers any
module that follows the contract in its ``__init__.py``; the scenario itself has no
connection to any real agency, program or person.

All data is synthetic. Every identifier is built so that it cannot belong to anyone:

* SSN: 900-series area and a middle group of 10-49. Real taxpayer identification
  numbers use middle groups 70-99, so this range is disjoint from them
  (``BaseGenerator.synthetic_ssn`` is deliberately NOT used for that reason).
* Payment card number: chosen only from the card industry's published test numbers
  (``TEST_CARDS``). They pass the Luhn checksum and are issued to nobody. A card
  type and an expiry sit beside them because Purview uses nearby keywords as
  supporting evidence.
* Email: ``example.com`` (reserved by RFC 2606). Names come from constant, clearly
  fictional lists. Regions are fictional (``Region 01``), never a state or county.
* ``record_hash`` is an HMAC-SHA-256 of the person id and SSN keyed with
  ``FABRIC_POC_HASH_SALT`` (same scheme as ``BaseGenerator.hash_value``).

The same frame feeds two deliberately different models: a governed aggregate-only
model and an over-wide anti-pattern model. See ``docs/use-cases/governance/public-health-safe-sharing.md``.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from pathlib import Path

KEY = "public_health_reporting"
STEMS = ["bronze_public_health_person"]
DEFAULT_COUNT = 4_000
MAX_COUNT = 500_000
REQUIRES_ENV = ("FABRIC_POC_HASH_SALT",)
SALT_ENV = "FABRIC_POC_HASH_SALT"

REGIONS = [f"Region {i:02d}" for i in range(1, 9)]
REGION_WEIGHTS = [0.22, 0.18, 0.15, 0.13, 0.11, 0.09, 0.07, 0.05]
PROGRAMS = ["Program Alpha", "Program Beta", "Program Gamma", "Program Delta"]
PROGRAM_WEIGHTS = [0.40, 0.30, 0.20, 0.10]
CONDITION_GROUPS = [f"Condition Group {c}" for c in "ABCDEF"]
CONDITION_WEIGHTS = [0.30, 0.25, 0.20, 0.12, 0.08, 0.05]

FIRST_NAMES = [
    "Aster", "Briar", "Cedar", "Dahlia", "Elm", "Fennel", "Garnet", "Hazel",
    "Iris", "Juniper", "Kestrel", "Linden", "Maple", "Nettle", "Olive", "Pine",
]  # fmt: skip
LAST_NAMES = [
    "Testperson", "Samplewood", "Exampleton", "Placeholder", "Fictionson",
    "Mockridge", "Dummyfield", "Syntheford", "Notreal", "Demoworth",
]  # fmt: skip
STREETS = ["Placeholder Lane", "Example Road", "Sample Court", "Fictional Way"]

# Published test card numbers. The only card numbers this module can emit.
TEST_CARDS: dict[str, str] = {
    "4111111111111111": "Visa",
    "5555555555554444": "Mastercard",
    "378282246310005": "American Express",
    "6011111111111117": "Discover",
}
CARD_EXPIRIES = ["12/29", "06/30", "03/31", "09/28"]

PERSON_COLUMNS = [
    "person_id",
    "first_name",
    "last_name",
    "ssn",
    "birth_date",
    "email",
    "street_address",
    "program",
    "diagnosis_group",
    "region",
    "months_enrolled",
    "payment_card_number",
    "card_type",
    "card_expiry",
    "record_hash",
]

_SSN_SPACE = 100 * 40 * 9999  # area 900-999 x group 10-49 x serial 0001-9999
_SSN_STRIDE = 1_000_003  # prime, coprime to the space: unique values, scrambled order


def synthetic_ssn(index: int, offset: int) -> str:
    """900-series SSN with a middle group of 10-49 (never a real SSN, never an ITIN range)."""
    s = (index * _SSN_STRIDE + offset) % _SSN_SPACE
    serial = s % 9999 + 1
    group = 10 + (s // 9999) % 40
    area = 900 + s // (9999 * 40)
    return f"{area:03d}-{group:02d}-{serial:04d}"


def luhn_valid(number: str) -> bool:
    """Luhn checksum, used by the tests to prove the test card numbers are well-formed."""
    total = 0
    for pos, ch in enumerate(reversed(number)):
        d = int(ch)
        if pos % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _hash(value: str) -> str:
    salt = os.environ.get(SALT_ENV)
    if not salt:
        raise ValueError(
            f"{SALT_ENV} must be set (any non-empty value): hashing PII with an "
            "empty salt is rainbow-table vulnerable."
        )
    return hmac.new(
        salt.encode("utf-8"), value.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 9001])

    first = rng.choice(FIRST_NAMES, size=n)
    last = rng.choice(LAST_NAMES, size=n)
    region = rng.choice(REGIONS, size=n, p=REGION_WEIGHTS)
    program = rng.choice(PROGRAMS, size=n, p=PROGRAM_WEIGHTS)
    condition = rng.choice(CONDITION_GROUPS, size=n, p=CONDITION_WEIGHTS)
    months = rng.integers(1, 13, size=n)
    birth = pd.to_datetime("1940-01-01") + pd.to_timedelta(
        rng.integers(0, 365 * 65, size=n), unit="D"
    )
    house = rng.integers(1, 9999, size=n)
    street = rng.choice(STREETS, size=n)
    cards = list(TEST_CARDS)
    card = rng.choice(cards, size=n)
    expiry = rng.choice(CARD_EXPIRIES, size=n)
    offset = int(rng.integers(0, _SSN_SPACE))

    ids = [f"PH{i + 1:06d}" for i in range(n)]
    ssn = [synthetic_ssn(i, offset) for i in range(n)]
    df = pd.DataFrame(
        {
            "person_id": ids,
            "first_name": first,
            "last_name": last,
            "ssn": ssn,
            "birth_date": birth.strftime("%Y-%m-%d"),
            "email": [
                f"{f}.{ln}.{i + 1}@example.com".lower()
                for i, (f, ln) in enumerate(zip(first, last, strict=True))
            ],
            "street_address": [
                f"{h} {s}, Sampletown"
                for h, s in zip(house.tolist(), street.tolist(), strict=True)
            ],
            "program": program,
            "diagnosis_group": condition,
            "region": region,
            "months_enrolled": months.astype(int),
            "payment_card_number": card,
            "card_type": [TEST_CARDS[c] for c in card.tolist()],
            "card_expiry": expiry,
            "record_hash": [_hash(f"{p}|{s}") for p, s in zip(ids, ssn, strict=True)],
        },
        columns=PERSON_COLUMNS,
    )
    return {"bronze_public_health_person": df}
