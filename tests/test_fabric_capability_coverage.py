"""Contract tests for the Fabric capability coverage matrix.

The matrix (``docs/validation/fabric-capability-coverage.yaml``) and its
companions (audit and ownership maps) are validated by pure functions that
return lists of problem strings. Tests apply them to the real files and to
small in-memory matrices so both the happy and the error paths are exercised.
No network access: URLs are only string-checked.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "docs" / "validation"
MATRIX = VALIDATION / "fabric-capability-coverage.yaml"
AUDIT = VALIDATION / "fabric-capability-audit.md"
OWNERSHIP = VALIDATION / "fabric-capability-ownership.md"
DEMOS = ROOT / "scripts" / "demos" / "fabric-capability-refresh"
WALKTHROUGHS = "docs/tutorials/capability-refresh"

BUNDLES = ("data-movement", "analytics", "intelligence", "operations")
SITE_BASE = "https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/"

# Hosts observed in official_url across the matrix (learn, aka.ms short links,
# the Microsoft marketing site, and GitHub pages).
OFFICIAL_HOSTS = frozenset(
    {
        "learn.microsoft.com",
        "roadmap.fabric.microsoft.com",
        "aka.ms",
        "www.microsoft.com",
        "github.com",
    }
)
# Execution evidence values observed in the matrix. Anything claiming a cloud
# execution must add a value here together with an evidence reference field.
ALLOWED_EVIDENCE = frozenset({"not-executed-in-fabric"})
# Availability stages that must never be advertised as runnable.
ISOLATED_AVAILABILITY = frozenset({"private-preview", "roadmap", "unconfirmed"})

REQUIRED_KEYS = (
    "id",
    "title",
    "workload",
    "availability",
    "verified_on",
    "official_url",
    "official_section",
    "restrictions",
    "source_pages",
    "published_urls",
    "gap",
    "action",
    "owner_item",
    "demo_group",
    "use_case",
    "walkthrough",
    "execution_evidence",
)
LIST_KEYS = ("source_pages", "published_urls", "owner_item")
# Keys that may be None (explicitly) because the convention allows it.
NULLABLE_KEYS = ("demo_group", "walkthrough")
NONBLANK_STRING_KEYS = (
    "id",
    "title",
    "workload",
    "availability",
    "verified_on",
    "official_url",
    "official_section",
    "restrictions",
    "gap",
    "action",
    "use_case",
    "execution_evidence",
)

PATH_LINE = re.compile(
    r"\b((?:docs|scripts|tests|notebooks|infra)/[\w./-]+\.\w+):(\d+)"
)
MD_ANCHOR = re.compile(r"\b(docs/[\w./-]+\.md)#([\w-]+)")


# --------------------------------------------------------------------------
# Pure helpers
# --------------------------------------------------------------------------


def load_matrix(path: Path = MATRIX) -> dict[str, Any]:
    """Load the matrix document, failing clearly when missing or unparseable."""
    assert path.is_file(), f"matrix missing: {path}"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        pytest.fail(f"matrix unparseable: {exc}")
    assert isinstance(data, dict), "matrix did not parse to a mapping"
    return data


def heading_slug(heading: str) -> str:
    """python-markdown toc slug: strip, lowercase, drop punctuation, hyphenate."""
    text = re.sub(r"[`*]", "", heading).strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text).strip("-")


def heading_slugs(md: Path) -> set[str]:
    """All heading slugs (with python-markdown's ``_N`` duplicate suffixes)."""
    seen: dict[str, int] = {}
    slugs: set[str] = set()
    in_fence = False
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        match = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if in_fence or not match:
            continue
        slug = heading_slug(match.group(1))
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        slugs.add(slug if count == 0 else f"{slug}_{count}")
    return slugs


def _rid(row: dict[str, Any], index: int) -> str:
    return str(row.get("id") or f"<row #{index}>")


def _blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _iso(value: Any) -> dt.date | None:
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Validators: each returns a list of human-readable problems
# --------------------------------------------------------------------------


def validate_document(data: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    meta = data.get("metadata")
    if not isinstance(meta, dict):
        return ["metadata missing or not a mapping"]
    if not meta.get("schema_version"):
        problems.append("metadata.schema_version missing")
    for key in ("cutoff", "enums", "walkthrough_convention", "source_universe"):
        if not meta.get(key):
            problems.append(f"metadata.{key} missing or empty")
    rows = data.get("capabilities")
    if not isinstance(rows, list) or not rows:
        problems.append("capabilities missing or empty")
    return problems


def validate_keys(rows: list[dict[str, Any]]) -> list[str]:
    problems: list[str] = []
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        for key in REQUIRED_KEYS:
            if key not in row:
                problems.append(f"{rid}: missing key '{key}'")
                continue
            value = row[key]
            if key in LIST_KEYS:
                if not isinstance(value, list):
                    problems.append(
                        f"{rid}: '{key}' must be a list, got {type(value).__name__}"
                    )
            elif key in NULLABLE_KEYS:
                if value is not None and _blank(value):
                    problems.append(f"{rid}: '{key}' is blank (use null)")
            elif key in NONBLANK_STRING_KEYS and (
                _blank(value) or not isinstance(value, str)
            ):
                problems.append(f"{rid}: '{key}' blank or not a string ({value!r})")
    return problems


def validate_duplicate_ids(rows: list[dict[str, Any]]) -> list[str]:
    seen: dict[str, int] = {}
    for row in rows:
        rid = str(row.get("id"))
        seen[rid] = seen.get(rid, 0) + 1
    return [f"{rid}: duplicate id ({n} rows)" for rid, n in seen.items() if n > 1]


def validate_enums(rows: list[dict[str, Any]], enums: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        for key in ("availability", "action", "gap"):
            allowed = set(enums.get(key, {}))
            if row.get(key) not in allowed:
                problems.append(
                    f"{rid}: {key}={row.get(key)!r} not in metadata.enums.{key} {sorted(allowed)}"
                )
    return problems


def validate_policy(rows: list[dict[str, Any]]) -> list[str]:
    """Availability/action consistency and isolation of non-runnable rows."""
    problems: list[str] = []
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        avail, action = row.get("availability"), row.get("action")
        reason = row.get("action_reason")
        if avail == "unconfirmed" and action != "blocked":
            problems.append(
                f"{rid}: unconfirmed availability requires action 'blocked', got {action!r}"
            )
        if action == "blocked" and _blank(reason):
            problems.append(f"{rid}: blocked row needs a non-empty action_reason")
        if action == "retain" and not PATH_LINE.search(str(reason or "")):
            problems.append(f"{rid}: retain row action_reason must cite path:line")
        if avail in ("private-preview", "roadmap") and action != "roadmap":
            problems.append(
                f"{rid}: {avail} row must have action 'roadmap', got {action!r}"
            )
        if avail in ISOLATED_AVAILABILITY and row.get("demo_group") is not None:
            problems.append(
                f"{rid}: {avail} row must not have a runnable demo_group ({row.get('demo_group')!r})"
            )
        if action in ("roadmap", "blocked") and row.get("demo_group") is not None:
            problems.append(f"{rid}: action {action} row must not have a demo_group")
    return problems


def validate_official_urls(rows: list[dict[str, Any]]) -> list[str]:
    problems: list[str] = []
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        url = str(row.get("official_url") or "")
        match = re.match(r"^https://([^/\s]+)(/\S*)?$", url)
        if not match:
            problems.append(f"{rid}: official_url not an https URL ({url!r})")
        elif match.group(1) not in OFFICIAL_HOSTS:
            problems.append(
                f"{rid}: official_url host {match.group(1)!r} not an allowed official host"
            )
    return problems


def validate_dates(rows: list[dict[str, Any]], cutoff: Any) -> list[str]:
    problems: list[str] = []
    cut = _iso(cutoff)
    if cut is None:
        return [f"metadata.cutoff is not an ISO date ({cutoff!r})"]
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        day = _iso(row.get("verified_on"))
        if day is None or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", str(row.get("verified_on"))
        ):
            problems.append(
                f"{rid}: verified_on not an ISO date ({row.get('verified_on')!r})"
            )
        elif day > cut:
            problems.append(f"{rid}: verified_on {day} is later than cutoff {cut}")
    return problems


def validate_paths(rows: list[dict[str, Any]], root: Path = ROOT) -> list[str]:
    """Repo paths in source_pages/use_case/walkthrough, path:line refs, anchors."""
    problems: list[str] = []
    slug_cache: dict[Path, set[str]] = {}

    def check_file(rid: str, field: str, rel: str) -> Path | None:
        target = root / rel
        if not target.is_file():
            problems.append(f"{rid}: {field} path does not exist: {rel}")
            return None
        return target

    def check_anchor(rid: str, field: str, rel: str, anchor: str) -> None:
        target = check_file(rid, field, rel)
        if target is None or target.suffix != ".md":
            return
        slugs = slug_cache.setdefault(target, heading_slugs(target))
        if anchor not in slugs:
            problems.append(f"{rid}: {field} anchor #{anchor} not a heading in {rel}")

    for i, row in enumerate(rows):
        rid = _rid(row, i)
        for page in row.get("source_pages") or []:
            rel, _, anchor = str(page).partition("#")
            if anchor:
                check_anchor(rid, "source_pages", rel, anchor)
            else:
                check_file(rid, "source_pages", rel)
        for field in ("use_case", "walkthrough"):
            value = row.get(field)
            # use_case may be a "new: <note>" marker rather than a path.
            if not value or (field == "use_case" and str(value).startswith("new:")):
                continue
            rel, _, anchor = str(value).partition("#")
            if anchor:
                check_anchor(rid, field, rel, anchor)
            else:
                check_file(rid, field, rel)
        for field in ("gap_detail", "action_reason"):
            text = str(row.get(field) or "")
            for rel, line in PATH_LINE.findall(text):
                target = root / rel
                if not target.is_file():
                    problems.append(f"{rid}: {field} cites missing file {rel}:{line}")
                    continue
                count = len(
                    target.read_text(encoding="utf-8", errors="replace").splitlines()
                )
                if int(line) > count:
                    problems.append(
                        f"{rid}: {field} cites {rel}:{line} beyond end of file ({count} lines)"
                    )
            for rel, anchor in MD_ANCHOR.findall(text):
                check_anchor(rid, field, rel, anchor)
    return problems


def validate_demo_groups(
    rows: list[dict[str, Any]], root: Path = ROOT, demos: Path = DEMOS
) -> list[str]:
    problems: list[str] = []
    convention = re.compile(
        rf"^{re.escape(WALKTHROUGHS)}/({'|'.join(BUNDLES)})/(\d{{2}})-([a-z0-9-]+)/README\.md$"
    )
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        group, walk = row.get("demo_group"), row.get("walkthrough")
        if group is None:
            if _blank(row.get("action_reason")):
                problems.append(
                    f"{rid}: null demo_group needs a reason in action_reason"
                )
            continue
        bundles = [b for b in BUNDLES if (demos / b / str(group)).is_dir()]
        if not bundles:
            problems.append(
                f"{rid}: demo_group {group!r} has no directory under <demos>/<bundle>/"
            )
        if not walk:
            problems.append(f"{rid}: demo_group {group!r} set but walkthrough is null")
            continue
        match = convention.match(str(walk))
        if not match:
            problems.append(
                f"{rid}: walkthrough {walk!r} does not match the walkthrough_convention"
            )
            continue
        if match.group(3) != group:
            problems.append(
                f"{rid}: walkthrough slug {match.group(3)!r} != demo_group {group!r}"
            )
        if bundles and match.group(1) not in bundles:
            problems.append(
                f"{rid}: walkthrough bundle {match.group(1)!r} != demo bundle(s) {bundles}"
            )
    return problems


def validate_walkthrough_without_group(rows: list[dict[str, Any]]) -> list[str]:
    """A walkthrough on a null-demo_group row must be an existing tutorial path."""
    return [
        f"{_rid(r, i)}: walkthrough {r['walkthrough']!r} set without a demo_group "
        "but is not a docs/tutorials path"
        for i, r in enumerate(rows)
        if r.get("demo_group") is None
        and r.get("walkthrough")
        and not str(r["walkthrough"]).startswith("docs/tutorials/")
    ]


def validate_evidence(rows: list[dict[str, Any]]) -> list[str]:
    problems: list[str] = []
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        value = row.get("execution_evidence")
        if value not in ALLOWED_EVIDENCE:
            problems.append(
                f"{rid}: execution_evidence {value!r} not in {sorted(ALLOWED_EVIDENCE)}"
            )
    return problems


def validate_published_urls(rows: list[dict[str, Any]]) -> list[str]:
    problems: list[str] = []
    for i, row in enumerate(rows):
        rid = _rid(row, i)
        for url in row.get("published_urls") or []:
            if not str(url).startswith(SITE_BASE):
                problems.append(f"{rid}: published_url {url!r} not under {SITE_BASE}")
    return problems


def validate_ownership_mentions(
    rows: list[dict[str, Any]], ownership_text: str
) -> list[str]:
    groups = sorted({r["demo_group"] for r in rows if r.get("demo_group")})
    return [
        f"demo_group {g!r} not mentioned in ownership map"
        for g in groups
        if g not in ownership_text
    ]


COUNT_FIELDS = (
    ("by_availability", "availability"),
    ("by_action", "action"),
    ("by_gap", "gap"),
    ("by_workload", "workload"),
    ("by_authoring_disposition", "authoring_disposition"),
)


def validate_counts(data: dict[str, Any]) -> list[str]:
    """Compare metadata.counts and the demo group row counts with a recount.

    Keys that cannot be derived from the rows (``lane_inputs``, ``added_by_*``
    and the like) are provenance and are not checked.
    """
    meta = data.get("metadata") or {}
    rows = data.get("capabilities") or []
    counts = meta.get("counts") or {}
    problems: list[str] = []
    if counts.get("rows") != len(rows):
        problems.append(
            f"counts.rows is {counts.get('rows')!r}, recount is {len(rows)}"
        )
    for key, field in COUNT_FIELDS:
        recount: dict[str, int] = {}
        for row in rows:
            recount[str(row.get(field))] = recount.get(str(row.get(field)), 0) + 1
        if counts.get(key) != dict(sorted(recount.items())):
            problems.append(
                f"counts.{key} is {counts.get(key)!r}, recount is {dict(sorted(recount.items()))!r}"
            )
    per_group: dict[str, int] = {}
    for row in rows:
        if row.get("demo_group"):
            per_group[row["demo_group"]] = per_group.get(row["demo_group"], 0) + 1
    listed = {e.get("slug"): e.get("row_count") for e in meta.get("demo_groups") or []}
    for slug, n in sorted(per_group.items()):
        if slug not in listed:
            problems.append(
                f"demo group {slug!r} has {n} row(s) but is not in metadata.demo_groups"
            )
        elif listed[slug] != n:
            problems.append(
                f"demo group {slug!r} row_count is {listed[slug]!r}, recount is {n}"
            )
    for slug in sorted(set(listed) - set(per_group)):
        problems.append(f"metadata.demo_groups lists {slug!r} but no row uses it")
    return problems


# --------------------------------------------------------------------------
# Tests against the real matrix
# --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def data() -> dict[str, Any]:
    return load_matrix()


@pytest.fixture(scope="module")
def rows(data: dict[str, Any]) -> list[dict[str, Any]]:
    problems = validate_document(data)
    assert not problems, problems
    return data["capabilities"]


def _assert_clean(problems: list[str]) -> None:
    assert not problems, f"{len(problems)} violation(s):\n" + "\n".join(problems)


def test_matrix_is_parseable_with_schema(data: dict[str, Any]) -> None:
    _assert_clean(validate_document(data))


def test_rows_have_required_keys(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_keys(rows))


def test_ids_are_unique(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_duplicate_ids(rows))


def test_enum_values(data: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_enums(rows, data["metadata"]["enums"]))


def test_availability_action_policy(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_policy(rows))


def test_official_urls(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_official_urls(rows))


def test_verified_on_dates(data: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_dates(rows, data["metadata"]["cutoff"]))


def test_referenced_paths_and_anchors_exist(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_paths(rows))


def test_demo_groups_and_walkthroughs(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_demo_groups(rows))
    _assert_clean(validate_walkthrough_without_group(rows))


def test_execution_evidence_is_not_a_cloud_claim(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_evidence(rows))


def test_published_urls_use_site_base(rows: list[dict[str, Any]]) -> None:
    _assert_clean(validate_published_urls(rows))


def test_companion_documents_exist_and_are_non_empty() -> None:
    for path in (AUDIT, OWNERSHIP):
        assert path.is_file(), f"missing companion: {path.relative_to(ROOT)}"
        assert path.read_text(encoding="utf-8").strip(), (
            f"empty companion: {path.relative_to(ROOT)}"
        )


def test_counts_equal_a_recount(data: dict[str, Any]) -> None:
    _assert_clean(validate_counts(data))


def test_ownership_mentions_every_demo_group(rows: list[dict[str, Any]]) -> None:
    _assert_clean(
        validate_ownership_mentions(rows, OWNERSHIP.read_text(encoding="utf-8"))
    )


# --------------------------------------------------------------------------
# Negative tests: validators must detect seeded defects
# --------------------------------------------------------------------------

ENUMS: dict[str, Any] = {
    "availability": {"ga": "", "public-preview": "", "unconfirmed": "", "roadmap": ""},
    "action": {"update": "", "add": "", "retain": "", "roadmap": "", "blocked": ""},
    "gap": {"none": "", "missing": ""},
}


def good_row(rid: str = "r1") -> dict[str, Any]:
    return {
        "id": rid,
        "title": "T",
        "workload": "W",
        "availability": "ga",
        "verified_on": "2026-12-04",
        "official_url": "https://learn.microsoft.com/fabric/x",
        "official_section": "S",
        "restrictions": "none",
        "source_pages": ["docs/validation/fabric-capability-audit.md"],
        "published_urls": [SITE_BASE + "x/"],
        "gap": "none",
        "action": "update",
        "owner_item": [2],
        "demo_group": None,
        "use_case": "new: note",
        "walkthrough": None,
        "action_reason": "no demo applicable",
        "execution_evidence": "not-executed-in-fabric",
    }


def test_good_row_passes_every_validator() -> None:
    row = [good_row()]
    assert validate_keys(row) == []
    assert validate_duplicate_ids(row) == []
    assert validate_enums(row, ENUMS) == []
    assert validate_policy(row) == []
    assert validate_official_urls(row) == []
    assert validate_dates(row, "2026-12-04") == []
    assert validate_paths(row) == []
    assert validate_demo_groups(row) == []
    assert validate_evidence(row) == []
    assert validate_published_urls(row) == []


def test_negative_missing_key_and_blank_value() -> None:
    row = good_row("bad")
    del row["official_url"]
    row["title"] = "  "
    row["source_pages"] = None
    problems = validate_keys([row])
    assert any("bad: missing key 'official_url'" in p for p in problems)
    assert any("bad: 'title' blank" in p for p in problems)
    assert any("bad: 'source_pages' must be a list" in p for p in problems)


def test_negative_document_level() -> None:
    assert validate_document({}) == ["metadata missing or not a mapping"]
    problems = validate_document(
        {"metadata": {"cutoff": "2026-12-04"}, "capabilities": []}
    )
    assert any("schema_version" in p for p in problems)
    assert any("capabilities missing or empty" in p for p in problems)


def test_negative_duplicate_ids() -> None:
    problems = validate_duplicate_ids([good_row("dup"), good_row("dup")])
    assert any("dup: duplicate id" in p for p in problems)


def test_negative_bad_enum() -> None:
    row = good_row("e1")
    row["availability"] = "beta"
    row["action"] = "nope"
    problems = validate_enums([row], ENUMS)
    assert len(problems) == 2
    assert all(p.startswith("e1:") for p in problems)


def test_negative_policy_rules() -> None:
    unconfirmed = good_row("u1")
    unconfirmed["availability"] = "unconfirmed"
    blocked = good_row("b1")
    blocked.update(action="blocked", availability="unconfirmed", action_reason=" ")
    retain = good_row("t1")
    retain.update(action="retain", action_reason="looks fine")
    roadmap = good_row("p1")
    roadmap.update(availability="roadmap", action="update", demo_group="some-demo")
    problems = "\n".join(validate_policy([unconfirmed, blocked, retain, roadmap]))
    assert "u1: unconfirmed availability requires action 'blocked'" in problems
    assert "b1: blocked row needs a non-empty action_reason" in problems
    assert "t1: retain row action_reason must cite path:line" in problems
    assert "p1: roadmap row must have action 'roadmap'" in problems
    assert "p1: roadmap row must not have a runnable demo_group" in problems


def test_negative_official_url_and_dates() -> None:
    http = good_row("h1")
    http["official_url"] = "http://learn.microsoft.com/x"
    host = good_row("h2")
    host["official_url"] = "https://example.com/x"
    problems = "\n".join(validate_official_urls([http, host]))
    assert "h1: official_url not an https URL" in problems
    assert "h2: official_url host 'example.com'" in problems
    late = good_row("d1")
    late["verified_on"] = "2027-01-01"
    junk = good_row("d2")
    junk["verified_on"] = "yesterday"
    problems = "\n".join(validate_dates([late, junk], "2026-12-04"))
    assert "d1: verified_on 2027-01-01 is later than cutoff" in problems
    assert "d2: verified_on not an ISO date" in problems


def test_negative_missing_path_and_anchor(tmp_path: Path) -> None:
    page = tmp_path / "docs" / "p.md"
    page.parent.mkdir(parents=True)
    page.write_text("# Title\n\n## Copy Job: Setup (v2)\n\ntext\n", encoding="utf-8")
    row = good_row("pth")
    row["source_pages"] = [
        "docs/p.md#copy-job-setup-v2",
        "docs/p.md#nope",
        "docs/gone.md",
    ]
    row["gap_detail"] = "see docs/p.md:999 and docs/missing.md:3"
    problems = "\n".join(validate_paths([row], root=tmp_path))
    assert "docs/gone.md" in problems
    assert "anchor #nope" in problems
    assert "docs/p.md:999 beyond end of file" in problems
    assert "docs/missing.md:3" in problems
    assert "anchor #copy-job-setup-v2" not in problems


def test_negative_demo_group_rules(tmp_path: Path) -> None:
    demos = tmp_path / "demos"
    (demos / "analytics" / "grp").mkdir(parents=True)
    ok = good_row("ok")
    ok.update(
        demo_group="grp", walkthrough=f"{WALKTHROUGHS}/analytics/01-grp/README.md"
    )
    ghost = good_row("ghost")
    ghost.update(
        demo_group="ghost-grp",
        walkthrough=f"{WALKTHROUGHS}/analytics/02-ghost-grp/README.md",
    )
    badwalk = good_row("badwalk")
    badwalk.update(demo_group="grp", walkthrough="docs/elsewhere/README.md")
    wrongbundle = good_row("wrongbundle")
    wrongbundle.update(
        demo_group="grp", walkthrough=f"{WALKTHROUGHS}/operations/01-grp/README.md"
    )
    noreason = good_row("noreason")
    noreason["action_reason"] = ""
    problems = "\n".join(
        validate_demo_groups(
            [ok, ghost, badwalk, wrongbundle, noreason], root=tmp_path, demos=demos
        )
    )
    assert "ok:" not in problems
    assert "ghost: demo_group 'ghost-grp' has no directory" in problems
    assert "badwalk: walkthrough 'docs/elsewhere/README.md' does not match" in problems
    assert "wrongbundle: walkthrough bundle 'operations'" in problems
    assert "noreason: null demo_group needs a reason" in problems


def test_negative_evidence_and_published_urls() -> None:
    row = good_row("ev")
    row["execution_evidence"] = "executed-in-fabric"
    row["published_urls"] = ["https://example.com/page/"]
    assert "ev: execution_evidence 'executed-in-fabric'" in "\n".join(
        validate_evidence([row])
    )
    assert "ev: published_url 'https://example.com/page/'" in "\n".join(
        validate_published_urls([row])
    )


def test_negative_ownership_mentions() -> None:
    row = good_row("o1")
    row["demo_group"] = "unlisted-group"
    assert validate_ownership_mentions([row], "other text") == [
        "demo_group 'unlisted-group' not mentioned in ownership map"
    ]


def test_negative_counts() -> None:
    first = dict(
        good_row("c1"), demo_group="grp", authoring_disposition="authored-demo-bundle"
    )
    doc = {
        "metadata": {
            "counts": {
                "rows": 1,
                "by_availability": {first["availability"]: 1},
                "by_action": {first["action"]: 1},
                "by_gap": {first["gap"]: 1},
                "by_workload": {first["workload"]: 1},
                "by_authoring_disposition": {first["authoring_disposition"]: 1},
            },
            "demo_groups": [{"slug": "grp", "row_count": 1}],
        },
        "capabilities": [first],
    }
    assert validate_counts(doc) == []
    doc["capabilities"].append(
        dict(good_row("c2"), demo_group="grp", gap="none-at-all")
    )
    problems = "\n".join(validate_counts(doc))
    assert "counts.rows is 1, recount is 2" in problems
    assert "counts.by_gap is" in problems
    assert "demo group 'grp' row_count is 1, recount is 2" in problems
    doc["metadata"]["demo_groups"] = [{"slug": "other", "row_count": 0}]
    problems = "\n".join(validate_counts(doc))
    assert (
        "demo group 'grp' has 2 row(s) but is not in metadata.demo_groups" in problems
    )
    assert "metadata.demo_groups lists 'other' but no row uses it" in problems


def test_heading_slug_rule() -> None:
    assert heading_slug("Copy job: CDC & Watermark (v2)") == "copy-job-cdc-watermark-v2"
    assert heading_slug("`Code` Heading_Name") == "code-heading_name"
