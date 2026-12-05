"""Appointment-reminder pilot generator (neutral, fully synthetic).

Models a pilot of an automated reminder service rolled out to some clinic sites
(``pilot`` cohort) while others (``control``) keep the status quo. Pilot sites
show a no-show-rate drop after their go-live date; each pilot site has a
distinct effect size so "which pilot sites cut no-shows the most" has a clear,
stable ranking for a fixed seed. No-show counts are stratified per
site/period (exact target rate) so the ranking does not depend on sampling noise.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, cast

import numpy as np
import pandas as pd

from ..base_generator import BaseGenerator
from ._common import guid

NUM_FACILITIES = 4
SITES_PER_FACILITY = 3
BASE_NO_SHOW_RATE = 0.22
CANCEL_RATE = 0.06
# Relative no-show reduction per pilot site, in rank order (distinct values).
PILOT_EFFECTS = (0.62, 0.55, 0.48, 0.41, 0.34, 0.27)
CONTROL_TREND = 0.03  # control sites drift slightly down on their own
GO_LIVE_FRACTION = 0.40  # pilot go-lives are staggered around this point of the window
OWNER_ROLES = ("Clinic Manager", "Scheduling Lead", "IT Coordinator", "Nurse Lead")
MILESTONES = (
    "Staff training",
    "Go-live review",
    "Vendor integration check",
    "30-day readout",
    "Scale decision",
)

APPOINTMENT_COLUMNS = [
    "appointment_id",
    "site_id",
    "patient_key",
    "scheduled_ts",
    "status",
    "cohort",
]


class AppointmentReminderGenerator(BaseGenerator):
    """Generate the seven ``bronze_pilot_*`` tables."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._facilities = self._build_facilities()
        self._sites = self._build_sites()

    # -- reference data ---------------------------------------------------
    def _build_facilities(self) -> pd.DataFrame:
        rows = []
        for i in range(NUM_FACILITIES):
            rows.append(
                {
                    "facility_id": f"FAC-{i + 1:02d}",
                    "facility_name": f"Example Health Center {chr(65 + i)}",
                    "region": ("North", "South", "East", "West")[i % 4],
                }
            )
        return pd.DataFrame(rows)

    def _build_sites(self) -> pd.DataFrame:
        total_days = max(1, (self.end_date - self.start_date).days)
        base = self.start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        n_sites = NUM_FACILITIES * SITES_PER_FACILITY
        # Alternate pilot/control so each facility hosts both cohorts.
        cohorts = ["pilot" if i % 2 == 0 else "control" for i in range(n_sites)]
        pilot_idx = [i for i, c in enumerate(cohorts) if c == "pilot"]
        # Shuffle which pilot site gets which effect rank (seeded, distinct).
        order = self.rng.permutation(len(pilot_idx))
        golive_offsets = self.rng.integers(-2, 3, size=len(pilot_idx))
        golive: dict[int, datetime] = {}
        effect: dict[int, float] = {}
        for k, i in enumerate(pilot_idx):
            offset = round(total_days * GO_LIVE_FRACTION) + int(golive_offsets[k])
            golive[i] = base + timedelta(days=max(1, offset))
            effect[i] = PILOT_EFFECTS[int(order[k]) % len(PILOT_EFFECTS)]
        ref = base + timedelta(days=max(1, round(total_days * GO_LIVE_FRACTION)))
        rows = []
        for i in range(n_sites):
            cohort = cohorts[i]
            rows.append(
                {
                    "site_id": f"SITE-{i + 1:02d}",
                    "facility_id": f"FAC-{i // SITES_PER_FACILITY + 1:02d}",
                    "site_name": f"Example Clinic {i + 1:02d}",
                    "cohort": cohort,
                    "go_live_date": golive[i].date() if cohort == "pilot" else None,
                    "reference_date": (golive[i] if cohort == "pilot" else ref).date(),
                    "baseline_no_show_rate": round(
                        BASE_NO_SHOW_RATE + float(self.rng.uniform(-0.02, 0.02)), 4
                    ),
                    "reminder_effect": effect.get(i, 0.0),
                }
            )
        return pd.DataFrame(rows)

    # -- appointments -----------------------------------------------------
    def _build_appointments(self, n: int) -> pd.DataFrame:
        sites = self._sites
        n_sites = len(sites)
        weights = self.rng.uniform(0.8, 1.2, size=n_sites)
        counts = np.maximum(2, np.round(weights / weights.sum() * n).astype(int))
        span_s = max(3600, int((self.end_date - self.start_date).total_seconds()))
        base = pd.Timestamp(self.start_date.replace(minute=0, second=0, microsecond=0))
        pool = max(10, n // 3)
        frames = []
        for s, (_, site) in enumerate(sites.iterrows()):
            k = int(counts[s])
            offs = np.sort(self.rng.integers(0, span_s, size=k))
            ts = (base + pd.to_timedelta(offs, unit="s")).floor("15min")
            ref = pd.Timestamp(site["reference_date"])
            post = np.asarray(ts >= ref)
            status = np.full(k, "attended", dtype=object)
            rate_pre = float(site["baseline_no_show_rate"])
            if site["cohort"] == "pilot":
                rate_post = rate_pre * (1 - float(site["reminder_effect"]))
            else:
                rate_post = rate_pre * (1 - CONTROL_TREND)
            for mask, rate in ((~post, rate_pre), (post, rate_post)):
                idx = np.flatnonzero(mask)
                if idx.size == 0:
                    continue
                n_ns = round(rate * idx.size)
                n_cx = round(CANCEL_RATE * idx.size)
                chosen = self.rng.permutation(idx)
                status[chosen[:n_ns]] = "no_show"
                status[chosen[n_ns : n_ns + n_cx]] = "cancelled"
            frames.append(
                pd.DataFrame(
                    {
                        "site_id": site["site_id"],
                        "patient_key": [
                            f"PK-{int(v):07d}"
                            for v in self.rng.integers(1, pool + 1, size=k)
                        ],
                        "scheduled_ts": ts,
                        "status": status,
                        "cohort": site["cohort"],
                    }
                )
            )
        df = pd.concat(frames, ignore_index=True)
        df = df.sort_values(["scheduled_ts", "site_id"], kind="stable").reset_index(
            drop=True
        )
        df.insert(0, "appointment_id", [f"APT-{i + 1:08d}" for i in range(len(df))])
        return df[APPOINTMENT_COLUMNS]

    # -- reminder channels ------------------------------------------------
    def _pilot_post_golive(self, appts: pd.DataFrame) -> pd.DataFrame:
        go = self._sites.set_index("site_id")["go_live_date"]
        merged = appts[appts["cohort"] == "pilot"].copy()
        merged["_go"] = pd.to_datetime(merged["site_id"].map(go))
        return merged[merged["scheduled_ts"] >= merged["_go"]].drop(columns="_go")

    def _app_row(
        self, a: Any, channel: str, event_type: str, ts: datetime
    ) -> dict[str, Any]:
        return {
            "event_id": guid(self.rng),
            "appointment_id": a.appointment_id,
            "site_id": a.site_id,
            "channel": channel,
            "event_type": event_type,
            "event_ts": ts,
            "app_version": f"2.{int(self.rng.integers(0, 6))}.{int(self.rng.integers(0, 10))}",
        }

    def _app_logs(self, rem: pd.DataFrame) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for a in rem.itertuples(index=False):
            channel = "push" if self.rng.random() < 0.6 else "sms"
            # itertuples over a datetime64 column yields pandas Timestamps (datetime subclass).
            sent = cast("pd.Timestamp", a.scheduled_ts) - timedelta(
                hours=int(self.rng.integers(24, 73))
            )
            rows.append(self._app_row(a, channel, f"{channel}_sent", sent))
            if self.rng.random() < 0.94:
                dt = sent + timedelta(seconds=int(self.rng.integers(1, 120)))
                rows.append(self._app_row(a, channel, f"{channel}_delivered", dt))
                if self.rng.random() < 0.55:
                    dt2 = dt + timedelta(minutes=int(self.rng.integers(1, 600)))
                    kind = "push_opened" if channel == "push" else "sms_link_clicked"
                    rows.append(self._app_row(a, channel, kind, dt2))
                    if self.rng.random() < 0.6:
                        confirm = dt2 + timedelta(seconds=int(self.rng.integers(5, 90)))
                        rows.append(
                            self._app_row(a, channel, "appointment_confirmed", confirm)
                        )
        cols = [
            "event_id",
            "appointment_id",
            "site_id",
            "channel",
            "event_type",
            "event_ts",
            "app_version",
        ]
        return pd.DataFrame(rows, columns=cols)

    def _vendor_logs(self, rem: pd.DataFrame) -> pd.DataFrame:
        n = len(rem)
        statuses = self.rng.choice(
            ["delivered", "failed", "pending"], size=n, p=[0.93, 0.05, 0.02]
        )
        reasons = self.rng.choice(
            ["invalid_number", "carrier_rejected", "timeout"], size=n
        )
        lead = self.rng.integers(24, 73, size=n)
        latency = self.rng.integers(1, 90, size=n)
        return pd.DataFrame(
            {
                "message_id": [guid(self.rng) for _ in range(n)],
                "appointment_id": rem["appointment_id"].to_numpy(),
                "site_id": rem["site_id"].to_numpy(),
                "vendor_name": "Example Messaging Vendor",
                "sent_ts": rem["scheduled_ts"].to_numpy() - pd.to_timedelta(lead, "h"),
                "delivery_status": statuses,
                "failure_reason": np.where(
                    statuses == "failed", reasons, np.array(None, dtype=object)
                ),
                "latency_seconds": latency,
            }
        )

    def _outreach(self, appts: pd.DataFrame) -> pd.DataFrame:
        pick = appts[self.rng.random(len(appts)) < 0.12]
        n = len(pick)
        outcomes = self.rng.choice(
            ["reached", "voicemail", "no_answer", "rescheduled", "declined"],
            size=n,
            p=[0.35, 0.25, 0.2, 0.15, 0.05],
        )
        lead = self.rng.integers(1, 49, size=n)
        return pd.DataFrame(
            {
                "outreach_id": [f"OUT-{i + 1:07d}" for i in range(n)],
                "appointment_id": pick["appointment_id"].to_numpy(),
                "site_id": pick["site_id"].to_numpy(),
                "call_ts": pick["scheduled_ts"].to_numpy() - pd.to_timedelta(lead, "h"),
                "outcome": outcomes,
                "call_duration_seconds": np.where(
                    np.isin(outcomes, ["reached", "rescheduled", "declined"]),
                    self.rng.integers(30, 420, size=n),
                    self.rng.integers(5, 40, size=n),
                ),
            }
        )

    def _tracker(self) -> pd.DataFrame:
        end = pd.Timestamp(self.end_date.date())
        milestone_by_status = {
            "Planning": 0,
            "Training": 0,
            "Live": 1,
            "Stabilizing": 3,
        }
        rows = []
        for s in self._sites.itertuples(index=False):
            if s.cohort == "pilot":
                # pilot sites always carry a date (None only for non-pilot cohorts).
                go = pd.Timestamp(cast("date", s.go_live_date))
                status = "Training" if go > end else "Live"
                if status == "Live" and (end - go).days > 21:
                    status = "Stabilizing"
            else:
                status = "Planning"
            rows.append(
                {
                    "site_id": s.site_id,
                    "site_name": s.site_name,
                    "cohort": s.cohort,
                    "status": status,
                    "owner_role": OWNER_ROLES[
                        int(self.rng.integers(0, len(OWNER_ROLES)))
                    ],
                    "next_milestone": MILESTONES[milestone_by_status[status]],
                }
            )
        return pd.DataFrame(rows)

    # -- public API -------------------------------------------------------
    def generate_record(self) -> dict[str, Any]:
        """Return one appointment record (full cohort shape needs ``generate_all``)."""
        return {
            str(k): v
            for k, v in self._build_appointments(len(self._sites) * 2)
            .iloc[0]
            .to_dict()
            .items()
        }

    def generate_all(self, n: int) -> dict[str, pd.DataFrame]:
        """Generate all tables; ``n`` is the number of appointments."""
        appts = self._build_appointments(max(n, 2 * len(self._sites)))
        rem = self._pilot_post_golive(appts)
        sites = self._sites.drop(columns=["baseline_no_show_rate", "reminder_effect"])
        return {
            "bronze_pilot_facilities": self._facilities,
            "bronze_pilot_sites": sites,
            "bronze_pilot_appointments": appts,
            "bronze_pilot_reminder_app_logs": self._app_logs(rem),
            "bronze_pilot_vendor_logs": self._vendor_logs(rem),
            "bronze_pilot_outreach_results": self._outreach(appts),
            "bronze_pilot_site_tracker": self._tracker(),
        }


def site_no_show_deltas(appts: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Per-site no-show rate before/after ``reference_date`` (go-live for pilots).

    Returns columns ``site_id, cohort, pre_rate, post_rate, reduction`` (pre - post,
    in rate points), sorted by ``reduction`` descending. Cancelled appointments
    are excluded from the denominator.
    """
    df = appts[appts["status"] != "cancelled"].merge(
        sites[["site_id", "reference_date"]], on="site_id"
    )
    df["post"] = df["scheduled_ts"] >= pd.to_datetime(df["reference_date"])
    df["ns"] = (df["status"] == "no_show").astype(float)
    g = df.groupby(["site_id", "cohort", "post"])["ns"].mean().unstack("post")
    out = g.rename(columns={False: "pre_rate", True: "post_rate"}).reset_index()
    out["reduction"] = out["pre_rate"] - out["post_rate"]
    return out.sort_values("reduction", ascending=False).reset_index(drop=True)
