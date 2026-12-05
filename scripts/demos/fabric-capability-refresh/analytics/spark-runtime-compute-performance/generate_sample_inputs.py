"""Generate deterministic synthetic inputs for the Spark compute demo.

Scenario: synthetic energy-grid meter readings plus job records, pool configs,
a sample ``pom.xml`` and a *synthetic* benchmark-run file used only to prove the
comparison harness refuses to report a ratio. No PII.

Local simulation only. Nothing here talks to Fabric.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import pandas as pd

SEED = 4102
METERS = 500
JOBS = 40
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"

POM = """<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>demo.synthetic</groupId>
  <artifactId>demo-libs</artifactId>
  <version>1.0.0</version>
  <dependencies>
    <dependency>
      <groupId>org.apache.commons</groupId>
      <artifactId>commons-lang3</artifactId>
      <version>3.14.0</version>
    </dependency>
  </dependencies>
</project>
"""


def generate(out: Path, seed: int = SEED) -> dict[str, int]:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    (out / ".gitignore").write_text("*\n", encoding="utf-8")
    readings = [
        {
            "meter_id": f"M{i:05d}",
            "feeder": f"F{rng.randint(1, 12):02d}",
            "kwh": round(rng.uniform(0.1, 9.9), 3),
            "reading_json": json.dumps(
                {"v": rng.randint(200, 250), "tags": ["a", "b"]}
            ),
        }
        for i in range(METERS)
    ]
    pd.DataFrame(readings).to_csv(out / "meter_readings.csv", index=False)
    jobs = [
        {
            "job_id": f"J{i:03d}",
            "kind": rng.choice(["notebook", "pipeline", "sjd"]),
            "vcores": rng.choice([8, 16, 32, 64]),
            "minutes": rng.randint(1, 20),
        }
        for i in range(JOBS)
    ]
    pd.DataFrame(jobs).to_csv(out / "jobs.csv", index=False)
    pool = {
        "name": "cr4a-demo-pool",
        "nodeFamily": "MemoryOptimized",
        "nodeSize": "Small",
        "autoScale": {"enabled": True, "minNodeCount": 1, "maxNodeCount": 2},
        "dynamicExecutorAllocation": {
            "enabled": True,
            "minExecutors": 1,
            "maxExecutors": 1,
        },
    }
    (out / "pool_config.json").write_text(json.dumps(pool, indent=2), encoding="utf-8")
    (out / "pom.xml").write_text(POM, encoding="utf-8")
    # Synthetic stand-ins; flagged so the harness never reports them as measurements.
    runs = {
        "synthetic": True,
        "dataset_rows": METERS,
        "baseline": [{"rows_out": METERS, "seconds": 10.0 + i} for i in range(3)],
        "candidate": [{"rows_out": METERS, "seconds": 8.0 + i} for i in range(3)],
    }
    (out / "benchmark_runs.json").write_text(
        json.dumps(runs, indent=2), encoding="utf-8"
    )
    return {"meters": METERS, "jobs": JOBS}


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
