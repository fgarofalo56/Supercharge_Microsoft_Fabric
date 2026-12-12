"""Offline tests for the VA claims-forms generator and Document Intelligence extractor."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import claims_forms as cf

_ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "va_doc_intel_extract", _ROOT / "scripts" / "va_ai" / "doc_intel_extract.py"
)
ext = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ext)

TRUTH_COLS = ["doc_id", *cf.FIELDS]


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return cf.build(None, 42, 200)


def test_keys_and_stems(frames) -> None:
    assert cf.KEY == "va_claimsdi"
    assert set(frames) == set(cf.STEMS)
    assert all(s.startswith("bronze_va_claimsdi_") for s in cf.STEMS)
    assert cf.DEFAULT_COUNT <= 500_000


def test_deterministic_and_seed_sensitive() -> None:
    a, b = cf.build(None, 7, 50), cf.build(None, 7, 50)
    for stem in cf.STEMS:
        pd.testing.assert_frame_equal(a[stem], b[stem])
    c = cf.build(None, 8, 50)
    assert not a[cf.STEMS[0]].equals(c[cf.STEMS[0]])


def test_ground_truth_schema_and_rules(frames) -> None:
    gt = frames["bronze_va_claimsdi_ground_truth"]
    assert list(gt.columns) == TRUTH_COLS
    assert len(gt) == 200 and gt["doc_id"].is_unique and gt["claim_id"].is_unique
    assert gt.notna().all().all()
    assert gt["file_number"].str.fullmatch(r"SYN-\d{8}").all()  # clearly fake
    assert gt["claim_type"].isin(cf.CLAIM_TYPES).all()
    assert gt["service_era"].isin(_dims.SERVICE_ERAS).all()
    assert gt["service_branch"].isin(_dims.BRANCHES).all()
    assert gt["processing_center"].isin(cf.PROCESSING_CENTERS).all()
    rec = pd.to_datetime(gt["date_received"])
    sig = pd.to_datetime(gt["signature_date"])
    assert rec.min() >= pd.Timestamp(_dims.FY_START)
    assert rec.max() <= pd.Timestamp(_dims.FY_END)
    assert (sig <= rec).all()


def test_extracted_long_shape_and_noise(frames) -> None:
    gt = frames["bronze_va_claimsdi_ground_truth"]
    ex = frames["bronze_va_claimsdi_extracted"]
    assert list(ex.columns) == ["doc_id", "field_name", "value", "confidence", "page"]
    assert len(ex) == len(gt) * len(cf.FIELDS)
    assert ex["confidence"].between(0, 1).all()
    assert set(ex["page"]) == {1, 2}
    _, overall = ext.score(ex, gt)
    assert 0.93 <= overall <= 0.99  # ~3-5% noise
    # noisy values carry lower confidence than the clean ones
    per_field, _ = ext.score(ex, gt)
    assert per_field["accuracy"].min() < 1.0


def test_normalize_collapses_case_and_space() -> None:
    assert cf.normalize("  Alden   ASHGROVE ") == "alden ashgrove"


def test_ocr_noise_always_changes_value() -> None:
    import numpy as np

    rng = np.random.default_rng(1)
    for v in ("SYN-00012345", "2025-03-14", "Tinnitus", "ab"):
        for _ in range(50):
            assert cf._ocr_noise(v, rng) != v


def test_render_pdfs_stamped(tmp_path: Path) -> None:
    pytest.importorskip("fpdf")
    paths = cf.render_pdfs(tmp_path, seed=42, count=3)
    assert len(paths) == 3
    gt = cf.ground_truth(42, 3)
    for path, rec in zip(paths, gt.to_dict("records"), strict=True):
        raw = path.read_bytes()
        assert raw.startswith(b"%PDF")
        assert b"SAMPLE - synthetic" in raw
        assert f"Claim ID: {rec['claim_id']}".encode("latin-1") in raw


# -- extractor (offline) ----------------------------------------------------


def _kv(key: str, value: str, conf: float, page: int = 1) -> dict:
    return {
        "key": {"content": key, "boundingRegions": [{"pageNumber": page}]},
        "value": {"content": value, "boundingRegions": [{"pageNumber": page}]},
        "confidence": conf,
    }


def test_normalise_result_maps_labels_and_keeps_best() -> None:
    body = {
        "status": "succeeded",
        "analyzeResult": {
            "keyValuePairs": [
                _kv("Claim ID:", "CLM-2025-000001", 0.9),
                _kv("Claim ID", "CLM-2025-000001 x", 0.5),
                _kv("conditions  claimed", "Tinnitus; Migraine", 0.95, page=2),
                _kv("Unknown Label", "zzz", 0.99),
            ]
        },
    }
    rows = ext.normalise_result("doc_0001", body)
    by = {r["field_name"]: r for r in rows}
    assert set(by) == {"claim_id", "conditions_claimed"}
    assert by["claim_id"]["value"] == "CLM-2025-000001"
    assert by["conditions_claimed"]["page"] == 2
    assert all(r["doc_id"] == "doc_0001" for r in rows)


def test_score_math() -> None:
    truth = pd.DataFrame(
        [
            {"doc_id": "d1", **{f: f"v-{f}" for f in cf.FIELDS}},
            {"doc_id": "d2", **{f: f"w-{f}" for f in cf.FIELDS}},
        ]
    )
    rows = []
    for rec in truth.to_dict("records"):
        for f in cf.FIELDS:
            rows.append(
                {"doc_id": rec["doc_id"], "field_name": f, "value": rec[f].upper(),
                 "confidence": 0.9, "page": 1}
            )  # fmt: skip
    ex = pd.DataFrame(rows)
    # break one value and drop one row entirely
    ex.loc[(ex.doc_id == "d1") & (ex.field_name == "claim_id"), "value"] = "oops"
    ex = ex[~((ex.doc_id == "d2") & (ex.field_name == "signature_date"))]
    per_field, overall = ext.score(ex, truth)
    acc = per_field.set_index("field_name")["accuracy"]
    assert acc["claim_id"] == 0.5 and acc["signature_date"] == 0.5
    assert acc["veteran_name"] == 1.0
    assert overall == pytest.approx((20 - 2) / 20)
    assert "Overall field accuracy" in ext.report_markdown(per_field, overall, 2)


def _resp(status: int, body: dict | None = None, headers: dict | None = None):
    r = MagicMock()
    r.status_code = status
    r.headers = headers or {}
    r.json.return_value = body or {}
    r.raise_for_status.return_value = None
    return r


def test_analyze_pdf_retries_429_and_polls(tmp_path, monkeypatch) -> None:
    pdf = tmp_path / "doc_0001.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    ok = {
        "status": "succeeded",
        "analyzeResult": {"keyValuePairs": [_kv("Claim ID", "C1", 0.8)]},
    }
    queue = [
        _resp(429, headers={"Retry-After": "0"}),
        _resp(
            202,
            headers={
                "Operation-Location": "https://x.cognitiveservices.azure.com/op/1"
            },
        ),
        _resp(200, {"status": "running"}),
        _resp(200, ok),
    ]
    calls = []

    def fake_request(method, url, **kw):
        calls.append((method, url, kw["headers"]["Authorization"]))
        return queue.pop(0)

    monkeypatch.setattr(ext.requests, "request", fake_request)
    monkeypatch.setattr(ext.time, "sleep", lambda s: None)
    rows = ext.analyze_pdf(
        pdf, "https://x.cognitiveservices.azure.com/", lambda resource: "TOKEN"
    )
    assert rows[0]["field_name"] == "claim_id"
    assert calls[0][0] == "POST" and "prebuilt-layout:analyze" in calls[0][1]
    assert (
        "api-version=2024-11-30" in calls[0][1]
        and "features=keyValuePairs" in calls[0][1]
    )
    assert [c[0] for c in calls] == ["POST", "POST", "GET", "GET"]
    assert all(c[2] == "Bearer TOKEN" for c in calls)


def test_dry_run_makes_no_network_calls(tmp_path, monkeypatch, capsys) -> None:
    (tmp_path / "doc_0001.pdf").write_bytes(b"%PDF")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        ext.requests, "request", lambda *a, **k: pytest.fail("network call in dry-run")
    )
    assert ext.main(["--pdf-dir", str(tmp_path), "--dry-run", "--upload"]) == 0
    out = capsys.readouterr().out
    assert "1 PDFs" in out and re.search(r"upload ->", out)


def test_score_cli_offline(tmp_path, frames, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    gt_path = tmp_path / "gt.parquet"
    ex_path = tmp_path / "ex.parquet"
    frames["bronze_va_claimsdi_ground_truth"].to_parquet(gt_path, index=False)
    frames["bronze_va_claimsdi_extracted"].to_parquet(ex_path, index=False)
    rc = ext.main(
        ["--extracted", str(ex_path), "--score", "--ground-truth", str(gt_path),
         "--out-dir", str(tmp_path / "out")]
    )  # fmt: skip
    assert rc == 0
    assert (tmp_path / "out" / "extraction_quality_report.md").is_file()
    assert "Overall accuracy" in capsys.readouterr().out


def test_request_refuses_non_azure_hosts(monkeypatch) -> None:
    monkeypatch.setattr(
        ext.requests, "request", lambda *a, **k: pytest.fail("request was sent")
    )
    for url in ("http://x.cognitiveservices.azure.com/", "https://evil.example.com/"):
        with pytest.raises(SystemExit):
            ext._request("GET", url, "TOKEN")


def test_cli_paths_must_stay_under_cwd(tmp_path, monkeypatch) -> None:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    with pytest.raises(SystemExit):
        ext.main(["--pdf-dir", str(tmp_path), "--dry-run"])
    with pytest.raises(SystemExit):
        ext.main(["--extracted", "../outside.parquet"])


def test_render_cli_out_dir_must_stay_under_cwd(tmp_path, monkeypatch) -> None:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    for bad in ("../outside", str(tmp_path)):
        with pytest.raises(SystemExit):
            cf.main(["--out-dir", bad, "--count", "1"])
    assert not (tmp_path / "outside").exists()
