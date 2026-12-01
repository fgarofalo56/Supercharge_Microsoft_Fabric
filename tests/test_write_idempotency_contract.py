"""Static guard: Delta overwrite writes in manifest notebooks must set overwriteSchema.

Delta refuses to change partitioning or schema on ``mode("overwrite")`` unless
``.option("overwriteSchema", "true")`` is set, so a redeploy over a table left by an earlier run
with a different layout fails (AC1: run twice, idempotent). No pyspark import.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts.demo_deploy import manifest

_OVERWRITE = re.compile(r"""mode\(\s*["']overwrite["']\s*\)|mode\s*=\s*["']overwrite["']""")
_SINK = re.compile(r"saveAsTable\(|\.save\(")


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


def overwrites_without_schema(source: str) -> list[str]:
    return [
        s
        for s in _statements(source)
        if _OVERWRITE.search(s) and _SINK.search(s) and "overwriteSchema" not in s
    ]


_APPEND = re.compile(r"""mode\(\s*["']append["']\s*\)|mode\s*=\s*["']append["']""")
# (path, text that must appear in the statement): appends that stay idempotent on a rerun.
_APPEND_ALLOWLIST = {
    # SCD2 insert of changed rows only; the first run's initial load overwrites the table.
    ("notebooks/silver/02_silver_player_master.py", "df_to_insert"),
    # HIPAA access log: one audit row per run is the point of the table; no gold reads it.
    ("notebooks/bronze/07_bronze_tribal_health.py", "tribal_health_hipaa_audit_log"),
}


def appends(source: str) -> list[str]:
    return [s for s in _statements(source) if _APPEND.search(s) and _SINK.search(s)]


def _notebooks() -> list[str]:
    paths: set[str] = set()
    for uc_id in manifest.list_ids():
        for group in manifest.load_by_id(uc_id).notebooks.values():
            paths.update(group)
    return sorted(paths)


def test_detector_flags_bad_samples() -> None:
    bad1 = 'df.write.format("delta").mode("overwrite").saveAsTable(T)\n'
    bad2 = 'df.write \\\n    .format("delta") \\\n    .mode("overwrite") \\\n    .saveAsTable(T)\n'
    bad3 = "(\n    df.write\n    .mode('overwrite')\n    .option(\"mergeSchema\", \"true\")\n    .save(P)\n)\n"
    for sample in (bad1, bad2, bad3):
        assert overwrites_without_schema(sample), sample


def test_detector_allows_good_samples() -> None:
    good1 = 'df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(T)\n'
    good2 = (
        'df.write \\\n    .mode("overwrite") \\\n    .option("overwriteSchema", "true") \\\n'
        "    .saveAsTable(T)\n"
    )
    append = 'df.write.mode("append").saveAsTable(T)\n'
    not_a_write = 'x = cfg.get("mode", "overwrite")\n'
    for sample in (good1, good2, append, not_a_write):
        assert not overwrites_without_schema(sample), sample


@pytest.mark.parametrize("path", _notebooks())
def test_overwrite_writes_set_overwrite_schema(path: str) -> None:
    source = (manifest.REPO_ROOT / path).read_text(encoding="utf-8")
    assert not overwrites_without_schema(source), (
        f"{path}: overwrite write without .option('overwriteSchema', 'true')"
    )


def test_append_detector() -> None:
    assert appends('df.write.mode("append").saveAsTable(T)\n')
    assert appends('df.write \\\n    .mode("append") \\\n    .saveAsTable(T)\n')
    assert not appends('df.write.mode("overwrite").saveAsTable(T)\n')


@pytest.mark.parametrize("path", _notebooks())
def test_no_append_writes_except_allowlisted(path: str) -> None:
    source = (manifest.REPO_ROOT / path).read_text(encoding="utf-8")
    bad = [
        s
        for s in appends(source)
        if not any(path == p and key in s for p, key in _APPEND_ALLOWLIST)
    ]
    assert not bad, f"{path}: append write duplicates rows on a redeploy: {bad}"


def test_manifests_reference_notebooks() -> None:
    assert _notebooks()
    assert all(Path(manifest.REPO_ROOT / p).exists() for p in _notebooks())
