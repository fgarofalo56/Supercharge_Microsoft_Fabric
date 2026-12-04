"""Send synthetic VA IT-ops events to an Azure Event Hub using Entra auth.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Authentication is ``DefaultAzureCredential`` only (``az login`` locally, a
managed identity in Azure). The signed-in principal needs the
"Azure Event Hubs Data Sender" role on the hub. No connection strings or
keys are accepted or stored.

Usage::

    python scripts/va_ai/itops_producer.py --namespace <ns>.servicebus.windows.net \
        --hub va-itops --rate 5 --minutes 10
    python scripts/va_ai/itops_producer.py --dry-run --minutes 1   # no Azure
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from itertools import islice
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from azure.eventhub import EventData, EventHubProducerClient
from azure.identity import DefaultAzureCredential

from data_generation.generators.va.itops_events import iter_events

DEFAULT_HUB = "va-itops"
DEFAULT_RATE = 5
MAX_RATE = 50
MAX_MINUTES = 120
NAMESPACE_ENV = "VA_ITOPS_NAMESPACE"


def _bounded_int(name: str, low: int, high: int):
    def parse(value: str) -> int:
        n = int(value)
        if not low <= n <= high:
            raise argparse.ArgumentTypeError(
                f"{name} must be between {low} and {high} (got {n})"
            )
        return n

    return parse


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Stream synthetic VA IT-ops events to Azure Event Hubs (Entra auth)."
    )
    p.add_argument(
        "--namespace",
        default=os.environ.get(NAMESPACE_ENV),
        help=f"Event Hubs FQDN, e.g. <ns>.servicebus.windows.net (env {NAMESPACE_ENV})",
    )
    p.add_argument("--hub", default=DEFAULT_HUB, help="Event hub name")
    p.add_argument(
        "--rate",
        type=_bounded_int("--rate", 1, MAX_RATE),
        default=DEFAULT_RATE,
        help=f"Events per second (1-{MAX_RATE})",
    )
    p.add_argument(
        "--minutes",
        type=_bounded_int("--minutes", 1, MAX_MINUTES),
        required=True,
        help=f"Run duration in minutes (1-{MAX_MINUTES}); required, never unbounded",
    )
    p.add_argument("--seed", type=int, default=42)
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print JSON lines to stdout; do not contact Azure",
    )
    return p


def run(args: argparse.Namespace) -> int:
    """Run the producer; returns the number of events emitted."""
    events = iter_events(seed=args.seed, rate_per_sec=args.rate)
    ticks = args.minutes * 60
    sent = 0
    batches = 0
    client = None
    try:
        if not args.dry_run:
            client = EventHubProducerClient(
                fully_qualified_namespace=args.namespace,
                eventhub_name=args.hub,
                credential=DefaultAzureCredential(),
            )
        for _ in range(ticks):
            chunk = list(islice(events, args.rate))
            if args.dry_run:
                for ev in chunk:
                    print(json.dumps(ev), flush=True)
                sent += len(chunk)
                continue
            batch = client.create_batch()
            for ev in chunk:
                batch.add(EventData(json.dumps(ev)))
            client.send_batch(batch)
            sent += len(chunk)
            batches += 1
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nInterrupted; stopping.", file=sys.stderr)
    except BrokenPipeError:
        # Downstream consumer (e.g. `head`) closed the pipe.
        sys.stderr.close()
    finally:
        if client is not None:
            client.close()
    if not args.dry_run:
        print(f"Sent {sent} events in {batches} batches to {args.hub}", file=sys.stderr)
    return sent


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.dry_run and not args.namespace:
        print(
            f"error: --namespace or env {NAMESPACE_ENV} is required (or use --dry-run)",
            file=sys.stderr,
        )
        return 2
    run(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
