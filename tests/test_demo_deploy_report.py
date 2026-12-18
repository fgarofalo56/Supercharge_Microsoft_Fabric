"""report.py: PBIR generation (default layout + spec-driven engine)."""

import copy
import dataclasses
import json
import re
from typing import Any

import pytest

from scripts.demo_deploy import manifest, report
from scripts.demo_deploy.manifest import ManifestError

MODEL_ID = "11111111-2222-3333-4444-555555555555"
T = "gold_slot_performance"


def _files(uc: manifest.UseCase | None = None) -> dict[str, str]:
    return report.build_report_files(uc or manifest.load_by_id("casino"), MODEL_ID)


def _visuals(files: dict[str, str]) -> list[dict[str, Any]]:
    return [json.loads(t) for p, t in files.items() if p.endswith("visual.json")]


def _uc_with(
    visuals: list[dict], uc_id: str = "casino", pages: int = 1
) -> manifest.UseCase:
    import yaml

    raw = yaml.safe_load((manifest.USECASES_DIR / "casino.yaml").read_text("utf-8"))
    raw["id"] = uc_id
    raw["report"] = {
        "pages": [
            {
                "name": f"p{i}",
                "title": f"Page {i}",
                "subtitle": "sub",
                "visuals": visuals,
            }
            for i in range(pages)
        ]
    }
    return manifest.parse(raw, "test")


G = [0, 0, 6, 6]
SAMPLES: dict[str, tuple[dict, str, set[str]]] = {
    "kpi_row": ({"measures": ["Net Win", "Hold %"]}, "card", {"Values"}),
    "card": ({"measure": "Net Win"}, "card", {"Values"}),
    "line": ({"x": f"{T}.business_date", "y": ["Net Win"], "legend": f"{T}.zone"}, "lineChart", {"Category", "Y", "Series"}),
    "area": ({"x": f"{T}.business_date", "y": ["Net Win"]}, "areaChart", {"Category", "Y"}),
    "column": ({"x": f"{T}.zone", "y": ["Net Win"], "top_n": 5}, "clusteredColumnChart", {"Category", "Y"}),
    "bar": ({"x": f"{T}.zone", "y": ["Net Win"], "top_n": 5}, "clusteredBarChart", {"Category", "Y"}),
    "stacked_column": ({"x": f"{T}.zone", "y": ["Net Win"]}, "columnChart", {"Category", "Y"}),
    "combo": ({"x": f"{T}.zone", "columns": ["Net Win"], "lines": ["Hold %"]}, "lineClusteredColumnComboChart", {"Category", "Y", "Y2"}),
    "donut": ({"x": f"{T}.zone", "y": ["Net Win"]}, "donutChart", {"Category", "Y"}),
    "treemap": ({"x": f"{T}.zone", "y": ["Net Win"]}, "treemap", {"Group", "Values"}),
    "ribbon": ({"x": f"{T}.zone", "y": ["Net Win"]}, "ribbonChart", {"Category", "Y"}),
    "waterfall": ({"x": f"{T}.zone", "y": ["Net Win"]}, "waterfallChart", {"Category", "Y"}),
    "funnel": ({"x": f"{T}.zone", "y": ["Net Win"]}, "funnel", {"Category", "Y"}),
    "scatter": ({"details": f"{T}.zone", "x": "Net Win", "y": "Hold %", "size": "Total Coin In"}, "scatterChart", {"Category", "X", "Y", "Size"}),
    "gauge": ({"value": "Hold %", "target": "Net Win", "min": 0, "max": "Total Coin In"}, "gauge", {"Y", "TargetValue", "MaxValue"}),
    "filled_map": ({"location": f"{T}.zone", "value": "Net Win", "tooltips": ["Hold %"]}, "azureMap", {"Category", "Size", "Tooltips"}),
    "map": ({"location": f"{T}.zone", "value": "Net Win"}, "azureMap", {"Category", "Size"}),
    "decomposition_tree": ({"analyze": "Net Win", "explain_by": [f"{T}.zone"]}, "decompositionTreeVisual", {"Analyze", "ExplainBy"}),
    "key_influencers": ({"target": "Net Win", "explain_by": [f"{T}.zone"]}, "keyDriversVisual", {"Target", "ExplainBy"}),
    "table": ({"columns": [f"{T}.zone", "Net Win"], "color_scale": ["Net Win"], "data_bars": ["Net Win"]}, "tableEx", {"Values"}),
    "matrix": ({"rows": [f"{T}.zone"], "columns": [f"{T}.machine_id"], "values": ["Net Win"], "color_scale": ["Net Win"]}, "pivotTable", {"Rows", "Columns", "Values"}),
    "slicer": ({"field": f"{T}.zone", "style": "dropdown"}, "slicer", {"Values"}),
    "text": ({"text": "Hello\nworld", "size": 12}, "textbox", set()),
}  # fmt: skip


@pytest.mark.parametrize("vtype", sorted(SAMPLES))
def test_every_visual_type_builds(vtype: str) -> None:
    params, expected, roles = SAMPLES[vtype]
    uc = _uc_with([{"type": vtype, "grid": G, "title": "T", **params}])
    files = _files(uc)
    for text in files.values():
        json.loads(text)
    built = [
        v
        for v in _visuals(files)
        if v["name"].startswith("v01_") and v["visual"]["visualType"] == expected
    ]
    assert built, f"{vtype}: no {expected} visual"
    for v in built:
        got = set(v["visual"].get("query", {}).get("queryState", {}))
        assert got == roles, f"{vtype}: {got} != {roles}"
        pos = v["position"]
        assert pos["width"] > 0 and pos["height"] > 0
        assert pos["x"] >= 0 and pos["x"] + pos["width"] <= 1280
        assert (
            pos["y"] >= report.HEADER_H
            and pos["y"] + pos["height"] <= 720 - report.FOOTER_H
        )


def test_kpi_row_one_card_per_measure() -> None:
    uc = _uc_with(
        [
            {
                "type": "kpi_row",
                "measures": ["Net Win", "Hold %", "CTR Filed"],
                "grid": [0, 0, 12, 2],
            }
        ]
    )
    cards = [v for v in _visuals(_files(uc)) if v["visual"]["visualType"] == "card"]
    assert len(cards) == 3
    xs = sorted(c["position"]["x"] for c in cards)
    assert xs == sorted(set(xs))


def test_top_n_filter_and_title() -> None:
    params, _, _ = SAMPLES["bar"]
    uc = _uc_with([{"type": "bar", "grid": G, "title": "Slowest", **params}])
    v = next(v for v in _visuals(_files(uc)) if v["name"] == "v01_bar")
    flt = v["filterConfig"]["filters"][0]
    assert flt["type"] == "TopN"
    assert flt["filter"]["From"][0]["Expression"]["Subquery"]["Query"]["Top"] == 5
    title = v["visual"]["visualContainerObjects"]["title"][0]["properties"]["text"]
    assert title["expr"]["Literal"]["Value"] == "'Slowest'"


def test_data_labels_on_bar() -> None:
    params, _, _ = SAMPLES["bar"]
    v = next(
        v
        for v in _visuals(_files(_uc_with([{"type": "bar", "grid": G, **params}])))
        if v["name"] == "v01_bar"
    )
    assert "labels" in v["visual"]["objects"]


# ----------------------------------------------------------------- theme/chrome
def test_theme_registered() -> None:
    files = _files(
        _uc_with([{"type": "card", "measure": "Net Win", "grid": G}], uc_id="va-x")
    )
    rep = json.loads(files["definition/report.json"])
    custom = rep["themeCollection"]["customTheme"]
    assert custom["type"] == "RegisteredResources"
    item = rep["resourcePackages"][1]["items"][0]
    assert item["type"] == "CustomTheme" and item["name"] == custom["name"]
    theme = json.loads(files[f"StaticResources/RegisteredResources/{custom['name']}"])
    assert theme["name"] == "VA Command Center"
    assert (
        theme["visualStyles"]["page"]["*"]["background"][0]["color"]["solid"]["color"]
        == "#0B1F3A"
    )


def test_default_theme_for_non_va() -> None:
    rep = json.loads(_files()["definition/report.json"])
    assert rep["themeCollection"]["customTheme"]["name"] == "DemoNeutral.json"


def _lum(h: str) -> float:
    h = h.lstrip("#")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a: str, b: str) -> float:
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("key", ["va", "default"])
def test_theme_text_contrast(key: str) -> None:
    st = report.THEME_STYLE[key]
    theme = json.loads((report.THEMES_DIR / st["source"]).read_text("utf-8"))
    visual_bg = theme["background"]
    for cls in theme["textClasses"].values():
        assert _contrast(cls["color"], visual_bg) >= 4.5
    for fg in (st["title"], st["subtitle"], st["footer"]):
        assert _contrast(fg, st["page"]) >= 4.5


def test_footer_and_header_on_every_page() -> None:
    uc = _uc_with(
        [{"type": "card", "measure": "Net Win", "grid": G}], uc_id="va-demo", pages=3
    )
    files = _files(uc)
    page_dirs = {
        p.split("/")[2]
        for p in files
        if p.startswith("definition/pages/") and p.count("/") > 2
    }
    assert page_dirs == {"p0", "p1", "p2"}
    for d in page_dirs:
        foot = json.loads(files[f"definition/pages/{d}/visuals/ftr_note/visual.json"])
        text = foot["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0][
            "textRuns"
        ][0]["value"]
        assert text == report.VA_FOOTER
        assert f"definition/pages/{d}/visuals/hdr_title/visual.json" in files
        assert f"definition/pages/{d}/visuals/hdr_subtitle/visual.json" in files
        assert f"definition/pages/{d}/visuals/hdr_nav/visual.json" in files
    assert report.VA_FOOTER.startswith("Demo built with synthetic data.")


def test_non_va_footer_and_single_page_has_no_navigator() -> None:
    uc = _uc_with([{"type": "card", "measure": "Net Win", "grid": G}], uc_id="casino2")
    files = _files(uc)
    foot = json.loads(files["definition/pages/p0/visuals/ftr_note/visual.json"])
    run = foot["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0][
        "textRuns"
    ][0]
    assert run["value"] == "Synthetic demo data."
    assert not any("hdr_nav" in p for p in files)


def test_no_logo_or_image_visuals() -> None:
    for v in _visuals(_files()):
        assert v["visual"]["visualType"] != "image"


# -------------------------------------------------------------- validation errors
def _bad(visual: dict) -> None:
    with pytest.raises(ManifestError):
        _uc_with([visual])


def test_validation_errors() -> None:
    _bad({"type": "sparkle", "grid": G})
    _bad({"type": "card", "measure": "Nope", "grid": G})
    _bad({"type": "bar", "x": "not_a_table.col", "y": ["Net Win"], "grid": G})
    _bad({"type": "bar", "x": f"{T}.zone", "grid": G})  # missing y
    _bad({"type": "card", "measure": "Net Win", "grid": [8, 0, 6, 2]})  # off grid
    _bad({"type": "card", "measure": "Net Win", "grid": [0, 11, 2, 2]})
    _bad({"type": "card", "measure": "Net Win", "grid": G, "bogus": 1})
    _bad({"type": "slicer", "field": f"{T}.zone", "style": "fancy", "grid": G})


def test_page_validation() -> None:
    import yaml

    raw = yaml.safe_load((manifest.USECASES_DIR / "casino.yaml").read_text("utf-8"))
    vis = [{"type": "card", "measure": "Net Win", "grid": G}]

    def attempt(pages: list) -> None:
        r = copy.deepcopy(raw)
        r["report"] = {"pages": pages}
        manifest.parse(r, "t")

    page = {"name": "a", "title": "A", "subtitle": "", "visuals": vis}
    with pytest.raises(ManifestError):
        attempt([])
    with pytest.raises(ManifestError):
        attempt([page, dict(page)])  # duplicate
    with pytest.raises(ManifestError):
        attempt([{**page, "name": "Bad Name"}])
    with pytest.raises(ManifestError):
        attempt([{**page, "name": f"p{i}"} for i in range(6)])


# ------------------------------------------------------------------ default layout
def test_all_manifests_load_and_build_default_or_spec() -> None:
    ucs = manifest.load_all()
    assert len(ucs) >= 50
    for uc in ucs:
        files = report.build_report_files(uc, MODEL_ID)
        for text in files.values():
            json.loads(text)
        spec = uc.report or report.default_spec(uc)
        assert f"definition/pages/{spec.pages[0].name}/page.json" in files
        for page in spec.pages:
            assert f"definition/pages/{page.name}/visuals/ftr_note/visual.json" in files


def test_default_layout_pages() -> None:
    # report=None: the default layout must stay covered once casino has its own report
    uc = dataclasses.replace(manifest.load_by_id("casino"), report=None)
    spec = report.default_spec(uc)
    assert [p.name for p in spec.pages] == ["overview", "explore", "details"]
    kinds = [v.type for v in spec.pages[0].visuals]
    assert kinds[0] == "kpi_row" and "line" in kinds and "table" in kinds
    assert [v.type for v in spec.pages[1].visuals] == ["decomposition_tree", "matrix"]
    types = [v["visual"]["visualType"] for v in _visuals(_files(uc))]
    assert types.count("card") == 4
    assert (
        "decompositionTreeVisual" in types
        and "pivotTable" in types
        and "tableEx" in types
    )


def _fields(vis: dict[str, Any]) -> list[tuple[str, str, str]]:
    """``(kind, table, name)`` for every field a visual projects."""
    out = []
    for state in vis["visual"].get("query", {}).get("queryState", {}).values():
        for proj in state["projections"]:
            for kind in ("Measure", "Column"):
                if kind in proj["field"]:
                    fld = proj["field"][kind]
                    entity = fld["Expression"]["SourceRef"]["Entity"]
                    out.append((kind, entity, fld["Property"]))
    return out


def _measure_tables(uc: manifest.UseCase, name: str) -> set[str]:
    """Gold tables a measure reads, following ``[Other Measure]`` references."""
    by_name = {m.name: m for m in uc.measures}
    tables: set[str] = set()
    todo, seen = [name], set()
    while todo:
        current = todo.pop()
        if current in seen:
            continue
        seen.add(current)
        expr = by_name[current].expression
        tables |= {t for t in uc.gold_tables if re.search(rf"\b{re.escape(t)}\b", expr)}
        todo += [n for n in re.findall(r"\[([^\]]+)\]", expr) if n in by_name]
    return tables


def _filtered_by(uc: manifest.UseCase, table: str) -> set[str]:
    """Tables a filter on ``table`` reaches (one side -> many side, transitively)."""
    reached, todo = {table}, [table]
    while todo:
        current = todo.pop()
        for rel in uc.relationships:
            if rel.to_table == current and rel.from_table not in reached:
                reached.add(rel.from_table)
                todo.append(rel.from_table)
    return reached


@pytest.mark.parametrize("uc", manifest.load_all(), ids=lambda uc: uc.id)
def test_visuals_use_model_fields(uc: manifest.UseCase) -> None:
    measures = {(m.table, m.name) for m in uc.measures}
    for vis in _visuals(_files(uc)):
        for kind, table, name in _fields(vis):
            if kind == "Measure":
                assert (table, name) in measures, f"{vis['name']}: {name}"
            else:
                assert table in uc.gold_tables, f"{vis['name']}: {table}.{name}"


@pytest.mark.parametrize(
    "uc", [u for u in manifest.load_all() if u.report], ids=lambda uc: uc.id
)
def test_visual_columns_filter_their_measures(uc: manifest.UseCase) -> None:
    """A column that cannot filter a measure's table repeats the grand total."""
    for vis in _visuals(_files(uc)):
        fields = _fields(vis)
        columns = {t for kind, t, _ in fields if kind == "Column"}
        for measure in [n for kind, _, n in fields if kind == "Measure"]:
            for table in columns:
                unreached = _measure_tables(uc, measure) - _filtered_by(uc, table)
                assert not unreached, (
                    f"{vis['name']}: {table} does not filter {unreached} ({measure})"
                )


def test_bound_to_model_id() -> None:
    pbir = json.loads(_files()["definition.pbir"])
    assert pbir["datasetReference"]["byConnection"]["pbiModelDatabaseName"] == MODEL_ID


def test_definition_parts_are_base64() -> None:
    parts = report.report_definition(_files())["parts"]
    assert any(p["path"] == "definition.pbir" for p in parts)


def test_title_size_shrinks_long_titles_to_one_line() -> None:
    assert report.title_size("Short title", 690) == 18
    long_title = "Ravenhaven is both the slowest center and the one with the highest backlog share"
    size = report.title_size(long_title, 690)
    assert size < 18
    assert len(long_title) * size * 0.67 <= 690 or size == 12


@pytest.mark.parametrize(("sort", "direction"), [(None, "Descending"), ("asc", "Ascending")])
def test_ranked_bars_sort_by_first_measure(sort: str | None, direction: str) -> None:
    spec = {"type": "bar", "grid": G, "x": f"{T}.zone", "y": ["Net Win"]}
    if sort:
        spec["sort"] = sort
    bar = next(v for v in _visuals(_files(_uc_with([spec]))) if v["visual"]["visualType"] == "clusteredBarChart")
    order = bar["visual"]["query"]["sortDefinition"]["sort"][0]
    assert order["direction"] == direction
    assert order["field"]["Measure"]["Property"] == "Net Win"


def test_sort_rejects_unknown_direction() -> None:
    with pytest.raises(ManifestError, match="sort must be"):
        _uc_with([{"type": "bar", "grid": G, "x": f"{T}.zone", "y": ["Net Win"], "sort": "up"}])


def test_date_axis_column_is_not_value_sorted() -> None:
    spec = {"type": "column", "grid": G, "x": f"{T}.business_date", "y": ["Net Win"]}
    col = next(v for v in _visuals(_files(_uc_with([spec]))) if v["visual"]["visualType"] == "clusteredColumnChart")
    assert "sortDefinition" not in col["visual"]["query"]


def test_subtitle_size_shrinks_long_subtitles() -> None:
    assert report.subtitle_size("Short subtitle", 690) == 11
    assert report.subtitle_size("x" * 116, 690) < 11


# ------------------------------------------------------------ state scope filters
def _state_visual(extra: dict, vtype: str = "filled_map") -> dict[str, Any]:
    params = dict(SAMPLES[vtype][0])
    uc = _uc_with([{"type": vtype, "grid": G, **params, **extra}])
    return next(v for v in _visuals(_files(uc)) if v["name"].startswith("v01_"))


def _values(v: dict[str, Any]) -> list[str]:
    cond = v["filterConfig"]["filters"][0]["filter"]["Where"][0]["Condition"]
    inner = cond.get("Not", {}).get("Expression", cond)
    return [row[0]["Literal"]["Value"] for row in inner["In"]["Values"]]


def test_states_only_map_emits_in_filter() -> None:
    v = _state_visual({"states_only": True})
    flt = v["filterConfig"]["filters"][0]
    assert flt["type"] == "Categorical"
    assert flt["field"]["Column"]["Property"] == "zone"
    cond = flt["filter"]["Where"][0]["Condition"]
    assert "In" in cond and "Not" not in cond
    vals = _values(v)
    assert "'CA'" in vals and "'DC'" in vals and "'California'" in vals
    assert "'PR'" not in vals and "'Puerto Rico'" not in vals
    assert len(vals) == 102  # 51 codes + 51 names


def test_territories_only_bar_emits_not_in_filter() -> None:
    v = _state_visual({"territories_only": True}, "bar")
    filters = v["filterConfig"]["filters"]
    # the TopN filter from the sample stays; the state filter is added first
    flt = filters[0]
    assert "Not" in flt["filter"]["Where"][0]["Condition"]
    assert any(f["type"] == "TopN" for f in filters)
    assert _values(v) == _values(_state_visual({"states_only": True}))


def test_state_filters_absent_by_default() -> None:
    assert "filterConfig" not in _state_visual({})
    assert "filterConfig" not in _state_visual({"states_only": False})


def test_state_scope_options_rejected_where_meaningless() -> None:
    for vtype in ("card", "table", "slicer", "line"):
        for key in ("states_only", "territories_only"):
            params = dict(SAMPLES[vtype][0])
            with pytest.raises(ManifestError, match="only applies"):
                _uc_with([{"type": vtype, "grid": G, **params, key: True}])
    with pytest.raises(ManifestError, match="mutually exclusive"):
        _state_visual({"states_only": True, "territories_only": True})
    with pytest.raises(ManifestError, match="true or false"):
        _state_visual({"states_only": "yes"})
