"""Static catalog of ``generate.py --dataset`` keys and the files they emit.

Canonical output naming (decided in PRP ``use-case-demo-deployments`` item 2):
every file is ``bronze_<domain>_<entity>.parquet`` written into ``--output`` and
later uploaded to the ``lh_bronze`` lakehouse under ``Files/output/``. The casino
keys keep their original ``bronze_<name>.parquet`` names.

This module is pure data (no pandas, no generators) so tests and the deploy tool
can read it without running anything.
"""

from __future__ import annotations

# dataset key -> file stems (without extension) emitted by that key
DATASET_STEMS: dict[str, list[str]] = {
    # casino core (names unchanged)
    "slot_telemetry": ["bronze_slot_telemetry"],
    "table_games": ["bronze_table_games"],
    "player_profile": ["bronze_player_profile"],
    "financial_txn": ["bronze_financial_txn"],
    "security_events": ["bronze_security_events"],
    "compliance_filings": ["bronze_compliance_filings"],
    # industry generators
    "pharma": [
        "bronze_pharma_subjects",
        "bronze_pharma_adverse_events",
        "bronze_pharma_visits",
    ],
    "retail": [
        "bronze_retail_pos",
        "bronze_retail_product_master",
        "bronze_retail_store_master",
    ],
    "energy": [
        "bronze_energy_meters",
        "bronze_energy_meter_assets",
        "bronze_energy_outage_events",
    ],
    "insurance": [
        "bronze_insurance_claims",
        "bronze_insurance_policies",
        "bronze_insurance_adjusters",
    ],
    "media": ["bronze_media_events"],
    "manufacturing": [
        "bronze_manufacturing_sensors",
        "bronze_manufacturing_work_orders",
    ],
    "healthcare": ["bronze_healthcare_admissions"],
    "financial": [
        "bronze_financial_transactions",
        "bronze_financial_accounts",
    ],
    "telecom": [
        "bronze_telecom_cdr",
        "bronze_telecom_cell_sites",
        "bronze_telecom_subscribers",
    ],
    # federal
    "doj": [
        "bronze_doj_crime_stats",
        "bronze_doj_federal_cases",
        "bronze_doj_antitrust",
        "bronze_doj_drug_enforcement",
    ],
    "usda": ["bronze_usda_crop_production", "bronze_usda_food_safety"],
    "sba": ["bronze_sba_ppp_loans", "bronze_sba_7a_504_loans"],
    "noaa": [
        "bronze_noaa_weather",
        "bronze_noaa_storm_events",
        "bronze_noaa_stations",
        "bronze_noaa_climate",
    ],
    "epa": [
        "bronze_epa_air_quality",
        "bronze_epa_toxic_releases",
        "bronze_epa_water_quality",
        "bronze_epa_water_systems",
        "bronze_epa_water_violations",
    ],
    "doi": [
        "bronze_doi_earthquakes",
        "bronze_doi_water_sites",
        "bronze_doi_streamflow",
        "bronze_doi_park_visitation",
    ],
    "dot_faa": [
        "bronze_dot_flight_operations",
        "bronze_dot_safety_incidents",
        "bronze_dot_traffic_statistics",
        "bronze_dot_infrastructure",
    ],
    "tribal_health": ["bronze_tribal_health_encounters"],
    # innovation-program demo pack (neutral synthetic; PRP innovation-program-demo-pack)
    "appointment_reminder": [
        "bronze_pilot_facilities",
        "bronze_pilot_sites",
        "bronze_pilot_appointments",
        "bronze_pilot_reminder_app_logs",
        "bronze_pilot_vendor_logs",
        "bronze_pilot_outreach_results",
        "bronze_pilot_site_tracker",
    ],
    "program_portfolio": [
        "bronze_program_intake",
        "bronze_program_cloud_cost",
        "bronze_program_fabric_usage",
        "bronze_program_budget",
    ],
    "pbi_activity": [
        "bronze_pbi_activity_events",
        "bronze_pbi_capacity_timepoints",
    ],
    # SAP ECC / S/4HANA shaped sales and finance tables (PRP sap-to-fabric-migration)
    "sap_erp": [
        "bronze_sap_t001",
        "bronze_sap_tvko",
        "bronze_sap_mara",
        "bronze_sap_kna1",
        "bronze_sap_vbak",
        "bronze_sap_vbap",
        "bronze_sap_vbrk",
        "bronze_sap_vbrp",
        "bronze_sap_bkpf",
        "bronze_sap_bseg",
        "bronze_sap_tcurr",
        "bronze_sap_gl_hierarchy",
    ],
    # needs env VA_FACILITIES_CSV (real facility list); never invents facilities
    "va_access": ["bronze_va_facilities", "bronze_va_access_metrics"],
}

# Default primary-entity record counts for ``--dataset`` runs.
DEFAULT_COUNTS: dict[str, int] = {
    "slot_telemetry": 500_000,
    "table_games": 100_000,
    "player_profile": 10_000,
    "financial_txn": 50_000,
    "security_events": 25_000,
    "compliance_filings": 10_000,
    "pharma": 2_000,
    "retail": 100_000,
    "energy": 100_000,
    "insurance": 20_000,
    "media": 200_000,
    "manufacturing": 100_000,
    "healthcare": 20_000,
    "financial": 100_000,
    "telecom": 100_000,
    "doj": 5_000,
    "usda": 5_000,
    "sba": 5_000,
    "noaa": 20_000,
    "epa": 10_000,
    "doi": 5_000,
    "dot_faa": 10_000,
    "tribal_health": 5_000,
    "appointment_reminder": 20_000,
    "program_portfolio": 12,
    "pbi_activity": 50_000,
    "va_access": 100,
    "sap_erp": 40_000,  # sales-order items (~40k billing items, ~120k BSEG lines over 24 months)
}

# VA Mission Showcase keys are auto-registered by generators/va/ (see its __init__);
# merged here once so DATASET_OUTPUTS below covers them.
from .va import VA_DEFAULT_COUNTS, VA_REQUIRES_ENV, VA_STEMS  # noqa: E402

DATASET_STEMS.update(VA_STEMS)
DEFAULT_COUNTS.update(VA_DEFAULT_COUNTS)

# dataset key -> env vars that must be set for the key to run. ``--dataset all``
# skips keys whose variables are missing (with a printed notice).
REQUIRES_ENV: dict[str, tuple[str, ...]] = {
    "va_access": ("VA_FACILITIES_CSV",),
    **VA_REQUIRES_ENV,
}

OUTPUT_FORMAT = "parquet"

# key -> output file names (with extension)
DATASET_OUTPUTS: dict[str, list[str]] = {
    key: [f"{stem}.{OUTPUT_FORMAT}" for stem in stems]
    for key, stems in DATASET_STEMS.items()
}
