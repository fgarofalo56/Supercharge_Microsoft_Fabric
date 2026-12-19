"""LOCAL SIMULATION for analytics group 09 (Warehouse security, OPENROWSET and search). Not executed in Fabric.

Prints what row-level security, column-level security and dynamic data masking do
to one query, how OPENROWSET type inference goes wrong on drifting files and is
fixed with a WITH schema, and how vector, full-text and fused ranks differ. Then
it asserts the results. It proves expected-result invariants a portal run must
satisfy; it does not exercise any Fabric service, and passing it is not evidence
that Fabric behaves this way. Every rule is cited in the rule modules or printed
as a demo assumption.

Exit code is 0 when every local assertion holds, 1 otherwise, 2 for missing inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

HERE = Path(__file__).resolve().parent
DEFAULT_INPUTS = HERE / "sample_inputs" / "generated"
README = (
    HERE.parents[4]
    / "docs"
    / "tutorials"
    / "capability-refresh"
    / "analytics"
    / "09-warehouse-security-openrowset-search"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = [
    "accounts.csv",
    "user_region.csv",
    "openrowset/sales_2026_01.csv",
    "openrowset/sales_2026_02.csv",
    "openrowset/sales_2026_03.csv",
    "search_documents.jsonl",
]
ROW_IDS = [
    "analytics-warehouse-granular-security",
    "analytics-warehouse-openrowset-onelake",
    "dm-cosmosdb-search-vector-fulltext-hybrid",
]
PORTAL_ONLY: list[str] = []
NORTH = "nora.north@example.com"
SOUTH = "sam.south@example.com"
EAST = "eli.east@example.com"
ADMIN = "ada.admin@example.com"
SELECT_LIST = [
    "AccountID",
    "Region",
    "OwnerName",
    "Email",
    "Phone",
    "CreditLimit",
    "OpenedOn",
    "RiskBand",
]
ASSUMPTIONS = [
    "security: crafted expressions run on every row before the row filter hides it",
    "security: the divide-by-zero message wording and the Msg 230 line number",
    "security: random(1, 5) values come from a seeded generator; checks assert the range only",
    "OPENROWSET: the sample is the first 5 data rows of the first file read",
    "OPENROWSET: int, float, date, varchar(8000) from the sampled text",
    "OPENROWSET: a column only in a later file is absent from the inferred schema",
    "OPENROWSET: with a WITH schema, a column absent from a file reads as NULL",
    "OPENROWSET: the conversion error wording",
    "search: BM25 k1 = 1.2 and b = 0.75",
    "search: lower-case words, no stemming, no stop words",
    "search: RRF = sum of weight / (60 + rank); 60 is the original RRF paper's value",
    "search: documents with no match rank after matches, ties by id; default weights equal",
]
NOT_DOCUMENTED = [
    "OPENROWSET sample size and which files are sampled",
    "OPENROWSET behaviour for extra or missing columns across files",
    "the RRF formula, its constant and the default weights",
    "BM25 parameters",
    "the order in which a crafted expression and a row filter are evaluated",
    "the stage of hybrid search: the article shows no stage label",
]


def load_script(name: str) -> Any:
    """Load a sibling script by file path (registered in sys.modules for dataclasses)."""
    unique = f"_wsos_{name}"
    if unique in sys.modules:
        return sys.modules[unique]
    spec = importlib.util.spec_from_file_location(unique, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[unique] = module
    spec.loader.exec_module(module)
    return module


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def table(header: list[str], rows: list[list[object]]) -> list[str]:
    """Fixed-width text table."""
    cells = [[str(c) for c in r] for r in rows]
    widths = [
        max(len(h), *(len(r[i]) for r in cells)) if cells else len(h)
        for i, h in enumerate(header)
    ]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    return [fmt.format(*header).rstrip(), *(fmt.format(*r).rstrip() for r in cells)]


def load(inputs: Path) -> Ctx:
    sec = load_script("security_rules")
    opn = load_script("openrowset_rules")
    srch = load_script("search_rules")
    return {
        "sec": sec,
        "opn": opn,
        "srch": srch,
        "accounts": read_csv(inputs / "accounts.csv"),
        "regions": read_csv(inputs / "user_region.csv"),
        "sales_dir": inputs / "openrowset",
        "docs": srch.load_documents(inputs / "search_documents.jsonl"),
        "sec_fix": read_json(HERE / "fixtures" / "security_cases.json"),
        "srch_fix": read_json(HERE / "fixtures" / "search_expected.json"),
    }


# --------------------------------------------------------------------------- report


def report_security(ctx: Ctx) -> list[str]:
    sec, rows = ctx["sec"], ctx["accounts"]
    out = ["", "== 1. Row-level security, column-level security and masking (GA) =="]
    out.append("Query: SELECT " + ", ".join(SELECT_LIST) + " FROM sales.Accounts")
    for user in (NORTH, SOUTH, ADMIN):
        cols, shown = sec.select(user, rows, SELECT_LIST)
        out.append(
            f"-- {user} ({sec.USERS[user]['role']}, region '{sec.USERS[user]['region'] or 'any'}'); RiskBand shown is a seeded random(1, 5)"
        )
        out += table(cols, [[r[c] for c in cols] for r in shown])
    out.append(f"-- {EAST}: SELECT * (no SELECT grant on CardNumber)")
    try:
        sec.select(EAST, rows, "*")
    except sec.SqlError as exc:
        out.append(str(exc))
    out.append(f"-- {EAST}: SELECT CardNumber, AccountID")
    try:
        sec.select(EAST, rows, ["CardNumber", "AccountID"])
    except sec.SqlError as exc:
        out.append(str(exc))
    out.append("")
    out.append(
        "WARNING: two documented leaks. Masking and row filters do not stop them."
    )
    try:
        sec.leak_divide(NORTH, rows, "Zed Quillfeather", 31000)
    except sec.SqlError as exc:
        out.append(
            "-- 1: SELECT 1/(CreditLimit - 31000) FROM sales.Accounts WHERE OwnerName = 'Zed Quillfeather'"
        )
        out.append(
            f"   as {NORTH}: error '{exc}' although that row is in another region"
        )
        out.append(
            "   the same query with 30000 returns "
            + sec.leak_divide(NORTH, rows, "Zed Quillfeather", 30000)
            + ", so the error confirms a hidden CreditLimit of 31000"
        )
    cols, hits = sec.leak_range(NORTH, rows, 19999, 20001)
    out.append(
        "-- 2: SELECT AccountID, OwnerName, CreditLimit FROM sales.Accounts WHERE CreditLimit > 19999 AND CreditLimit < 20001"
    )
    out += ["   " + line for line in table(cols, [[r[c] for c in cols] for r in hits])]
    out.append(
        "   CreditLimit shows 0, yet the row coming back confirms it is between 19999 and 20001"
    )
    return out


def report_openrowset(ctx: Ctx) -> list[str]:
    opn, base = ctx["opn"], ctx["sales_dir"]
    out = ["", "== 2. OPENROWSET on OneLake paths (PUBLIC PREVIEW) =="]
    out.append(
        "[PREVIEW] Reading files from OneLake storage with OPENROWSET is in public preview."
    )
    inferred = opn.infer_schema(base / opn.FILES[0])
    out.append(
        f"Inferred from a sample of {opn.SAMPLE_ROWS} rows of {opn.FILES[0]} (demo assumption; Learn gives no sample size):"
    )
    out += table(["column", "inferred type"], [list(p) for p in inferred])
    for name in opn.FILES:
        try:
            _names, rows, dropped = opn.read_with_schema(base / name, inferred)
            note = (
                f"; not returned (not in the inferred schema): {', '.join(dropped)}"
                if dropped
                else ""
            )
            out.append(f"read {name} with the inferred schema: {len(rows)} rows{note}")
        except opn.ConversionError as exc:
            out.append(f"read {name} with the inferred schema: FAILS: {exc}")
    out.append("Fix: an explicit WITH schema")
    out += table(["column", "type"], [list(p) for p in opn.EXPLICIT_SCHEMA])
    for name in opn.FILES:
        _names, rows, _dropped = opn.read_with_schema(base / name, opn.EXPLICIT_SCHEMA)
        nulls = sum(1 for r in rows if r[-1] is None)
        out.append(
            f"read {name} with the WITH schema: {len(rows)} rows, promo_code NULL in {nulls}"
        )
    out.append("T-SQL that matches the fix (the first query is the inferred one):")
    out += ["  " + line for line in opn.tsql(opn.FILES[2]).splitlines()]
    out += [
        "  " + line for line in opn.tsql(opn.FILES[2], opn.EXPLICIT_SCHEMA).splitlines()
    ]
    return out


def report_search(ctx: Ctx) -> list[str]:
    s, docs = ctx["srch"], ctx["docs"]
    out = [
        "",
        "== 3. Vector, full-text and fused search (stage: not stated on the articles) ==",
    ]
    texts = {str(d["id"]): str(d["text"]) for d in docs}
    tables = {}
    for label, weights in (
        ("RRF default weights", s.WEIGHTS_DEFAULT),
        ("RRF weights [2, 1] (vector counts double)", s.WEIGHTS_VECTOR_HEAVY),
    ):
        t = s.fused_ranks(docs, weights)
        tables[label] = t
        out.append(f"-- {label}; k = {s.RRF_K}")
        out += [
            "   " + line
            for line in s.tsql(
                None if weights == s.WEIGHTS_DEFAULT else weights
            ).splitlines()
        ]
        rows = [
            [
                t[i]["fused"],
                i,
                t[i]["vector"],
                t[i]["text"],
                f"{float(t[i]['score']):.6f}",
                texts[i],
            ]
            for i in s.order(t)
        ]
        out += table(["fused", "id", "vector", "text", "rrf", "text of document"], rows)
    a, b = tables.values()
    moved = [
        (i, a[i]["fused"], b[i]["fused"]) for i in a if a[i]["fused"] != b[i]["fused"]
    ]
    out.append(
        "Documents whose position changes with weights [2, 1]: "
        + ", ".join(f"{i} {x}->{y}" for i, x, y in moved)
    )
    return out


def report_assumptions() -> list[str]:
    out = ["", "== Demo assumptions (not Fabric behaviour) =="]
    out += [f"- {a}" for a in ASSUMPTIONS]
    out += ["", "== What Microsoft Learn does not say =="]
    out += [f"- {a}" for a in NOT_DOCUMENTED]
    return out


# --------------------------------------------------------------------------- checks


def a_granular_security(ctx: Ctx) -> None:
    """Row filter, masks equal to the documented examples, Msg 230, leaks, admin."""
    sec, fix, rows = ctx["sec"], ctx["sec_fix"], ctx["accounts"]
    for ex in fix["documented_mask_examples"]:
        got = sec.apply_mask(ex["function"], ex["type"], ex["input"])
        assert got == ex["output"], (
            f"mask {ex['function']} gave {got!r}, documented {ex['output']!r}"
        )
    in_module = {c: spec[1] for c, spec in sec.MASKS.items() if spec[1]}
    assert in_module == fix["masks"], "masks differ from the fixture"
    assert fix["msg_230"] == sec.msg_230("CardNumber"), (
        "Msg 230 text differs from the fixture"
    )
    assert (fix["database"], fix["schema"], fix["table"]) == (
        sec.DATABASE,
        sec.SCHEMA,
        sec.TABLE,
    )
    setup = sec.tsql_setup()
    for needle in (
        "CREATE SECURITY POLICY",
        "ADD FILTER PREDICATE",
        "MASKED WITH",
        "GRANT SELECT",
    ):
        assert needle in setup, f"T-SQL lacks {needle}"
    low, high = fix["random_range"]
    results = {}
    for user in (NORTH, SOUTH, ADMIN):
        _cols, shown = sec.select(user, rows, SELECT_LIST)
        case = fix["cases"][user]
        assert [r["AccountID"] for r in shown] == case["visible_ids"], (
            f"rows for {user}"
        )
        for key, want in case["first_row"].items():
            assert shown[0][key] == want, f"{user} {key}: {shown[0][key]!r} != {want!r}"
        for r in shown:
            assert low <= int(r["RiskBand"]) <= high, "random() out of range"
        results[user] = shown
    assert results[NORTH][0]["AccountID"] != results[SOUTH][0]["AccountID"], (
        "analysts see different rows"
    )
    assert results[NORTH][0]["Email"] != results[SOUTH][0]["Email"], (
        "grants give different masked values"
    )
    for columns in ("*", ["CardNumber"], ["AccountID", "CardNumber"]):
        try:
            sec.select(EAST, rows, columns)
        except sec.SqlError as exc:
            assert str(exc) == fix["msg_230"], "Msg 230 text"
        else:
            raise AssertionError("column without a grant did not raise Msg 230")
    leaks = fix["leaks"]
    try:
        sec.leak_divide(NORTH, rows, leaks["divide_owner"], leaks["divide_constant"])
    except sec.SqlError as exc:
        assert str(exc) == leaks["divide_error"]
    else:
        raise AssertionError("divide-by-zero leak did not show")
    assert (
        sec.leak_divide(
            NORTH, rows, leaks["divide_owner"], leaks["divide_baseline_constant"]
        )
        == "0 row(s)"
    )
    _, hits = sec.leak_range(NORTH, rows, leaks["range_low"], leaks["range_high"])
    assert [h["AccountID"] for h in hits] == [leaks["range_hit_id"]], "range leak"
    assert hits[0]["CreditLimit"] == "0", "range leak row is masked"
    mapped = {r["UserName"]: r["Region"] for r in ctx["regions"]}
    for user in (NORTH, SOUTH, EAST):
        assert mapped[user] == sec.USERS[user]["region"], (
            "user_region.csv disagrees with the rules"
        )


def a_openrowset(ctx: Ctx) -> None:
    """Inference from a sample is wrong for the drifting files; the WITH schema fixes it."""
    opn, base = ctx["opn"], ctx["sales_dir"]
    inferred = dict(opn.infer_schema(base / opn.FILES[0]))
    assert inferred["store_code"] == "int", "sample should infer int for store_code"
    assert inferred["unit_price"] == "float" and inferred["sold_on"] == "date"
    assert "promo_code" not in inferred, "the added column is not in the first file"
    for name in opn.FILES[:2]:
        opn.read_with_schema(base / name, list(inferred.items()))
    try:
        opn.read_with_schema(base / opn.FILES[2], list(inferred.items()))
    except opn.ConversionError as exc:
        assert "store_code" in str(exc) and "N-204" in str(exc)
    else:
        raise AssertionError("the third file should fail under the inferred schema")
    _, _, dropped = opn.read_with_schema(
        base / "sales_2026_03.csv", list(inferred.items())[:5]
    )
    assert dropped, "extra columns are reported as not returned"
    total = 0
    for name in opn.FILES:
        names, rows, _ = opn.read_with_schema(base / name, opn.EXPLICIT_SCHEMA)
        assert names == [c for c, _ in opn.EXPLICIT_SCHEMA]
        total += len(rows)
    assert total == 14, total
    last = opn.read_with_schema(base / opn.FILES[2], opn.EXPLICIT_SCHEMA)[1]
    assert last[0][5] == "N-204" and last[0][6] == "SPRING10"
    first = opn.read_with_schema(base / opn.FILES[0], opn.EXPLICIT_SCHEMA)[1]
    assert first[0][6] is None, "missing column reads as NULL (demo assumption)"
    text = opn.tsql(opn.FILES[2], opn.EXPLICIT_SCHEMA)
    assert (
        "WITH (" in text
        and "store_code varchar(16)" in text
        and "HEADER_ROW = TRUE" in text
    )


def a_search(ctx: Ctx) -> None:
    """Constants agree with the fixture; fused order differs between the two weightings."""
    s, fix, docs = ctx["srch"], ctx["srch_fix"], ctx["docs"]
    assert (
        fix["bm25_k1"],
        fix["bm25_b"],
        fix["rrf_k"],
    ) == (s.BM25_K1, s.BM25_B, s.RRF_K)
    assert fix["query_vector"] == s.QUERY_VECTOR and fix["query_terms"] == s.QUERY_TERMS
    assert (
        fix["weights_default"] == s.WEIGHTS_DEFAULT
        and fix["weights_vector_heavy"] == s.WEIGHTS_VECTOR_HEAVY
    )
    assert len(docs) == 10
    a = s.fused_ranks(docs, s.WEIGHTS_DEFAULT)
    b = s.fused_ranks(docs, s.WEIGHTS_VECTOR_HEAVY)
    assert s.order(a) == fix["order_default"], s.order(a)
    assert s.order(b) == fix["order_vector_heavy"], s.order(b)
    for doc_id, (before, after) in fix["moved"].items():
        assert (a[doc_id]["fused"], b[doc_id]["fused"]) == (before, after), doc_id
    assert any(a[i]["fused"] != b[i]["fused"] for i in a), (
        "no document changes position"
    )
    assert any(a[i]["vector"] != a[i]["text"] for i in a), "the two single ranks differ"


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "analytics-warehouse-granular-security": a_granular_security,
    "analytics-warehouse-openrowset-onelake": a_openrowset,
    "dm-cosmosdb-search-vector-fulltext-hybrid": a_search,
}


def main(argv: list[str] | None = None) -> int:
    """Run the report and every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(
        description="Local simulation checks (analytics 09)."
    )
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    missing = [n for n in NEEDED if not (args.inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {args.inputs}: {', '.join(missing)}. Run generate_sample_inputs.py first.\n"
        )
        return 2
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)")
    ctx = load(args.inputs)
    failures = 0
    try:
        for block in (
            report_security(ctx),
            report_openrowset(ctx),
            report_search(ctx),
            report_assumptions(),
        ):
            print("\n".join(block))
    except Exception as exc:
        failures += 1
        print(f"FAIL  report: {exc!r}")
    print("")
    if set(CHECKS) | set(PORTAL_ONLY) != set(ROW_IDS) or set(CHECKS) & set(PORTAL_ONLY):
        print("FAIL  row bookkeeping: CHECKS and PORTAL_ONLY must partition ROW_IDS")
        failures += 1
    for row_id in ROW_IDS:
        if row_id in PORTAL_ONLY:
            print(f"PORTAL {row_id} (portal-only; not simulated)")
            continue
        try:
            CHECKS[row_id](ctx)
            print(f"PASS  {row_id}")
        except (AssertionError, KeyError, ValueError) as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc!r}")
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        absent = [r for r in ROW_IDS if r not in text]
        if absent:
            failures += 1
            print(f"FAIL  README is missing row ids: {', '.join(absent)}")
        else:
            print(f"PASS  README mentions all {len(ROW_IDS)} row ids")
    else:
        failures += 1
        print(f"FAIL  README not found: {README}")
    simulated = len(ROW_IDS) - len(PORTAL_ONLY)
    print(
        f"{simulated}/{simulated} simulated rows checked, {len(PORTAL_ONLY)} portal-only rows, {failures} failure(s)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
