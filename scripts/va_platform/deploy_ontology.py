#!/usr/bin/env python3
"""Deploy the "VA knowledge graph" Fabric IQ ontology.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Creates (or updates) the Ontology item ``va_mission_ontology`` in ``VA - AI Agents``
with entity types Network, Facility, ProviderNetwork, ProcessingCenter,
BudgetAccount and Cemetery bound to the gold tables that carry them, plus the
relationships Facility -> Network and ProcessingCenter -> Network.

Data bindings point at the ``lh_gold`` lakehouse in each source workspace. If the
service rejects cross-workspace bindings, the script retries once with only the
``VA - Health Access`` lakehouse (``--scope health-access`` does that directly).

Default is a DRY RUN that prints the REST call and the definition part list and
makes no network call. Pass ``--apply`` to execute.

Run::

    python -m scripts.va_platform.deploy_ontology            # dry run
    python -m scripts.va_platform.deploy_ontology --apply
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.demo_deploy import fabric as f
from scripts.va_platform import _common as c
from scripts.va_platform.ontology import definition as d


def resolve_ids(api: c.Api, scope: str) -> dict[str, dict[str, str]]:
    ids: dict[str, dict[str, str]] = {}
    for name in d.workspaces_needed(scope):
        ws = api.workspace(name)
        lh = api.find(ws, d.GOLD_LAKEHOUSE, "Lakehouse")
        if not lh:
            raise SystemExit(f"lakehouse {d.GOLD_LAKEHOUSE} not found in {name}")
        ids[name] = {"workspace": ws, "lakehouse": lh}
    return ids


def deploy(api: c.Api, scope: str) -> str:
    ids = resolve_ids(api, scope)
    chosen = d.plan(scope)
    api.say(
        f"scope {scope}: entities {[e.name for e in chosen.entities]}, "
        f"relationships {[r.name for r in chosen.relationships]}"
    )
    files = d.build_files(ids, scope)
    api.say("definition parts: " + ", ".join(sorted(files)))
    definition = {"parts": [f.part(p, t) for p, t in files.items()]}
    target = api.workspace(c.WS_AI_AGENTS)
    return api.ensure_typed(
        target,
        "ontologies",
        "Ontology",
        d.ONTOLOGY_NAME,
        description=d.ONTOLOGY_DESCRIPTION,
        definition=definition,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="execute (default: dry run)")
    ap.add_argument(
        "--scope",
        choices=(d.SCOPE_ALL, d.SCOPE_ONE),
        default=d.SCOPE_ALL,
        help="all: bind across workspaces; health-access: one lakehouse only",
    )
    args = ap.parse_args(argv)

    api = c.Api(apply=args.apply)
    api.say(c.DISCLAIMER)
    api.say(f"mode: {'APPLY' if args.apply else 'DRY RUN (no network calls)'}")
    api.step(f"Ontology {d.ONTOLOGY_NAME} in {c.WS_AI_AGENTS}")
    for note in d.SKIPPED_RELATIONSHIPS:
        api.say(f"skipped relationship: {note}")
    try:
        deploy(api, args.scope)
    except (RuntimeError, TimeoutError) as exc:
        if not args.apply or args.scope == d.SCOPE_ONE:
            raise
        api.say(
            f"WARNING: cross-workspace create failed ({exc}); retrying with one lakehouse"
        )
        deploy(api, d.SCOPE_ONE)
    api.manual(
        "Check the ontology in the portal",
        [
            f"Open {d.ONTOLOGY_NAME} in {c.WS_AI_AGENTS}; the entity types and bindings should list.",
            "If the item is missing, enable the tenant settings 'Users can create Fabric items' "
            "and 'Users can create ontology (preview) items'.",
            "Preview a Facility or ProcessingCenter entity to confirm the binding returns rows.",
        ],
    )
    api.say(
        "\ndone."
        if args.apply
        else "\ndry run complete; nothing was sent. Re-run with --apply."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
