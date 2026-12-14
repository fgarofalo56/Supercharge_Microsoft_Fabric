"""Static guard: bronze notebooks must not apply .schema(...) to a parquet read.

pandas writes int64/double/ISO-string parquet columns, and Spark's strict read schema refuses to
narrow them (PARQUET_COLUMN_DATA_TYPE_MISMATCH). Notebooks must read the file's own schema and then
cast to the declared StructType. CSV reads with .schema(...) are fine. No pyspark import.
"""

from __future__ import annotations

import re

import pytest

from scripts.demo_deploy import manifest

_PARQUET = re.compile(r"\.parquet\(|format\(\s*[\"']parquet[\"']\s*\)")


def _statements(source: str) -> list[str]:
    """Join backslash and open-paren continuation lines into logical statements."""
    out: list[str] = []
    buf = ""
    depth = 0
    for raw in source.splitlines():
        line = raw.strip()
        code = "" if line.startswith("#") else line.split(" #")[0].rstrip()
        buf += " " + code.rstrip("\\")
        depth += sum(code.count(c) for c in "([{") - sum(code.count(c) for c in ")]}")
        if code.endswith("\\") or depth > 0:
            continue
        if buf.strip():
            out.append(buf.strip())
        buf, depth = "", 0
    if buf.strip():
        out.append(buf.strip())
    return out


def schema_on_parquet_read(source: str) -> list[str]:
    return [s for s in _statements(source) if ".schema(" in s and _PARQUET.search(s)]


def _bronze_notebooks() -> list[str]:
    paths: set[str] = set()
    for uc_id in manifest.list_ids():
        paths.update(manifest.load_by_id(uc_id).notebooks.get("bronze", []))
    return sorted(paths)


def _all_bronze_notebooks() -> list[str]:
    """Every bronze notebook source, manifest-referenced or not."""
    root = manifest.REPO_ROOT
    return sorted(
        p.relative_to(root).as_posix()
        for p in (root / "notebooks" / "bronze").glob("*.py")
    )


def test_detector_flags_bad_samples() -> None:
    bad1 = "df = spark.read \\\n    .schema(s) \\\n    .parquet(P)\n"
    bad2 = 'df = (\n    spark.read\n    .format("parquet")\n    .schema(s)\n    .load(P)\n)\n'
    bad3 = "df = spark.read.schema(s).parquet(P)\n"
    for sample in (bad1, bad2, bad3):
        assert schema_on_parquet_read(sample), sample


def test_detector_allows_good_samples() -> None:
    good_csv = 'df = spark.read \\\n    .schema(s) \\\n    .option("header", "true") \\\n    .csv(P)\n'
    good_parquet = "df = conform(spark.read.parquet(P), s)\n"
    commented = "# spark.read.schema(s).parquet(P)\n"
    for sample in (good_csv, good_parquet, commented):
        assert not schema_on_parquet_read(sample), sample


def test_manifests_reference_bronze_notebooks() -> None:
    assert _bronze_notebooks()


@pytest.mark.parametrize("rel", _bronze_notebooks())
def test_bronze_notebook_reads_parquet_without_schema(rel: str) -> None:
    text = (manifest.REPO_ROOT / rel).read_text(encoding="utf-8")
    assert schema_on_parquet_read(text) == [], (
        f"{rel}: use spark.read.parquet(path) then cast"
    )


def test_detector_flags_load_with_parquet_format_string() -> None:
    assert schema_on_parquet_read(
        'df = spark.read.format("parquet").schema(s).load(P)\n'
    )


def test_every_bronze_notebook_is_covered() -> None:
    assert set(_bronze_notebooks()) <= set(_all_bronze_notebooks())
    assert len(_all_bronze_notebooks()) > len(_bronze_notebooks())


@pytest.mark.parametrize("rel", _all_bronze_notebooks())
def test_every_bronze_notebook_reads_parquet_without_schema(rel: str) -> None:
    text = (manifest.REPO_ROOT / rel).read_text(encoding="utf-8")
    assert schema_on_parquet_read(text) == [], (
        f"{rel}: use spark.read.parquet(path) then conform()"
    )
