"""
USDA Generator
==============

Generates synthetic USDA (United States Department of Agriculture) data for two domains:

- crop_production: NASS (National Agricultural Statistics Service) crop survey records
  covering commodities, yields, planted/harvested acreage, and prices by state/county.

- food_safety: FSIS (Food Safety and Inspection Service) recall records covering
  meat, poultry, and processed food recalls with class, reason, and distribution.

Data shapes mirror the USDA NASS QuickStats API response and the FSIS recall dataset
so generated records can be joined with real public data for POC demonstrations.
"""

from datetime import datetime
from typing import Any, Literal

from ..base_generator import BaseGenerator

# ---------------------------------------------------------------------------
# Domain type alias
# ---------------------------------------------------------------------------
DomainType = Literal["crop_production", "food_safety"]

# ---------------------------------------------------------------------------
# US State FIPS lookup (covers the 20 most agriculturally significant states
# plus enough coverage for a nationally representative distribution)
# ---------------------------------------------------------------------------
STATE_FIPS: dict[str, str] = {
    "01": "ALABAMA",
    "04": "ARIZONA",
    "05": "ARKANSAS",
    "06": "CALIFORNIA",
    "08": "COLORADO",
    "17": "ILLINOIS",
    "18": "INDIANA",
    "19": "IOWA",
    "20": "KANSAS",
    "21": "KENTUCKY",
    "27": "MINNESOTA",
    "28": "MISSISSIPPI",
    "29": "MISSOURI",
    "31": "NEBRASKA",
    "37": "NORTH CAROLINA",
    "38": "NORTH DAKOTA",
    "39": "OHIO",
    "40": "OKLAHOMA",
    "42": "PENNSYLVANIA",
    "45": "SOUTH CAROLINA",
    "46": "SOUTH DAKOTA",
    "47": "TENNESSEE",
    "48": "TEXAS",
    "55": "WISCONSIN",
    "56": "WYOMING",
}

# Abbreviated state codes used in food-safety records
STATE_ABBR: dict[str, str] = {
    "01": "AL",
    "04": "AZ",
    "05": "AR",
    "06": "CA",
    "08": "CO",
    "17": "IL",
    "18": "IN",
    "19": "IA",
    "20": "KS",
    "21": "KY",
    "27": "MN",
    "28": "MS",
    "29": "MO",
    "31": "NE",
    "37": "NC",
    "38": "ND",
    "39": "OH",
    "40": "OK",
    "42": "PA",
    "45": "SC",
    "46": "SD",
    "47": "TN",
    "48": "TX",
    "55": "WI",
    "56": "WY",
}

_FIPS_KEYS = list(STATE_FIPS.keys())

# ---------------------------------------------------------------------------
# Crop production configuration
# ---------------------------------------------------------------------------
COMMODITIES = [
    "CORN",
    "SOYBEANS",
    "WHEAT",
    "COTTON",
    "RICE",
    "BARLEY",
    "OATS",
    "SORGHUM",
    "HAY",
    "POTATOES",
]

# Weighted distribution: corn and soybeans dominate US cropland
COMMODITY_WEIGHTS = [0.28, 0.24, 0.16, 0.07, 0.05, 0.05, 0.04, 0.04, 0.04, 0.03]

STATISTIC_CATEGORIES = [
    "AREA PLANTED",
    "AREA HARVESTED",
    "YIELD",
    "PRODUCTION",
    "PRICE RECEIVED",
]

STATISTIC_WEIGHTS = [0.25, 0.25, 0.20, 0.20, 0.10]

# Per-commodity units and value ranges. Production is reported in the same unit
# that price is quoted in, so production x price is a dollar value (cotton price
# is per 480 lb bale here, where NASS quotes it per pound).
#   yield_factor converts (acres x yield) into production units.
_COMMODITY_META: dict[str, dict[str, Any]] = {
    "CORN": {
        "prod_unit": "BU",
        "yield_unit": "BU / ACRE",
        "yield": (150.0, 200.0),
        "yield_factor": 1.0,
        "price": (3.50, 6.80),
    },
    "SOYBEANS": {
        "prod_unit": "BU",
        "yield_unit": "BU / ACRE",
        "yield": (45.0, 58.0),
        "yield_factor": 1.0,
        "price": (8.50, 14.50),
    },
    "WHEAT": {
        "prod_unit": "BU",
        "yield_unit": "BU / ACRE",
        "yield": (38.0, 55.0),
        "yield_factor": 1.0,
        "price": (4.50, 9.00),
    },
    "COTTON": {
        "prod_unit": "480 LB BALES",
        "yield_unit": "LB / ACRE",
        "yield": (750.0, 950.0),
        "yield_factor": 1 / 480,
        "price": (290.0, 450.0),
    },
    "RICE": {
        "prod_unit": "CWT",
        "yield_unit": "LB / ACRE",
        "yield": (7_000.0, 7_900.0),
        "yield_factor": 1 / 100,
        "price": (12.00, 18.00),
    },
    "BARLEY": {
        "prod_unit": "BU",
        "yield_unit": "BU / ACRE",
        "yield": (65.0, 80.0),
        "yield_factor": 1.0,
        "price": (4.00, 7.50),
    },
    "OATS": {
        "prod_unit": "BU",
        "yield_unit": "BU / ACRE",
        "yield": (60.0, 80.0),
        "yield_factor": 1.0,
        "price": (2.50, 5.00),
    },
    "SORGHUM": {
        "prod_unit": "BU",
        "yield_unit": "BU / ACRE",
        "yield": (55.0, 75.0),
        "yield_factor": 1.0,
        "price": (3.20, 6.50),
    },
    "HAY": {
        "prod_unit": "TONS",
        "yield_unit": "TONS / ACRE",
        "yield": (1.8, 2.6),
        "yield_factor": 1.0,
        "price": (120.0, 240.0),
    },
    "POTATOES": {
        "prod_unit": "CWT",
        "yield_unit": "CWT / ACRE",
        "yield": (400.0, 470.0),
        "yield_factor": 1.0,
        "price": (9.00, 14.00),
    },
}

# Approximate planted acreage (thousands of acres) per commodity for the states
# in STATE_FIPS, rounded from recent NASS acreage reports. These are relative
# weights for synthetic data, not official figures. They decide which state a
# record lands in and how large its acreage and production are, so the
# generated geography follows real crop geography (Iowa and Illinois corn,
# Kansas wheat, Texas cotton, Arkansas rice).
STATE_COMMODITY_ACRES: dict[str, dict[str, int]] = {
    "CORN": {
        "IOWA": 13_300,
        "ILLINOIS": 11_100,
        "NEBRASKA": 10_100,
        "MINNESOTA": 8_600,
        "KANSAS": 6_400,
        "SOUTH DAKOTA": 6_300,
        "INDIANA": 5_400,
        "WISCONSIN": 4_100,
        "NORTH DAKOTA": 4_000,
        "MISSOURI": 3_600,
        "OHIO": 3_500,
        "TEXAS": 2_350,
        "KENTUCKY": 1_600,
        "COLORADO": 1_400,
        "PENNSYLVANIA": 1_400,
        "TENNESSEE": 1_000,
        "NORTH CAROLINA": 950,
        "ARKANSAS": 900,
        "MISSISSIPPI": 750,
        "CALIFORNIA": 450,
        "OKLAHOMA": 400,
        "SOUTH CAROLINA": 400,
        "ALABAMA": 330,
        "WYOMING": 95,
        "ARIZONA": 80,
    },
    "SOYBEANS": {
        "ILLINOIS": 10_000,
        "IOWA": 9_900,
        "MINNESOTA": 7_300,
        "MISSOURI": 5_650,
        "NORTH DAKOTA": 5_600,
        "INDIANA": 5_300,
        "NEBRASKA": 5_100,
        "SOUTH DAKOTA": 5_100,
        "OHIO": 4_800,
        "KANSAS": 4_300,
        "ARKANSAS": 3_000,
        "MISSISSIPPI": 2_200,
        "WISCONSIN": 2_100,
        "KENTUCKY": 1_950,
        "NORTH CAROLINA": 1_650,
        "TENNESSEE": 1_550,
        "PENNSYLVANIA": 600,
        "OKLAHOMA": 500,
        "SOUTH CAROLINA": 400,
        "ALABAMA": 330,
        "TEXAS": 100,
    },
    "WHEAT": {
        "KANSAS": 8_100,
        "NORTH DAKOTA": 7_400,
        "TEXAS": 6_000,
        "OKLAHOMA": 4_500,
        "COLORADO": 2_200,
        "SOUTH DAKOTA": 1_600,
        "MINNESOTA": 1_300,
        "NEBRASKA": 1_000,
        "ILLINOIS": 850,
        "MISSOURI": 700,
        "KENTUCKY": 600,
        "OHIO": 550,
        "NORTH CAROLINA": 500,
        "TENNESSEE": 450,
        "CALIFORNIA": 400,
        "INDIANA": 400,
        "PENNSYLVANIA": 300,
        "WISCONSIN": 250,
        "ARKANSAS": 200,
        "SOUTH CAROLINA": 200,
        "ALABAMA": 200,
        "WYOMING": 120,
        "MISSISSIPPI": 100,
        "ARIZONA": 80,
    },
    "COTTON": {
        "TEXAS": 5_600,
        "ARKANSAS": 500,
        "MISSISSIPPI": 400,
        "OKLAHOMA": 400,
        "ALABAMA": 380,
        "NORTH CAROLINA": 380,
        "MISSOURI": 330,
        "TENNESSEE": 260,
        "SOUTH CAROLINA": 200,
        "ARIZONA": 100,
        "KANSAS": 100,
        "CALIFORNIA": 90,
    },
    "RICE": {
        "ARKANSAS": 1_400,
        "CALIFORNIA": 510,
        "MISSOURI": 200,
        "MISSISSIPPI": 140,
        "TEXAS": 140,
    },
    "BARLEY": {
        "NORTH DAKOTA": 850,
        "MINNESOTA": 100,
        "WYOMING": 80,
        "COLORADO": 60,
        "CALIFORNIA": 50,
        "ARIZONA": 50,
        "PENNSYLVANIA": 50,
        "SOUTH DAKOTA": 30,
        "WISCONSIN": 20,
    },
    "OATS": {
        "TEXAS": 470,
        "SOUTH DAKOTA": 270,
        "NORTH DAKOTA": 270,
        "MINNESOTA": 200,
        "IOWA": 140,
        "WISCONSIN": 130,
        "NEBRASKA": 120,
        "KANSAS": 120,
        "PENNSYLVANIA": 80,
        "OKLAHOMA": 60,
        "OHIO": 60,
    },
    "SORGHUM": {
        "KANSAS": 3_000,
        "TEXAS": 1_900,
        "SOUTH DAKOTA": 300,
        "OKLAHOMA": 300,
        "COLORADO": 250,
        "NEBRASKA": 200,
    },
    "HAY": {
        "TEXAS": 5_300,
        "MISSOURI": 3_200,
        "OKLAHOMA": 3_200,
        "SOUTH DAKOTA": 3_000,
        "NORTH DAKOTA": 2_600,
        "KANSAS": 2_600,
        "NEBRASKA": 2_300,
        "KENTUCKY": 2_100,
        "TENNESSEE": 1_800,
        "MINNESOTA": 1_400,
        "WISCONSIN": 1_300,
        "COLORADO": 1_300,
        "PENNSYLVANIA": 1_300,
        "ARKANSAS": 1_300,
        "CALIFORNIA": 1_200,
        "IOWA": 1_100,
        "WYOMING": 1_100,
        "OHIO": 1_000,
        "ALABAMA": 750,
        "NORTH CAROLINA": 650,
        "MISSISSIPPI": 640,
        "INDIANA": 500,
        "ILLINOIS": 500,
        "SOUTH CAROLINA": 300,
        "ARIZONA": 270,
    },
    "POTATOES": {
        "NORTH DAKOTA": 75,
        "WISCONSIN": 70,
        "COLORADO": 55,
        "MINNESOTA": 40,
        "CALIFORNIA": 30,
        "NEBRASKA": 20,
        "TEXAS": 20,
        "PENNSYLVANIA": 10,
    },
}

# National totals run above the sum of the listed states (other states grow these crops too)
_NATIONAL_SHARE_RANGE = (1.05, 1.25)
# A county record is a slice of its state's total
_COUNTY_DIVISOR_RANGE = (40.0, 120.0)

_PRICE_UNITS: dict[str, str] = {
    "BU": "$ / BU",
    "480 LB BALES": "$ / 480 LB BALE",
    "CWT": "$ / CWT",
    "TONS": "$ / TON",
}

_STATE_FIPS_BY_NAME: dict[str, str] = {name: fips for fips, name in STATE_FIPS.items()}

SOURCE_DESCS = ["SURVEY", "CENSUS"]
SOURCE_WEIGHTS = [0.85, 0.15]

AGG_LEVELS = ["NATIONAL", "STATE", "COUNTY"]
AGG_WEIGHTS = [0.10, 0.50, 0.40]

MONTHS = [
    "JAN",
    "FEB",
    "MAR",
    "APR",
    "MAY",
    "JUN",
    "JUL",
    "AUG",
    "SEP",
    "OCT",
    "NOV",
    "DEC",
]

# ---------------------------------------------------------------------------
# Food safety configuration
# ---------------------------------------------------------------------------
PRODUCT_TYPES = [
    "BEEF",
    "POULTRY",
    "PORK",
    "PROCESSED",
    "READY-TO-EAT",
    "IMPORTED",
    "OTHER",
]
PRODUCT_WEIGHTS = [0.28, 0.22, 0.18, 0.14, 0.10, 0.05, 0.03]

RECALL_CLASSES = ["Class I", "Class II", "Class III"]
RECALL_CLASS_WEIGHTS = [0.55, 0.35, 0.10]  # Class I (health hazard) is most common

RECALL_REASONS = [
    "E. coli O157:H7 contamination",
    "Salmonella contamination",
    "Listeria monocytogenes contamination",
    "Undeclared allergen - milk",
    "Undeclared allergen - soy",
    "Undeclared allergen - wheat (gluten)",
    "Undeclared allergen - peanuts",
    "Foreign material contamination - metal fragments",
    "Foreign material contamination - plastic pieces",
    "Foreign material contamination - bone fragments",
    "Improper labeling - net weight discrepancy",
    "Temperature abuse during transport",
    "Inadequate cooking instructions",
    "Campylobacter contamination",
    "Product produced under insanitary conditions",
]

REASON_WEIGHTS = [
    0.14,
    0.14,
    0.12,
    0.08,
    0.07,
    0.07,
    0.06,
    0.07,
    0.05,
    0.04,
    0.05,
    0.04,
    0.03,
    0.03,
    0.01,
]

RECALL_RISK: dict[str, str] = {
    "Class I": "HIGH",
    "Class II": "MEDIUM",
    "Class III": "LOW",
}

RECALL_STATUSES = ["OPEN", "CLOSED", "EXPANDED"]
STATUS_WEIGHTS = [0.30, 0.60, 0.10]


class USDAGenerator(BaseGenerator):
    """
    Generate synthetic USDA crop production and food safety recall data.

    Supports two domains controlled via the ``domain`` parameter on
    :meth:`generate_record` and :meth:`generate_batch`:

    - ``"crop_production"`` (default) – NASS QuickStats-style records
    - ``"food_safety"`` – FSIS recall-style records
    """

    def __init__(
        self,
        seed: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ):
        """
        Initialize the USDA generator.

        Args:
            seed: Random seed for reproducibility.
            start_date: Start date used by :meth:`random_datetime`.
            end_date: End date used by :meth:`random_datetime`.
        """
        super().__init__(seed=seed, start_date=start_date, end_date=end_date)

        # Schema reflects the union of both domains; active fields depend on domain.
        self._schema = {
            # Shared / metadata
            "record_id": "string",
            "load_time": "datetime",
            # Crop production fields
            "commodity": "string",
            "year": "int",
            "state_fips": "string",
            "state_name": "string",
            "county_fips": "string",
            "county_name": "string",
            "statisticcat_desc": "string",
            "unit_desc": "string",
            "value": "float",
            "cv_percent": "float",
            "source_desc": "string",
            "agg_level_desc": "string",
            "domain_desc": "string",
            "reference_period_desc": "string",
            # Food safety fields
            "recall_id": "string",
            "recall_number": "string",
            "recall_date": "string",
            "product_type": "string",
            "recall_class": "string",
            "reason": "string",
            "risk_level": "string",
            "company_name": "string",
            "establishment_number": "string",
            "city": "string",
            "state": "string",
            "pounds_recalled": "float",
            "distribution": "string",
            "status": "string",
            "press_release_url": "string",
        }

    # ------------------------------------------------------------------
    # Abstract method implementation (default domain: crop_production)
    # ------------------------------------------------------------------

    def generate_record(self, domain: DomainType = "crop_production") -> dict[str, Any]:
        """
        Generate a single USDA record for the specified domain.

        Args:
            domain: ``"crop_production"`` or ``"food_safety"``.

        Returns:
            Dictionary with domain-specific fields plus standard metadata columns.
        """
        if domain == "crop_production":
            return self._generate_crop_production_record()
        elif domain == "food_safety":
            return self._generate_food_safety_record()
        else:
            raise ValueError(
                f"Unknown domain '{domain}'. Must be 'crop_production' or 'food_safety'."
            )

    # ------------------------------------------------------------------
    # Batch helper
    # ------------------------------------------------------------------

    def generate_batch(
        self,
        count: int = 1000,
        domain: DomainType = "crop_production",
    ) -> "pd.DataFrame":  # type: ignore[name-defined]  # noqa: F821
        """
        Generate a batch of USDA records for the specified domain.

        Args:
            count: Number of records to generate.
            domain: ``"crop_production"`` or ``"food_safety"``.

        Returns:
            :class:`pandas.DataFrame` containing ``count`` rows.
        """
        import pandas as pd  # local import keeps the class importable without pandas

        records = [self.generate_record(domain=domain) for _ in range(count)]
        return pd.DataFrame(records)

    # ------------------------------------------------------------------
    # Crop production record builder
    # ------------------------------------------------------------------

    def _generate_crop_production_record(self) -> dict[str, Any]:
        """Build a single NASS QuickStats-style crop production record."""
        commodity = self.weighted_choice(COMMODITIES, COMMODITY_WEIGHTS)
        stat_cat = self.weighted_choice(STATISTIC_CATEGORIES, STATISTIC_WEIGHTS)
        agg_level = self.weighted_choice(AGG_LEVELS, AGG_WEIGHTS)
        source_desc = self.weighted_choice(SOURCE_DESCS, SOURCE_WEIGHTS)
        year = int(self.rng.integers(2015, 2026))  # 2015–2025 inclusive

        # Geography: a state that grows this commodity, weighted by its acreage
        state_acres = STATE_COMMODITY_ACRES[commodity]
        total_acres = sum(state_acres.values())
        state_name = self.weighted_choice(
            list(state_acres.keys()), [a / total_acres for a in state_acres.values()]
        )
        state_fips = _STATE_FIPS_BY_NAME[state_name]
        county_fips: str | None = None
        county_name: str | None = None
        if agg_level == "COUNTY":
            # Generate a plausible 5-digit FIPS (state prefix + 3-digit county code)
            county_suffix = f"{self.rng.integers(1, 200):03d}"
            county_fips = f"{state_fips}{county_suffix}"
            county_name = self.faker.city() + " County"

        unit, value = self._crop_value(
            commodity, stat_cat, agg_level, state_acres[state_name]
        )

        # CV% applies to survey estimates; not applicable for Census
        cv_percent: float | None = None
        if source_desc == "SURVEY" and self.rng.random() < 0.75:
            cv_percent = round(float(self.rng.uniform(1.0, 25.0)), 1)

        # Reference period: annual or a specific month
        use_month = self.rng.random() < 0.25
        reference_period_desc = str(self.rng.choice(MONTHS)) if use_month else "YEAR"

        record: dict[str, Any] = {
            "record_id": self.generate_uuid(),
            "commodity": commodity,
            "year": year,
            "state_fips": state_fips,
            "state_name": state_name,
            "county_fips": county_fips,
            "county_name": county_name,
            "statisticcat_desc": stat_cat,
            "unit_desc": unit,
            "value": value,
            "cv_percent": cv_percent,
            "source_desc": source_desc,
            "agg_level_desc": agg_level,
            "domain_desc": "TOTAL",
            "reference_period_desc": reference_period_desc,
            "load_time": datetime.now().isoformat(),
        }

        return self.add_metadata_columns(record)

    def _crop_value(
        self,
        commodity: str,
        stat_cat: str,
        agg_level: str,
        state_acres_thousands: int,
    ) -> tuple[str, float]:
        """Return (unit_desc, value) for one statistic, scaled to the record's geography.

        Acreage and production follow the state's planted acreage for the
        commodity; NATIONAL records scale up to a national total and COUNTY
        records down to a slice of the state. Yield and price are rates, so
        they do not depend on the aggregation level.
        """
        meta = _COMMODITY_META[commodity]

        if stat_cat == "YIELD":
            return meta["yield_unit"], round(float(self.rng.uniform(*meta["yield"])), 2)
        if stat_cat == "PRICE RECEIVED":
            unit = _PRICE_UNITS[meta["prod_unit"]]
            return unit, round(float(self.rng.uniform(*meta["price"])), 2)

        acres = state_acres_thousands * 1_000 * float(self.rng.uniform(0.85, 1.15))
        if agg_level == "NATIONAL":
            national_acres = sum(STATE_COMMODITY_ACRES[commodity].values()) * 1_000
            acres = national_acres * float(self.rng.uniform(*_NATIONAL_SHARE_RANGE))
        elif agg_level == "COUNTY":
            acres /= float(self.rng.uniform(*_COUNTY_DIVISOR_RANGE))

        if stat_cat == "AREA PLANTED":
            return "ACRES", round(acres, 2)
        harvested = acres * float(self.rng.uniform(0.90, 0.98))
        if stat_cat == "AREA HARVESTED":
            return "ACRES", round(harvested, 2)

        # PRODUCTION
        crop_yield = float(self.rng.uniform(*meta["yield"]))
        return meta["prod_unit"], round(
            harvested * crop_yield * meta["yield_factor"], 2
        )

    # ------------------------------------------------------------------
    # Food safety record builder
    # ------------------------------------------------------------------

    def _generate_food_safety_record(self) -> dict[str, Any]:
        """Build a single FSIS recall-style food safety record."""
        recall_class = self.weighted_choice(RECALL_CLASSES, RECALL_CLASS_WEIGHTS)
        product_type = self.weighted_choice(PRODUCT_TYPES, PRODUCT_WEIGHTS)
        reason = self.weighted_choice(RECALL_REASONS, REASON_WEIGHTS)
        status = self.weighted_choice(RECALL_STATUSES, STATUS_WEIGHTS)

        # Recall date: random date between start_date and end_date
        recall_dt = self.random_datetime()
        recall_date_str = recall_dt.strftime("%Y-%m-%d")
        recall_year = recall_dt.year

        # Recall number pattern: FSIS-YYYY-NNN
        recall_seq = int(self.rng.integers(1, 500))
        recall_number = f"FSIS-{recall_year}-{recall_seq:03d}"

        # State geography
        state_fips = str(self.rng.choice(_FIPS_KEYS))
        state_abbr = STATE_ABBR[state_fips]

        # Optional establishment number (80 % present)
        establishment_number: str | None = None
        if self.rng.random() < 0.80:
            est_num = int(self.rng.integers(100, 99999))
            establishment_number = f"EST. {est_num}"

        # Optional city (70 % present)
        city: str | None = self.faker.city() if self.rng.random() < 0.70 else None

        # Optional pounds recalled (90 % present, realistic range)
        pounds_recalled: float | None = None
        if self.rng.random() < 0.90:
            pounds_recalled = round(float(self.rng.uniform(100.0, 2_500_000.0)), 0)

        # Distribution scope
        distribution: str | None = None
        dist_roll = self.rng.random()
        if dist_roll < 0.50:
            distribution = "Nationwide"
        elif dist_roll < 0.85:
            # 2–6 state abbreviations
            n_states = int(self.rng.integers(2, 7))
            sampled = self.rng.choice(
                list(STATE_ABBR.values()), size=n_states, replace=False
            )
            distribution = ", ".join(sorted(str(s) for s in sampled))
        # else: None (distribution unknown)

        record: dict[str, Any] = {
            "recall_id": self.generate_uuid(),
            "recall_number": recall_number,
            "recall_date": recall_date_str,
            "product_type": product_type,
            "recall_class": recall_class,
            "reason": reason,
            "risk_level": RECALL_RISK[recall_class],
            "company_name": self.faker.company(),
            "establishment_number": establishment_number,
            "city": city,
            "state": state_abbr,
            "pounds_recalled": pounds_recalled,
            "distribution": distribution,
            "status": status,
            "press_release_url": None,
            "load_time": datetime.now().isoformat(),
        }

        return self.add_metadata_columns(record)
