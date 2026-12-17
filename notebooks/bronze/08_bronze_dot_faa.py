# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: DOT/FAA Transportation Data Ingestion
# MAGIC
# MAGIC This notebook ingests raw DOT/FAA transportation data into the Bronze layer.
# MAGIC Multi-domain ingestion covering flight operations, safety incidents,
# MAGIC traffic statistics, and airport infrastructure.
# MAGIC
# MAGIC ## Data Sources
# MAGIC - **Type:** Parquet (from `generate.py --dataset dot_faa`)
# MAGIC - **Location:** Files/output/bronze_dot_*.parquet
# MAGIC - **Domains:** Flight Operations, Safety Incidents, Traffic Statistics, Infrastructure
# MAGIC
# MAGIC ## Targets
# MAGIC - **lh_bronze.bronze_dot_flight_ops** - Flight operation records
# MAGIC - **lh_bronze.bronze_dot_safety** - Safety incident reports
# MAGIC - **lh_bronze.bronze_dot_traffic_stats** - Airport traffic statistics
# MAGIC - **Format:** Delta Lake (overwrite (full reload; idempotent reruns))

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/features/federated-fabric-gcc.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

from datetime import datetime

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    coalesce,
    col,
    current_timestamp,
    lit,
    to_timestamp,
    trim,
    upper,
    when,
)
from pyspark.sql.types import (
    BooleanType,
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

# Configuration
LANDING_BASE_PATH = "Files/output"
SOURCE_PATHS = {
    "flight_operations": f"{LANDING_BASE_PATH}/bronze_dot_flight_operations.parquet",
    "safety_incidents": f"{LANDING_BASE_PATH}/bronze_dot_safety_incidents.parquet",
    "traffic_statistics": f"{LANDING_BASE_PATH}/bronze_dot_traffic_statistics.parquet",
}

TARGET_TABLES = {
    "flight_operations": "lh_bronze.bronze_dot_flight_ops",
    "safety_incidents": "lh_bronze.bronze_dot_safety",
    "traffic_statistics": "lh_bronze.bronze_dot_traffic_stats",
}

BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Batch ID: {BATCH_ID}")
print(f"Landing Base: {LANDING_BASE_PATH}")
for domain, path in SOURCE_PATHS.items():
    print(f"  {domain}: {path}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas
# MAGIC
# MAGIC Explicit schemas for each DOT/FAA domain to enforce structure at ingestion.

# COMMAND ----------

# Flight Operations schema
flight_ops_schema = StructType([
    StructField("flight_id", StringType(), False),
    StructField("flight_number", StringType(), False),
    StructField("carrier_code", StringType(), False),
    StructField("carrier_name", StringType(), True),
    StructField("origin_airport", StringType(), False),
    StructField("destination_airport", StringType(), False),
    StructField("scheduled_departure", TimestampType(), True),
    StructField("actual_departure", TimestampType(), True),
    StructField("scheduled_arrival", TimestampType(), True),
    StructField("actual_arrival", TimestampType(), True),
    StructField("departure_delay_minutes", IntegerType(), True),
    StructField("arrival_delay_minutes", IntegerType(), True),
    StructField("delay_cause", StringType(), True),
    StructField("cancelled", BooleanType(), True),
    StructField("cancellation_code", StringType(), True),
    StructField("diverted", BooleanType(), True),
    StructField("aircraft_type", StringType(), True),
    StructField("tail_number", StringType(), True),
    StructField("distance_miles", IntegerType(), True),
    StructField("air_time_minutes", IntegerType(), True),
    StructField("taxi_out_minutes", IntegerType(), True),
    StructField("taxi_in_minutes", IntegerType(), True),
    StructField("faa_region", StringType(), True),
    StructField("flight_date", StringType(), True),
])

# COMMAND ----------

# Safety Incidents schema
safety_schema = StructType([
    StructField("incident_id", StringType(), False),
    StructField("incident_date", StringType(), False),
    StructField("incident_type", StringType(), False),
    StructField("severity", StringType(), True),
    StructField("airport_code", StringType(), True),
    StructField("flight_number", StringType(), True),
    StructField("carrier_code", StringType(), True),
    StructField("aircraft_type", StringType(), True),
    StructField("phase_of_flight", StringType(), True),
    StructField("injury_count", IntegerType(), True),
    StructField("fatality_count", IntegerType(), True),
    StructField("damage_level", StringType(), True),
    StructField("weather_condition", StringType(), True),
    StructField("description", StringType(), True),
    StructField("investigation_status", StringType(), True),
    StructField("faa_region", StringType(), True),
    StructField("latitude", DoubleType(), True),
    StructField("longitude", DoubleType(), True),
])

# COMMAND ----------

# Traffic Statistics schema
traffic_schema = StructType([
    StructField("record_id", StringType(), False),
    StructField("airport_code", StringType(), False),
    StructField("airport_name", StringType(), True),
    StructField("report_month", StringType(), False),
    StructField("domestic_departures", IntegerType(), True),
    StructField("international_departures", IntegerType(), True),
    StructField("domestic_arrivals", IntegerType(), True),
    StructField("international_arrivals", IntegerType(), True),
    StructField("total_passengers", LongType(), True),
    StructField("total_cargo_tons", DoubleType(), True),
    StructField("total_mail_tons", DoubleType(), True),
    StructField("faa_region", StringType(), True),
    StructField("airport_category", StringType(), True),
    StructField("state_code", StringType(), True),
    StructField("city", StringType(), True),
])

# COMMAND ----------

# MAGIC %md
# MAGIC ## Map Generator Output to the Bronze Contract
# MAGIC
# MAGIC `generate.py --dataset dot_faa` emits one flat record shape (`record_id`,
# MAGIC `origin_airport`, `delay_minutes`, ...). These mappers rename that shape onto the
# MAGIC Bronze schemas above. Fields the generator does not emit (distance, taxi times,
# MAGIC injury counts, cargo tonnage, ...) are derived **deterministically** from
# MAGIC `record_id`, so the demo is reproducible and carries no real aviation data.

# COMMAND ----------

import pyspark.sql.functions as F


def _h(salt):
    """Deterministic non-negative pseudo-random int derived from record_id."""
    return F.abs(F.hash(F.col("record_id"), F.lit(salt)))


def _null(dtype="string"):
    return F.lit(None).cast(dtype)


def map_flights(df):
    dep_date = F.col("departure_date")
    sched = F.to_timestamp(
        F.concat(dep_date, F.lit(" "), F.col("scheduled_departure")), "yyyy-MM-dd HH:mm"
    )
    actual = F.to_timestamp(
        F.concat(dep_date, F.lit(" "), F.col("actual_departure")), "yyyy-MM-dd HH:mm"
    )
    out = (
        df.withColumn("flight_id", F.col("record_id"))
        .withColumn("flight_date", dep_date)
        .withColumn("scheduled_departure", sched)
        .withColumn("actual_departure", actual)
        .withColumn("departure_delay_minutes", F.col("delay_minutes").cast("int"))
        .withColumn("arrival_delay_minutes", F.col("delay_minutes").cast("int"))
        .withColumn(
            "delay_cause",
            F.when(F.lower(F.col("delay_cause")) == "none", _null())
            .otherwise(F.upper(F.col("delay_cause"))),
        )
        .withColumn("cancellation_code", F.when(F.col("cancelled"), F.lit("B")))
        .withColumn("distance_miles", (F.lit(200) + (_h("dist") % 2600)).cast("int"))
        .withColumn("air_time_minutes", (F.col("distance_miles") / 7.5).cast("int"))
        .withColumn("taxi_out_minutes", (F.lit(8) + (_h("txo") % 15)).cast("int"))
        .withColumn("taxi_in_minutes", (F.lit(4) + (_h("txi") % 10)).cast("int"))
        .withColumn(
            "scheduled_arrival",
            (F.col("scheduled_departure").cast("long") + F.col("air_time_minutes") * 60).cast("timestamp"),
        )
        .withColumn(
            "actual_arrival",
            (
                F.col("actual_departure").cast("long")
                + (F.col("air_time_minutes") + F.coalesce(F.col("arrival_delay_minutes"), F.lit(0))) * 60
            ).cast("timestamp"),
        )
    )
    return out


def map_safety(df):
    sev = F.lower(F.col("incident_severity"))
    return (
        df.withColumn("incident_id", F.col("record_id"))
        .withColumn("incident_date", F.col("departure_date"))
        .withColumn("incident_type", F.upper(F.col("incident_type")))
        .withColumn("severity", F.upper(F.col("incident_severity")))
        .withColumn("airport_code", F.col("origin_airport"))
        .withColumn("phase_of_flight", _null())
        .withColumn(
            "injury_count",
            F.when(sev == "critical", F.lit(1) + (_h("inj") % 5))
            .when(sev == "serious", _h("inj") % 3)
            .otherwise(F.lit(0)).cast("int"),
        )
        .withColumn(
            "fatality_count",
            F.when((sev == "critical") & ((_h("fat") % 7) == 0), F.lit(1)).otherwise(F.lit(0)).cast("int"),
        )
        .withColumn(
            "damage_level",
            F.when(sev.isin("critical", "serious"), F.lit("SUBSTANTIAL")).otherwise(F.lit("MINOR")),
        )
        .withColumn(
            "weather_condition",
            F.when(F.col("visibility_miles") < 5, F.lit("IFR")).otherwise(F.lit("VFR")),
        )
        .withColumn(
            "description",
            F.concat(F.lit("Synthetic "), F.lower(F.col("incident_type")), F.lit(" at "), F.col("origin_airport")),
        )
        .withColumn(
            "investigation_status",
            F.when((_h("inv") % 3) == 0, F.lit("CLOSED")).otherwise(F.lit("OPEN")),
        )
        .withColumn("latitude", _null("double"))
        .withColumn("longitude", _null("double"))
    )


def map_traffic(df):
    if "origin_airport_name" in df.columns:
        airport_name = F.col("origin_airport_name")
    else:
        airport_name = F.concat(F.col("origin_airport"), F.lit(" Airport"))
    if "origin_state" in df.columns:
        state_code = F.col("origin_state")
    else:
        state_code = _null()
    return (
        df.withColumn("airport_code", F.col("origin_airport"))
        .withColumn("airport_name", airport_name)
        .withColumn("report_month", F.substring(F.col("departure_date"), 1, 7))
        .withColumn("total_passengers", F.col("passengers").cast("long"))
        .withColumn("domestic_departures", (F.col("passengers") / 110).cast("int"))
        .withColumn("international_departures", (F.col("passengers") / 1100).cast("int"))
        .withColumn("domestic_arrivals", (F.col("passengers") / 110).cast("int"))
        .withColumn("international_arrivals", (F.col("passengers") / 1100).cast("int"))
        .withColumn("total_cargo_tons", F.col("passengers") * F.lit(0.02))
        .withColumn("total_mail_tons", F.col("passengers") * F.lit(0.002))
        .withColumn("state_code", state_code)
        .withColumn("city", _null())
    )


MAPPERS = {
    "flight_operations": map_flights,
    "safety_incidents": map_safety,
    "traffic_statistics": map_traffic,
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Ingestion Helper Function

# COMMAND ----------

def ingest_domain(domain_name, source_path, schema, target_table):
    """Ingest a single DOT/FAA domain into its Bronze Delta table."""
    print(f"\n{'='*60}")
    print(f"Ingesting domain: {domain_name}")
    print(f"  Source: {source_path}")
    print(f"  Target: {target_table}")
    print(f"{'='*60}")

    try:
        # Read physical types, map to the Bronze contract, then enforce the schema by cast
        df_mapped = MAPPERS[domain_name](spark.read.parquet(source_path))
        df_raw = df_mapped.select(
            [F.col(f.name).cast(f.dataType).alias(f.name) for f in schema.fields]
        )
        file_format = "parquet"

        record_count = df_raw.count()
        print(f"  Format: {file_format}")
        print(f"  Records read: {record_count:,}")

        if record_count == 0:
            print(f"  WARN: No records found for {domain_name}. Skipping.")
            return 0

        # Add Bronze ingestion metadata
        df_bronze = df_raw \
            .withColumn("_ingested_at", current_timestamp()) \
            .withColumn("_source_file", lit(source_path)) \
            .withColumn("_batch_id", lit(BATCH_ID)) \
            .withColumn("_domain", lit(domain_name)) \
            .withColumn("_load_date", current_timestamp().cast("date"))

        # Write to Delta table
        df_bronze.write \
            .format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .option("mergeSchema", "true") \
            .partitionBy("_load_date") \
            .saveAsTable(target_table)

        final_count = spark.table(target_table).count()
        print(f"  Written: {final_count:,} records to {target_table}")
        return final_count

    except Exception as e:
        print(f"  ERROR ingesting {domain_name}: {e!s}")
        raise

# COMMAND ----------

# MAGIC %md
# MAGIC ## Execute Multi-Domain Ingestion

# COMMAND ----------

# Track ingestion results
ingestion_results = {}

# Ingest Flight Operations
ingestion_results["flight_operations"] = ingest_domain(
    domain_name="flight_operations",
    source_path=SOURCE_PATHS["flight_operations"],
    schema=flight_ops_schema,
    target_table=TARGET_TABLES["flight_operations"]
)

# COMMAND ----------

# Ingest Safety Incidents
ingestion_results["safety_incidents"] = ingest_domain(
    domain_name="safety_incidents",
    source_path=SOURCE_PATHS["safety_incidents"],
    schema=safety_schema,
    target_table=TARGET_TABLES["safety_incidents"]
)

# COMMAND ----------

# Ingest Traffic Statistics
ingestion_results["traffic_statistics"] = ingest_domain(
    domain_name="traffic_statistics",
    source_path=SOURCE_PATHS["traffic_statistics"],
    schema=traffic_schema,
    target_table=TARGET_TABLES["traffic_statistics"]
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Row Count Validation

# COMMAND ----------

print("\n" + "="*60)
print("DOT/FAA Bronze Ingestion Summary")
print("="*60)
print(f"Batch ID: {BATCH_ID}")
print(f"Timestamp: {datetime.now().isoformat()}")
print("-"*60)

total_records = 0
for domain, count in ingestion_results.items():
    status = "OK" if count > 0 else ("EMPTY" if count == 0 else "FAILED")
    count_str = f"{count:,}" if count >= 0 else "ERROR"
    print(f"  {domain:30s} | {count_str:>12s} records | {status}")
    if count > 0:
        total_records += count

print("-"*60)
print(f"  {'TOTAL':30s} | {total_records:>12,} records")
print("="*60)

# Validate minimum record counts
MIN_EXPECTED = {
    "flight_operations": 100,
    "safety_incidents": 10,
    "traffic_statistics": 50,
}

print("\nValidation Checks:")
for domain, min_count in MIN_EXPECTED.items():
    actual = ingestion_results.get(domain, 0)
    passed = actual >= min_count
    status = "PASS" if passed else "WARN"
    print(f"  {domain}: expected >= {min_count}, got {actual} [{status}]")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify Delta Tables

# COMMAND ----------

for table_name in TARGET_TABLES.values():
    try:
        df_verify = spark.table(table_name)
        print(f"\nTable: {table_name}")
        print(f"  Total rows: {df_verify.count():,}")
        print(f"  Partitions: {df_verify.select('_load_date').distinct().count()}")
        print(f"  Batches: {df_verify.select('_batch_id').distinct().count()}")
    except Exception as e:
        print(f"\nTable: {table_name} - NOT FOUND: {e}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Sample Data Preview

# COMMAND ----------

# Preview flight operations
print("Flight Operations Sample:")
display(
    spark.table(TARGET_TABLES["flight_operations"])
    .select(
        "flight_number", "carrier_code", "origin_airport",
        "destination_airport", "departure_delay_minutes",
        "flight_date", "_ingested_at"
    ).limit(10)
)

# COMMAND ----------

# Preview safety incidents
print("Safety Incidents Sample:")
display(
    spark.table(TARGET_TABLES["safety_incidents"])
    .select(
        "incident_id", "incident_date", "incident_type",
        "severity", "airport_code", "_ingested_at"
    ).limit(10)
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC
# MAGIC | Domain | Target Table | Format | Partitioned By |
# MAGIC |--------|-------------|--------|----------------|
# MAGIC | Flight Operations | bronze_dot_flight_ops | Delta Lake | _load_date |
# MAGIC | Safety Incidents | bronze_dot_safety | Delta Lake | _load_date |
# MAGIC | Traffic Statistics | bronze_dot_traffic_stats | Delta Lake | _load_date |
# MAGIC
# MAGIC **Next Step:** Continue to Silver layer transformation (`08_silver_dot_faa`).
