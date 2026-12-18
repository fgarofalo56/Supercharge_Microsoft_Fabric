"""Guard: real banks, airlines, airports, slot makers, parks and tribal health units stay out.

Five demos put invented numbers against organizations. The generators, notebooks, docs and
Demo Hub now use invented names; this test fails, with file and line, when a real one returns.

Tier 1: distinctive real names, scanned across tracked text files.
Tier 2: common words and codes ("Zion", "DL", "SAN"), checked only against the constants the
generators and the three notebook maps define. Everything is read with ``ast``, so the test
needs no numpy, pandas or faker and never executes a notebook.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]

SCAN_DIRS = (
    "data_generation",
    "notebooks",
    "scripts/demo_deploy",
    "demo-hub/src",
    "docs",
    "validation",
)

# Path (or prefix ending in "/") -> reason. Only the PRP's "Out of scope" files.
ALLOWED: dict[str, str] = {
    "data_generation/open_data/": "downloads and parses real published federal data",
    "validation/unit_tests/federal/test_open_data_schemas.py": (
        "tests the real open-data schemas"
    ),
    "docs/features/data-agents.md": (
        "line 882 asks about seismic events near a real place; no metric is attached"
    ),
}

# (path, term) -> reason. One name in one file, where the file as a whole is scanned.
ALLOWED_TERMS: dict[tuple[str, str], str] = {
    ("validation/report_titles/veteran-access-explorer.md", "Kayenta"): (
        "Kayenta VA Clinic is a real site from the public VA facilities list; the VA"
        " access demo keeps real facility names and labels every metric synthetic"
    ),
}

# Files waiting for a re-measure or a fix. Empty since the 2026-12-16 redeploy.
PENDING: tuple[str, ...] = ()

# --- Tier 1: distinctive names (case-sensitive, word boundaries) -----------------------
TIER1_TERMS: tuple[str, ...] = (
    # Lenders
    "JPMorgan",
    "Bank of America",
    "Wells Fargo",
    "U.S. Bank",
    "PNC",
    "Truist",
    "Citizens Bank",
    "Regions Bank",
    "Fifth Third",
    "KeyBank",
    "Huntington National",
    "TD Bank",
    "Flagstar",
    "Comerica",
    "First National Bank of Omaha",
    "Live Oak Banking",
    "Newtek",
    "Harvest Small Business",
    "Byline Bank",
    "ReadyCap",
    # Airlines
    "American Airlines",
    "Delta Air Lines",
    "United Airlines",
    "Southwest Airlines",
    "JetBlue",
    "Alaska Airlines",
    "Spirit Airlines",
    "Frontier Airlines",
    "Hawaiian Airlines",
    "Allegiant",
    "Sun Country",
    "Breeze Airways",
    "Horizon Air",
    "PSA Airlines",
    "SkyWest",
    "Republic Airways",
    "Endeavor Air",
    "Envoy Air",
    "Mesa Airlines",
    "Compass Airlines",
    # Airports
    "Hartsfield",
    "O'Hare",
    "Dallas/Fort Worth",
    "John F. Kennedy",
    "Seattle-Tacoma",
    "Harry Reid",
    "Phoenix Sky Harbor",
    "George Bush Intercontinental",
    "Charlotte Douglas",
    "Newark Liberty",
    "Minneapolis-Saint Paul",
    "Detroit Metropolitan",
    "Boston Logan",
    "LaGuardia",
    "Fort Lauderdale-Hollywood",
    "Baltimore/Washington",
    "Ronald Reagan Washington",
    "Austin-Bergstrom",
    "Salt Lake City Intl",
    "St. Louis Lambert",
    "Denver Intl",
    "Los Angeles Intl",
    "San Francisco Intl",
    "Orlando Intl",
    "Miami Intl",
    "Philadelphia Intl",
    "San Diego Intl",
    "Tampa Intl",
    "Portland Intl",
    "Nashville Intl",
    # Slot makers
    "Aristocrat",
    "Scientific Games",
    "Konami",
    "International Game Technology",
    # Tribes and tribal health units
    "Navajo Nation",
    "Cherokee Nation",
    "Choctaw Nation",
    "Muscogee",
    "Oglala",
    "Rosebud Sioux",
    "Standing Rock",
    "Chippewa",
    "Ojibwe",
    "Pueblo of Zuni",
    "Pueblo of Laguna",
    "Blackfeet",
    "Northern Cheyenne",
    "Tohono",
    "Gila River",
    "Salt River",
    "Seminole Tribe",
    "Chickasaw",
    "Poarch",
    "Ho-Chunk",
    "Menominee",
    "Oneida Nation",
    "Yakama",
    "Colville",
    "Warm Springs",
    "Hoopa",
    "Tule River",
    "Lummi",
    "Shiprock",
    "Chinle",
    "Crownpoint",
    "Kayenta",
    "Claremore",
    "Lawton Indian",
    "Hu Hu Kam",
    "Sells Indian",
    "Sells Service Unit",
    "Pine Ridge",
    "Rosebud Hospital",
    "Red Lake",
    "Navajo Area Office",
    "Phoenix Area Office",
    "Tucson Area Office",
    "Albuquerque Area Office",
    "Oklahoma City Area Office",
    "Great Plains Area Office",
    "Billings Area Office",
    "Bemidji Area Office",
    "Nashville Area Office",
    "Portland Area Office",
    # Parks
    "Yellowstone",
    "Grand Canyon",
    "Great Smoky",
)

# --- Tier 2: common words and codes, checked only against constants --------------------
TIER2_WORDS: tuple[str, ...] = (
    "Zion",
    "Acadia",
    "Glacier",
    "Olympic",
    "Arches",
    "Everglades",
    "Phoenix",
    "Tucson",
    "Albuquerque",
    "Oklahoma",
    "Bemidji",
    "Billings",
    "Nashville",
    "Portland",
    "Great Plains",
    "Navajo",
    "Cherokee",
    "Choctaw",
    "Creek",
    "Sioux",
    "Apache",
    "Zuni",
    "Laguna",
    "Pueblo",
    "Crow",
    "Cheyenne",
    "Pima",
    "Maricopa",
    "Seminole",
    "Oneida",
    "Gallup",
    "Lawton",
    "Sells",
    "Rosebud",
    "Ada",
    "IGT",
    "Everi",
    "WMS",
    "ARN",
    "KNM",
    "SGS",
    "EVR",
    "Indian",
)
OLD_CARRIER_CODES = frozenset(
    {"AA", "DL", "UA", "WN", "B6", "AS", "NK", "F9", "HA", "G4"}
    | {"SY", "MX", "QX", "OH", "OO", "YX", "9E", "MQ", "YV", "CP"}
)
OLD_AIRPORT_CODES = frozenset(
    {"ATL", "ORD", "DFW", "DEN", "LAX", "JFK", "SFO", "SEA", "MCO", "MIA"}
    | {"LAS", "PHX", "IAH", "CLT", "EWR", "MSP", "DTW", "BOS", "PHL", "LGA"}
    | {"FLL", "BWI", "DCA", "SAN", "TPA", "PDX", "SLC", "STL", "BNA", "AUS"}
)
OLD_FACILITY_ID_PREFIXES = (
    "IHS-ABD",
    "IHS-ABQ",
    "IHS-BIL",
    "IHS-BMJ",
    "IHS-NAV",
    "IHS-NSH",
    "IHS-OKC",
    "IHS-PHX",
    "IHS-POR",
    "IHS-TUC",
)
OLD_STATION_CODES = frozenset(
    {"KJFK", "KLAX", "KORD", "KATL", "KDFW", "KDEN", "KPHX", "KSEA", "KMIA"}
    | {"KBOS", "KLAS", "KMSP", "KIAH", "KSLC", "KPIT", "KDTW", "KSTL", "KMCO"}
)
OLD_CODES = OLD_CARRIER_CODES | OLD_AIRPORT_CODES | OLD_STATION_CODES

GEN = "data_generation/generators/"
FILES = {
    "lenders": GEN + "federal/sba_generator.py",
    "dot": GEN + "federal/dot_faa_generator.py",
    "tribal": GEN + "federal/tribal_healthcare_generator.py",
    "slots": GEN + "slot_machine_generator.py",
    "parks": GEN + "dataset_builders.py",
    "iot": GEN + "streaming/iot_device_simulator.py",
    "carrier_map": "notebooks/silver/08_silver_dot_faa.py",
    "area_map": "notebooks/silver/07_silver_tribal_health.py",
    "park_info": "notebooks/silver/16_silver_doi.py",
    "noaa": GEN + "federal/noaa_generator.py",
    "station_map": "notebooks/silver/14_silver_noaa.py",
}


# --- scanning -------------------------------------------------------------------------
def _combined(terms: tuple[str, ...]) -> re.Pattern[str]:
    """One alternation (longest first), so a scan is a single pass over each line."""
    body = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return re.compile(r"(?<![A-Za-z0-9])(?:" + body + r")(?![A-Za-z0-9])")


TIER1_RE = _combined(TIER1_TERMS)
TIER2_RE = _combined(TIER2_WORDS)


def scan_text(text: str, pattern: re.Pattern[str] = TIER1_RE) -> list[tuple[int, str]]:
    """Return (line number, matched term) for every listed name found."""
    found: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        found.extend((number, m.group(0)) for m in pattern.finditer(line))
    return found


def _is_allowed(rel: str) -> bool:
    return any(
        rel.startswith(key) if key.endswith("/") else rel == key for key in ALLOWED
    )


def scanned_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", *SCAN_DIRS],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    )
    rels = [p for p in result.stdout.decode("utf-8").split("\0") if p]
    return [REPO_ROOT / r for r in rels if (REPO_ROOT / r).is_file()]


def read_text(path: Path) -> str | None:
    data = path.read_bytes()
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


# --- constants via ast ----------------------------------------------------------------
def _assignment_value(rel: str, name: str) -> Any:
    """Literal value of the first assignment to ``name`` (module, class or function level)."""
    source = (REPO_ROOT / rel).read_text(encoding="utf-8")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return _extract_assignment(source, name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
        else:
            continue
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            assert node.value is not None
            return ast.literal_eval(node.value)
    raise AssertionError(f"{rel}: no assignment to {name}")


def _extract_assignment(source: str, name: str) -> Any:
    """Fallback for files ``ast`` cannot parse: cut out just the assignment."""
    lines = source.splitlines()
    for start, line in enumerate(lines):
        if re.match(rf"{name}\s*(:[^=]+)?=", line):
            chunk: list[str] = []
            depth = 0
            for current in lines[start:]:
                chunk.append(current)
                depth += sum(current.count(c) for c in "([{")
                depth -= sum(current.count(c) for c in ")]}")
                if depth <= 0:
                    break
            text = "\n".join(chunk).split("=", 1)[1]
            return ast.literal_eval(text.strip())
    raise AssertionError(f"no assignment to {name}")


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out: list[str] = []
        for k, v in value.items():
            out += _strings(k) + _strings(v)
        return out
    if isinstance(value, (list, tuple, set)):
        return [s for item in value for s in _strings(item)]
    return []


def lenders() -> list[str]:
    return list(_assignment_value(FILES["lenders"], "LENDERS"))


def carriers() -> list[dict[str, str]]:
    return list(_assignment_value(FILES["dot"], "CARRIERS"))


def airports() -> list[dict[str, str]]:
    return list(_assignment_value(FILES["dot"], "AIRPORTS"))


def affiliations() -> list[str]:
    return list(_assignment_value(FILES["tribal"], "TRIBAL_AFFILIATIONS"))


def facilities() -> list[dict[str, str]]:
    return list(_assignment_value(FILES["tribal"], "FACILITIES"))


def manufacturers() -> list[str]:
    return list(_assignment_value(FILES["slots"], "MANUFACTURERS"))


def parks() -> list[str]:
    return list(_assignment_value(FILES["parks"], "parks"))


def slot_game_ids() -> list[str]:
    return list(_assignment_value(FILES["iot"], "_SLOT_GAME_IDS"))


def carrier_mapping() -> dict[str, str]:
    return dict(_assignment_value(FILES["carrier_map"], "CARRIER_MAPPING"))


def area_office_map() -> dict[str, str]:
    return dict(_assignment_value(FILES["area_map"], "AREA_OFFICE_MAP"))


def stations() -> dict[str, dict[str, Any]]:
    return dict(_assignment_value(FILES["noaa"], "STATIONS"))


def station_state() -> dict[str, str]:
    return dict(_assignment_value(FILES["station_map"], "STATION_STATE"))


def park_info() -> dict[str, tuple[str, str]]:
    return dict(_assignment_value(FILES["park_info"], "PARK_INFO"))


def distinct_areas() -> list[str]:
    return sorted({f["area"] for f in facilities()})


def _constant_groups() -> dict[str, list[str]]:
    """Every string in every constant, by constant name."""
    return {
        "LENDERS": _strings(lenders()),
        "CARRIERS": _strings(carriers()),
        "AIRPORTS": _strings(airports()),
        "TRIBAL_AFFILIATIONS": _strings(affiliations()),
        "FACILITIES": _strings(facilities()),
        "MANUFACTURERS": _strings(manufacturers()),
        "parks": _strings(parks()),
        "_SLOT_GAME_IDS": _strings(slot_game_ids()),
        "CARRIER_MAPPING": _strings(carrier_mapping()),
        "AREA_OFFICE_MAP": _strings(area_office_map()),
        "STATIONS": _strings(stations()),
        "STATION_STATE": _strings(station_state()),
        # Keys only: the values are states and NPS regions, which are geography.
        "PARK_INFO": _strings(list(park_info())),
    }


# --- tests: the scanner itself --------------------------------------------------------
def test_scan_text_reports_line_and_term_and_ignores_near_misses() -> None:
    sample = "\n".join(
        [
            "Delta Lake tables and a Delta table",  # near miss: not the airline
            "flew on Delta Air Lines today",
            "JPMorgan Chase",
            "PNCs and APNC are not it",
            "see Yellowstone, WY",
            "the Choctaw Nation of Oklahoma",
            "Halvorne National Bank",
        ]
    )
    assert scan_text(sample) == [
        (2, "Delta Air Lines"),
        (3, "JPMorgan"),
        (5, "Yellowstone"),
        (6, "Choctaw Nation"),
    ]


def test_scan_text_tier2_uses_word_boundaries() -> None:
    assert scan_text("Zion and Zionist", TIER2_RE) == [(1, "Zion")]
    assert scan_text("Phoenixville", TIER2_RE) == []


# --- tests: the repository ------------------------------------------------------------
def test_tracked_files_hold_no_real_names() -> None:
    violations: list[str] = []
    used: set[tuple[str, str]] = set()
    skipped = set(PENDING)
    for path in scanned_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        if _is_allowed(rel) or rel in skipped:
            continue
        text = read_text(path)
        if text is None:
            continue
        for n, term in scan_text(text):
            if (rel, term) in ALLOWED_TERMS:
                used.add((rel, term))
            else:
                violations.append(f"{rel}:{n}: {term}")
    assert not violations, "real names found (file:line: term):\n" + "\n".join(
        violations
    )
    stale = sorted(set(ALLOWED_TERMS) - used)
    assert not stale, f"ALLOWED_TERMS entries no longer needed: {stale}"


def test_constants_hold_no_real_names_or_codes() -> None:
    violations: list[str] = []
    for constant, strings in _constant_groups().items():
        for value in strings:
            for pattern in (TIER1_RE, TIER2_RE):
                for _, term in scan_text(value, pattern):
                    violations.append(f"{constant}: {value!r} contains {term}")
            if value in OLD_CODES:
                violations.append(
                    f"{constant}: {value!r} is a real airline/airport code"
                )
            if value.startswith(OLD_FACILITY_ID_PREFIXES):
                violations.append(f"{constant}: {value!r} uses a real area prefix")
    assert not violations, "real names or codes in constants:\n" + "\n".join(violations)


def test_allowed_and_pending_paths_exist() -> None:
    missing = [
        p
        for p in (*ALLOWED, *PENDING)
        if not (REPO_ROOT / p).exists()
        or (p.endswith("/") and not (REPO_ROOT / p).is_dir())
    ]
    assert not missing, f"stale ALLOWED/PENDING entries: {missing}"


def test_allowed_entries_have_reasons() -> None:
    assert all(reason.strip() for reason in ALLOWED.values())


# --- tests: contracts -----------------------------------------------------------------
def test_list_lengths_and_uniqueness() -> None:
    expected = {
        "lenders": (lenders(), 20),
        "carriers": ([c["code"] for c in carriers()], 20),
        "carrier names": ([c["name"] for c in carriers()], 20),
        "airport codes": ([a["code"] for a in airports()], 30),
        "airport names": ([a["name"] for a in airports()], 30),
        "manufacturers": (manufacturers(), 5),
        "parks": (parks(), 8),
        "affiliations": (affiliations(), 30),
        "facility ids": ([f["id"] for f in facilities()], 20),
        "facility names": ([f["name"] for f in facilities()], 20),
        "service units": ([f["service_unit"] for f in facilities()], 20),
        "areas": (distinct_areas(), 10),
    }
    for label, (values, count) in expected.items():
        assert len(values) == count, f"{label}: {len(values)} != {count}"
        assert len(set(values)) == len(values), f"{label} has duplicates"


def test_carrier_mapping_is_first_twelve_carriers() -> None:
    assert carrier_mapping() == {c["code"]: c["name"] for c in carriers()[:12]}


def test_park_info_keys_equal_parks() -> None:
    assert set(park_info()) == set(parks())


def test_park_code_prefixes_are_unique() -> None:
    prefixes = [p[:4].upper() for p in parks()]
    assert len(set(prefixes)) == len(prefixes), prefixes


def test_area_office_map_matches_facility_areas() -> None:
    mapping = area_office_map()
    areas = distinct_areas()
    assert set(mapping.values()) == set(areas)
    # The notebook looks up upper(trim(area_office)).
    for area in areas:
        assert mapping.get(area.strip().upper()) == area, area


def test_config_manufacturers_match_generator() -> None:
    config = yaml.safe_load(
        (REPO_ROOT / "data_generation/config/generator_config.yaml").read_text(
            encoding="utf-8"
        )
    )

    def find(node: Any) -> list[str] | None:
        if isinstance(node, dict):
            if isinstance(node.get("manufacturers"), list):
                return list(node["manufacturers"])
            for child in node.values():
                hit = find(child)
                if hit is not None:
                    return hit
        return None

    found = find(config)
    assert found is not None, "no manufacturers list in generator_config.yaml"
    assert set(found) == set(manufacturers())


def test_schema_area_enum_matches_facility_areas() -> None:
    schema = json.loads(
        (
            REPO_ROOT / "data_generation/schemas/federal/tribal_health_schema.json"
        ).read_text(encoding="utf-8")
    )
    enum = schema["properties"]["area_office"]["enum"]
    assert set(enum) == set(distinct_areas())


def test_station_codes_are_invented_and_not_real_icao_form() -> None:
    for code, info in stations().items():
        # K plus three letters is the real US ICAO form, so it could match an airport.
        assert not re.fullmatch(r"K[A-Z]{3}", code), code
        assert re.fullmatch(r"X[A-Z]{3}", code), code
        assert info["name"].endswith("Weather Station"), info["name"]


def test_station_state_map_matches_generator_stations() -> None:
    assert set(station_state()) == set(stations())
