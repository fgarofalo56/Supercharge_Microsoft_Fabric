"""LOCAL SIMULATION for the Dataflow Gen2 demo (group 04). Not executed in Fabric.

Re-implements, in plain Python, the *expected outcome* of the cleaning pipeline
(type, trim, dedupe, group), partitioned processing, destination update
methods, diagnostics parsing, parameter/definition payload shapes and
configuration rules documented for Dataflow Gen2. It does not run Power Query,
the Dataflow engine, AI Functions or any Fabric API; passing it is not evidence
that a dataflow behaves this way. Capabilities that exist only in the portal
(My/Shared queries, Monitoring hub details, authoring-experience enhancements,
the Data Factory MCP tooling) are listed as PORTAL and are never simulated.
Exit code is 0 when every local assertion holds, 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
Row = dict[str, object]
Ctx = dict[str, object]

ROW_IDS = [
    "dm-pipelines-mcp",
    "dm-dataflow-gen2-core",
    "dm-dataflow-partitioned-compute",
    "dm-dataflow-new-destinations",
    "dm-dataflow-optimized-lakehouse-copy",
    "dm-dataflow-my-queries",
    "dm-dataflow-shared-queries",
    "dm-dataflow-diagnostics-download",
    "dm-dataflow-monitoring-hub-details",
    "dm-dataflow-destination-expressions-schema",
    "dm-dataflow-public-api-parameters",
    "dm-dataflow-authoring-enhancements",
    "dm-dataflow-ai-prompt-transform",
    "dm-dataflow-cicd-default-save-as",
]
PORTAL_ONLY = {
    "dm-pipelines-mcp": "tooling item (GitHub project); install/connect steps are manual",
    "dm-dataflow-my-queries": "portal-only; no documented API",
    "dm-dataflow-shared-queries": "portal-only preview; no documented API",
    "dm-dataflow-monitoring-hub-details": "portal-only preview; no documented API",
    "dm-dataflow-authoring-enhancements": "UI-only; portal walkthrough",
}


def load_loans(path: Path) -> list[Row]:
    """Read ``loans.csv`` rows as dicts of strings."""
    with path.open(newline="", encoding="utf-8") as handle:
        return [dict(r) for r in csv.DictReader(handle)]


def clean(rows: list[Row]) -> list[Row]:
    """Trim text, parse amounts (drop unparseable), then drop exact-duplicate loan ids."""
    out: dict[str, Row] = {}
    for r in rows:
        try:
            amount = int(str(r["amount_cents"]))
        except ValueError:
            continue
        row = {**r, "state": str(r["state"]).strip(), "amount_cents": amount}
        out.setdefault(str(row["loan_id"]), row)
    return list(out.values())


def by_state(rows: list[Row]) -> dict[str, tuple[int, int]]:
    """State -> (loan count, total amount cents)."""
    agg: dict[str, tuple[int, int]] = {}
    for r in rows:
        n, total = agg.get(str(r["state"]), (0, 0))
        agg[str(r["state"])] = (n + 1, total + int(r["amount_cents"]))  # type: ignore[call-overload]
    return agg


# --- per-row assertions -----------------------------------------------------


def a_core(ctx: Ctx) -> None:
    raw: list[Row] = ctx["loans"]  # type: ignore[assignment]
    m = ctx["manifest"]
    assert len(raw) == m["raw_rows"]  # type: ignore[index]
    cleaned = clean(raw)
    assert m["distinct_loans"] - m["bad_amounts"] <= len(cleaned) <= m["distinct_loans"]  # type: ignore[index,operator]
    assert len({r["loan_id"] for r in cleaned}) == len(cleaned), (
        "dedupe leaves unique loan ids"
    )
    assert all(r["state"] == str(r["state"]).strip() for r in cleaned)
    assert clean(cleaned) == cleaned, "cleaning is idempotent"
    agg = by_state(cleaned)
    assert sum(n for n, _ in agg.values()) == len(cleaned) and len(agg) == m["states"]  # type: ignore[index]


def a_partitioned(ctx: Ctx) -> None:
    raw: list[Row] = ctx["loans"]  # type: ignore[assignment]
    whole = sorted(clean(raw), key=lambda r: str(r["loan_id"]))
    parts: dict[str, list[Row]] = {}
    for r in raw:
        parts.setdefault(str(r["state"]).strip(), []).append(r)
    merged = sorted(
        (x for p in parts.values() for x in clean(p)), key=lambda r: str(r["loan_id"])
    )
    assert merged == whole, "partitioned result must equal single-pass result"
    assert len(parts) == ctx["manifest"]["states"]  # type: ignore[index]


def apply_destination(
    existing: list[Row], new: list[Row], method: str, mapping: dict[str, str]
) -> list[Row]:
    """Map columns, then append or replace. Unmapped source columns are an error."""
    missing = [c for c in new[0] if c not in mapping]
    if missing:
        raise ValueError(f"unmapped columns: {missing}")
    mapped = [{mapping[k]: v for k, v in r.items()} for r in new]
    if method == "replace":
        return mapped
    if method == "append":
        return existing + mapped
    raise ValueError(f"unknown update method {method}")


def a_destinations(ctx: Ctx) -> None:
    cleaned = clean(ctx["loans"])  # type: ignore[arg-type]
    mapping = {k: k.upper() for k in cleaned[0]}
    once = apply_destination([], cleaned, "append", mapping)
    twice = apply_destination(once, cleaned, "append", mapping)
    assert len(twice) == 2 * len(cleaned), "append doubles rows on a re-run"
    assert len(apply_destination(twice, cleaned, "replace", mapping)) == len(cleaned), (
        "replace is idempotent"
    )
    try:
        apply_destination([], cleaned, "append", {"loan_id": "ID"})
    except ValueError as exc:
        assert "unmapped" in str(exc)
    else:
        raise AssertionError("unmapped columns must be rejected")


def a_staging(ctx: Ctx) -> None:
    cleaned = clean(ctx["loans"])  # type: ignore[arg-type]
    staged = json.loads(json.dumps(cleaned))  # serialise through a staging boundary
    assert staged == cleaned, "output must not depend on whether staging is used"
    assert by_state(staged) == by_state(cleaned)


def a_diagnostics(ctx: Ctx) -> None:
    diag: list[Row] = ctx["diag"]  # type: ignore[assignment]
    assert len(diag) == ctx["manifest"]["diagnostic_rows"]  # type: ignore[index]
    per_query: dict[str, list[Row]] = {}
    for r in diag:
        per_query.setdefault(str(r["query"]), []).append(r)
    assert set(per_query) == {"Loans", "LoansByState"}
    for steps in per_query.values():
        assert len(steps) == 6
        slowest = max(steps, key=lambda s: int(s["duration_ms"]))  # type: ignore[call-overload]
        assert int(slowest["duration_ms"]) <= sum(int(s["duration_ms"]) for s in steps)  # type: ignore[call-overload]
    assert all(int(r["duration_ms"]) > 0 for r in diag)  # type: ignore[call-overload]


def sanitize(name: str) -> str:
    """Resolve to a conservative table name (letters, digits, underscore)."""
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def a_expressions(ctx: Ctx) -> None:
    p = ctx["params"]
    template = "Loans_{fiscal_year}_{region}"
    resolved = sanitize(template.format(**p))  # type: ignore[arg-type]
    assert resolved == "Loans_2026_mountain_west", "expression resolves from parameters"
    schema = "lending" if p["region"] == "mountain-west" else "dbo"  # type: ignore[index]
    assert schema == "lending"
    assert sanitize("bad name;drop") == "bad_name_drop"


def definition_parts(mashup: str, logical_id: str, name: str) -> list[dict[str, str]]:
    """Definition parts shaped like the documented create-with-definition payload."""
    content = {
        "editingSessionMashup": {
            "mashupName": "",
            "mashupDocument": mashup,
            "queryGroups": [],
            "documentLocale": "en-US",
            "defaultOutputDestinationConfiguration": None,
        }
    }
    platform = {
        "metadata": {"type": "Dataflow", "displayName": name},
        "config": {"version": "2.0", "logicalId": logical_id},
    }
    enc = lambda obj: base64.b64encode(json.dumps(obj).encode()).decode()  # noqa: E731
    return [
        {
            "path": "dataflow-content.json",
            "payload": enc(content),
            "payloadType": "InlineBase64",
        },
        {"path": ".platform", "payload": enc(platform), "payloadType": "InlineBase64"},
    ]


def a_api_parameters(ctx: Ctx) -> None:
    mashup = 'section Section1;\r\nshared Loans = let Source = #table({"loan_id"}, {{"L1"}}) in Source;\r\n'
    parts = definition_parts(
        mashup, "00000000-0000-0000-0000-000000000000", "Loans demo"
    )
    content = json.loads(base64.b64decode(parts[0]["payload"]))
    assert content["editingSessionMashup"]["mashupDocument"] == mashup, (
        "Base64 round trip"
    )
    assert (
        content["editingSessionMashup"]["defaultOutputDestinationConfiguration"] is None
    ), (
        "a destination cannot be authored through the definition API; add it in the portal"
    )
    defaults = {"fiscal_year": 2026, "region": "mountain-west"}
    override = {"fiscal_year": 2027}
    assert {**defaults, **override} == {"fiscal_year": 2027, "region": "mountain-west"}
    refresh = {
        "executionData": {
            "DataflowName": "<dataflow-name>",
            "OwnerUserPrincipalName": "<upn>",
            "OwnerUserObjectId": "<object-id>",
        }
    }
    assert set(refresh["executionData"]) == {
        "DataflowName",
        "OwnerUserPrincipalName",
        "OwnerUserObjectId",
    }


def validate_ai_config(cfg: dict[str, object]) -> list[str]:
    """Documented restrictions for the AI prompt transform."""
    err = []
    if cfg.get("item") != "Dataflow Gen2 (CI/CD)":
        err.append("Dataflow Gen2 (CI/CD) only")
    if cfg.get("gateway") == "vnet":
        err.append("VNet data gateway not supported")
    if not cfg.get("privacy_levels_set"):
        err.append("privacy levels required for other sources")
    return err


def a_ai(ctx: Ctx) -> None:
    good = {
        "item": "Dataflow Gen2 (CI/CD)",
        "gateway": None,
        "privacy_levels_set": True,
    }
    assert validate_ai_config(good) == []
    assert any(
        "CI/CD" in e for e in validate_ai_config({**good, "item": "Dataflow Gen2"})
    )
    assert any("VNet" in e for e in validate_ai_config({**good, "gateway": "vnet"}))
    cap = int(ctx["params"]["ai_row_cap"])  # type: ignore[call-overload,index]
    cleaned = clean(ctx["loans"])  # type: ignore[arg-type]
    sample = cleaned[:cap]
    # Deterministic STAND-IN for a model call: NOT AI Functions, only exercises the output contract.
    labels = {
        "very-large" if int(r["amount_cents"]) > 500_000_00 else "standard"
        for r in sample
    }  # type: ignore[call-overload]
    assert len(sample) == cap and labels <= {"very-large", "standard"}, (
        "row cap bounds the billed rows"
    )


def a_cicd(ctx: Ctx) -> None:
    parts = definition_parts(
        "section Section1;", "11111111-1111-1111-1111-111111111111", "Loans demo"
    )
    assert {p["path"] for p in parts} == {"dataflow-content.json", ".platform"}
    original = json.loads(base64.b64decode(parts[1]["payload"]))
    copy = json.loads(json.dumps(original))
    copy["config"]["logicalId"] = "22222222-2222-2222-2222-222222222222"
    copy["metadata"]["displayName"] = "Loans demo (copy)"
    assert copy["config"]["logicalId"] != original["config"]["logicalId"], (
        "Save As yields a new logical id"
    )

    def can_create(kind: str, on: date) -> bool:
        return not (kind == "classic" and on >= date(2026, 4, 1))

    assert can_create("cicd", date(2026, 12, 4)) and not can_create(
        "classic", date(2026, 12, 4)
    )
    assert can_create("classic", date(2026, 3, 31)), (
        "classic creation was removed April 2026"
    )


ASSERTIONS: dict[str, Callable[[Ctx], None]] = {
    "dm-dataflow-gen2-core": a_core,
    "dm-dataflow-partitioned-compute": a_partitioned,
    "dm-dataflow-new-destinations": a_destinations,
    "dm-dataflow-optimized-lakehouse-copy": a_staging,
    "dm-dataflow-diagnostics-download": a_diagnostics,
    "dm-dataflow-destination-expressions-schema": a_expressions,
    "dm-dataflow-public-api-parameters": a_api_parameters,
    "dm-dataflow-ai-prompt-transform": a_ai,
    "dm-dataflow-cicd-default-save-as": a_cicd,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load generated inputs; exit 2 with guidance when they are missing."""
    needed = ["loans.csv", "diagnostics.csv", "params.json", "manifest.json"]
    missing = [n for n in needed if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. "
            "Run generate_sample_inputs.py first.\n"
        )
        raise SystemExit(2)
    with (inputs / "diagnostics.csv").open(newline="", encoding="utf-8") as handle:
        diag: list[Row] = [dict(r) for r in csv.DictReader(handle)]
    return {
        "loans": load_loans(inputs / "loans.csv"),
        "diag": diag,
        "params": json.loads((inputs / "params.json").read_text(encoding="utf-8")),
        "manifest": json.loads((inputs / "manifest.json").read_text(encoding="utf-8")),
    }


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 04).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    assert set(ROW_IDS) == set(ASSERTIONS) | set(PORTAL_ONLY), (
        "every row id needs a local or portal entry"
    )
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    local = 0
    for row_id in ROW_IDS:
        if row_id in PORTAL_ONLY:
            print(f"PORTAL {row_id}: {PORTAL_ONLY[row_id]}")
            continue
        local += 1
        try:
            ASSERTIONS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    print(
        f"{local - failures}/{local} local assertions passed; {len(PORTAL_ONLY)} portal-only rows"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
