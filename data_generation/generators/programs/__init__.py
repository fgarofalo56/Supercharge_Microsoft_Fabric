"""Neutral synthetic generators for the innovation-program demo pack.

``PROGRAM_BUILDERS`` mirrors ``dataset_builders.BUILDERS`` (same signature) and is
merged into ``generate.py --dataset`` dispatch.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

import pandas as pd

from .appointment_reminder import AppointmentReminderGenerator
from .pbi_activity import PbiActivityGenerator
from .program_portfolio import ProgramPortfolioGenerator
from .va_access import VaAccessGenerator

Frames = dict[str, pd.DataFrame]
Builder = Callable[[int, int, datetime, datetime], Frames]


def build_appointment_reminder(
    n: int, seed: int, start: datetime, end: datetime
) -> Frames:
    gen = AppointmentReminderGenerator(seed=seed, start_date=start, end_date=end)
    return gen.generate_all(n)


def build_program_portfolio(
    n: int, seed: int, start: datetime, end: datetime
) -> Frames:
    gen = ProgramPortfolioGenerator(seed=seed, start_date=start, end_date=end)
    return gen.generate_all(n)


def build_pbi_activity(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    gen = PbiActivityGenerator(seed=seed, start_date=start, end_date=end)
    return gen.generate_all(n)


def build_va_access(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    gen = VaAccessGenerator(seed=seed, start_date=start, end_date=end)
    return gen.generate_all(n)


PROGRAM_BUILDERS: dict[str, Builder] = {
    "appointment_reminder": build_appointment_reminder,
    "program_portfolio": build_program_portfolio,
    "pbi_activity": build_pbi_activity,
    "va_access": build_va_access,
}

__all__ = [
    "PROGRAM_BUILDERS",
    "AppointmentReminderGenerator",
    "PbiActivityGenerator",
    "ProgramPortfolioGenerator",
    "VaAccessGenerator",
]
