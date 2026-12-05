"""Generate deterministic synthetic inputs for the lakehouse schemas demo.

Scenario: a synthetic casino floor (slot telemetry) lands as daily CSV files,
nested JSON events and a spreadsheet-like export. All identifiers are synthetic
(``SLOT-####``); no PII.

Local simulation only. Nothing here talks to Fabric.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import pandas as pd

SEED = 4101
DAYS = 3
ROWS_PER_DAY = 400
ZONES = ("high-limit", "penny", "non-smoking", "bar-top")
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
JSON_EVENTS = 50
EXCEL_SHEETS = 27  # more than the documented 25-sheet limit on purpose


def _nested(rng: random.Random, depth: int) -> dict[str, object]:
    node: dict[str, object] = {"value": rng.randint(1, 99)}
    for level in range(depth, 0, -1):
        node = {f"l{level}": node}
    return node


def generate(out: Path, seed: int = SEED) -> dict[str, int]:
    rng = random.Random(seed)
    (out / "csv").mkdir(parents=True, exist_ok=True)
    (out / ".gitignore").write_text("*\n", encoding="utf-8")
    total = 0
    for day in range(DAYS):
        rows = [
            {
                "event_id": f"E{day}{i:05d}",
                "slot_id": f"SLOT-{rng.randint(1, 60):04d}",
                "zone": rng.choice(ZONES),
                "coin_in": round(rng.uniform(0, 500), 2),
                "event_day": f"2026-11-{day + 1:02d}",
            }
            for i in range(ROWS_PER_DAY)
        ]
        pd.DataFrame(rows).to_csv(out / "csv" / f"slots_day{day + 1}.csv", index=False)
        total += len(rows)
    # A file whose schema differs: shortcut transformations require identical schemas.
    pd.DataFrame([{"event_id": "X1", "slot_id": "SLOT-0001", "other": 1}]).to_csv(
        out / "csv" / "zz_bad_schema.csv", index=False
    )
    events = [
        {"event_id": f"J{i:04d}", "payload": _nested(rng, 6)}
        for i in range(JSON_EVENTS)
    ]
    (out / "events.json").write_text(json.dumps(events), encoding="utf-8")
    sheets = {
        f"Sheet{n + 1}": [{"badge": "007", "amount": n + 1}]
        for n in range(EXCEL_SHEETS)
    }
    (out / "workbook_sheets.json").write_text(json.dumps(sheets), encoding="utf-8")
    reviews = [f"note {i}: machine SLOT-{i:04d} jammed" for i in range(1, 6)]
    for i, text in enumerate(reviews):
        (out / f"note_{i}.txt").write_text(text, encoding="utf-8")
    (out / "note_ignored.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    return {"csv_rows": total, "json_events": JSON_EVENTS, "sheets": EXCEL_SHEETS}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    counts = generate(args.out, args.seed)
    print(f"wrote {counts} to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
