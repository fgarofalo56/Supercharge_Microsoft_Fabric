"""PBIR report engine: themed, multi-page, spec-driven reports bound to the model.

A manifest's optional ``report:`` block (see ``manifest.VISUAL_TYPES``) is turned into
PBIR 2.0 files. Without one, :func:`default_spec` derives a conservative 3-page
layout (Overview / Explore / Details) from the measures and ``visual:`` hints.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from . import fabric as f
from .manifest import (
    GRID_COLS,
    GRID_ROWS,
    MAX_KPI_CARDS,
    PageSpec,
    ReportSpec,
    UseCase,
    VisualSpec,
    split_column,
)

log = logging.getLogger(__name__)

BASE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
THEMES_DIR = Path(__file__).parent / "themes"

PAGE_W, PAGE_H = 1280, 720
MARGIN = 16
HEADER_H = 96  # band above grid row 0
FOOTER_H = 36  # band below grid row 12
GRID_Y0 = HEADER_H
GRID_H = PAGE_H - HEADER_H - FOOTER_H
GAP = 5  # inset on each side of a grid cell box

VA_FOOTER = (
    "Demo built with synthetic data. Not an official U.S. Department of Veterans "
    "Affairs system and not endorsed by VA."
)
DEFAULT_FOOTER = "Synthetic demo data."

# theme key -> palette used by the engine (header text, page, conditional formats)
THEME_STYLE: dict[str, dict[str, str]] = {
    "va": {
        "file": "VACommandCenter.json",
        "source": "va.json",
        "page": "#0B1F3A",
        "title": "#F5F7FA",
        "subtitle": "#C5D3E8",
        "footer": "#C5D3E8",
        "scale_min": "#1B3B63",
        "scale_max": "#17707E",
    },
    "default": {
        "file": "DemoNeutral.json",
        "source": "default.json",
        "page": "#F4F6F9",
        "title": "#1F2937",
        "subtitle": "#4B5563",
        "footer": "#4B5563",
        "scale_min": "#E8F1F6",
        "scale_max": "#7FBFD0",
    },
}


def report_name(uc: UseCase) -> str:
    return f"{uc.id}_report"


def footer_text(uc: UseCase) -> str:
    return VA_FOOTER if uc.id.startswith("va-") else DEFAULT_FOOTER


# ------------------------------------------------------------------ PBIR atoms
def _lit(v: Any) -> dict[str, Any]:
    """A PBIR literal expression for a bool, number or string."""
    if isinstance(v, bool):
        val = "true" if v else "false"
    elif isinstance(v, (int, float)):
        val = f"{v}D"
    else:
        val = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": val}}}


def _field(kind: str, table: str, prop: str) -> dict[str, Any]:
    return {
        kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop},
    }


def _projection(kind: str, table: str, prop: str) -> dict[str, Any]:
    return {"field": _field(kind, table, prop), "queryRef": f"{table}.{prop}"}


def _visual(
    name: str,
    vtype: str,
    pos: tuple[int, int, int, int],
    roles: dict[str, list[dict[str, Any]]] | None = None,
    *,
    z: int = 0,
    objects: dict[str, Any] | None = None,
    title: str | None = None,
    filters: list[dict[str, Any]] | None = None,
    container: dict[str, Any] | None = None,
    sort: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    x, y, w, h = pos
    vis: dict[str, Any] = {"visualType": vtype}
    if roles:
        vis["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
        if sort:
            vis["query"]["sortDefinition"] = {"sort": sort, "isDefaultSort": False}
    if objects:
        vis["objects"] = objects
    vco: dict[str, Any] = dict(container or {})
    if title:
        vco["title"] = [{"properties": {"show": _lit(True), "text": _lit(title)}}]
    if vco:
        vis["visualContainerObjects"] = vco
    vis["drillFilterOtherVisuals"] = True
    out: dict[str, Any] = {
        "$schema": f"{BASE}/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h},
        "visual": vis,
    }
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


def title_size(text: str, width: int) -> float:
    """Largest header font (18pt down to 12pt) that keeps ``text`` on one line.

    Bold Segoe at N pt averages about 0.67*N px per character (measured on a live render).
    """
    for size in (18, 16, 14, 13, 12):
        if len(text) * size * 0.67 <= width:
            return size
    return 12


def subtitle_size(text: str, width: int) -> float:
    """Largest subtitle font (11pt down to 9pt) that keeps ``text`` on one line.

    Regular Segoe at N pt averages about 0.6*N px per character (104 characters at
    11pt fit 690px on a live render; 116 did not).
    """
    for size in (11, 10, 9):
        if len(text) * size * 0.6 <= width:
            return size
    return 9


def _textbox(
    name: str,
    pos: tuple[int, int, int, int],
    text: str,
    *,
    size: float,
    color: str,
    bold: bool = False,
    z: int = 0,
) -> dict[str, Any]:
    style: dict[str, Any] = {"fontSize": f"{size:g}pt", "color": color}
    if bold:
        style["fontWeight"] = "bold"
    paragraphs = [
        {"textRuns": [{"value": line, "textStyle": style}]}
        for line in (text.split("\n") or [""])
    ]
    return _visual(
        name,
        "textbox",
        pos,
        z=z,
        objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
        container=_PLAIN_CONTAINER,
    )


# Header and footer text sits directly on the page: no card background, border,
# shadow or padding (those clipped the title in the first live render).
_PLAIN_CONTAINER: dict[str, Any] = {
    "background": [{"properties": {"show": _lit(False)}}],
    "border": [{"properties": {"show": _lit(False)}}],
    "dropShadow": [{"properties": {"show": _lit(False)}}],
    "padding": [
        {
            "properties": {
                "top": _lit(0),
                "bottom": _lit(0),
                "left": _lit(0),
                "right": _lit(0),
            }
        }
    ],
}

# KPI cards: big callout value, small category label (theme defaults rendered
# the label larger than the value).
_CARD_OBJECTS: dict[str, Any] = {
    "labels": [{"properties": {"fontSize": _lit(26)}}],
    "categoryLabels": [{"properties": {"show": _lit(True), "fontSize": _lit(11)}}],
}


# ---------------------------------------------------------------- layout maths
def _box(grid: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """12x12 grid box -> pixel (x, y, w, h) inside the content band."""
    col, row, w, h = grid
    cw = (PAGE_W - 2 * MARGIN) / GRID_COLS
    rh = GRID_H / GRID_ROWS
    return (
        round(MARGIN + col * cw + GAP),
        round(GRID_Y0 + row * rh + GAP),
        round(w * cw - 2 * GAP),
        round(h * rh - 2 * GAP),
    )


# ---------------------------------------------------------------- spec -> PBIR
_CARTESIAN = {
    "line": "lineChart",
    "area": "areaChart",
    "column": "clusteredColumnChart",
    "bar": "clusteredBarChart",
    "stacked_column": "columnChart",
    "ribbon": "ribbonChart",
    "waterfall": "waterfallChart",
    "funnel": "funnel",
}
_AXIS_TITLE_OFF = {"line", "area", "column", "bar", "stacked_column", "ribbon", "combo"}
_DATA_LABELS = {"column", "bar", "stacked_column", "donut"}
_TOPN = {"bar", "column", "line", "area", "stacked_column", "ribbon"}


class _Ctx:
    def __init__(self, uc: UseCase, style: dict[str, str]) -> None:
        self.uc = uc
        self.style = style
        self.measure_table = {m.name: m.table for m in uc.measures}

    def measure(self, name: str) -> dict[str, Any]:
        return _projection("Measure", self.measure_table[name], name)

    def column(self, ref: str) -> dict[str, Any]:
        t, c = split_column(ref)
        return _projection("Column", t, c)

    def any(self, ref: str) -> dict[str, Any]:
        return self.measure(ref) if ref in self.measure_table else self.column(ref)

    def measures(self, names: list[str]) -> list[dict[str, Any]]:
        return [self.measure(n) for n in names]


def _top_n_filter(ctx: _Ctx, col_ref: str, measure: str, n: int) -> dict[str, Any]:
    """Visual-level TopN filter on ``col_ref`` ordered by ``measure`` (descending)."""
    ct, cp = split_column(col_ref)
    mt = ctx.measure_table[measure]
    sources: list[dict[str, Any]] = [{"Name": "c", "Entity": ct, "Type": 0}]
    m_alias = "c"
    if mt != ct:
        sources.append({"Name": "m", "Entity": mt, "Type": 0})
        m_alias = "m"
    col_expr = {
        "Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cp}
    }
    return {
        "name": "topn_" + re.sub(r"\W", "_", cp)[:40],
        "field": _field("Column", ct, cp),
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {
                    "Name": "subquery",
                    "Expression": {
                        "Subquery": {
                            "Query": {
                                "Version": 2,
                                "From": sources,
                                "Select": [{**col_expr, "Name": "field"}],
                                "OrderBy": [
                                    {
                                        "Direction": 2,
                                        "Expression": {
                                            "Measure": {
                                                "Expression": {
                                                    "SourceRef": {"Source": m_alias}
                                                },
                                                "Property": measure,
                                            }
                                        },
                                    }
                                ],
                                "Top": n,
                            }
                        }
                    },
                    "Type": 2,
                },
                {"Name": "c", "Entity": ct, "Type": 0},
            ],
            "Where": [
                {
                    "Condition": {
                        "In": {
                            "Expressions": [col_expr],
                            "Table": {"SourceRef": {"Source": "subquery"}},
                        }
                    }
                }
            ],
        },
        "howCreated": "User",
    }


_STATE_CODES = [
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
]
_STATE_NAMES = [
    "Alabama",
    "Alaska",
    "Arizona",
    "Arkansas",
    "California",
    "Colorado",
    "Connecticut",
    "Delaware",
    "District of Columbia",
    "Florida",
    "Georgia",
    "Hawaii",
    "Idaho",
    "Illinois",
    "Indiana",
    "Iowa",
    "Kansas",
    "Kentucky",
    "Louisiana",
    "Maine",
    "Maryland",
    "Massachusetts",
    "Michigan",
    "Minnesota",
    "Mississippi",
    "Missouri",
    "Montana",
    "Nebraska",
    "Nevada",
    "New Hampshire",
    "New Jersey",
    "New Mexico",
    "New York",
    "North Carolina",
    "North Dakota",
    "Ohio",
    "Oklahoma",
    "Oregon",
    "Pennsylvania",
    "Rhode Island",
    "South Carolina",
    "South Dakota",
    "Tennessee",
    "Texas",
    "Utah",
    "Vermont",
    "Virginia",
    "Washington",
    "West Virginia",
    "Wisconsin",
    "Wyoming",
]
# 50 states + DC, as two-letter codes and as full names (a column holds one or the other).
STATE_VALUES: tuple[str, ...] = (*_STATE_CODES, *_STATE_NAMES)


def _states_filter(col_ref: str, *, territories: bool) -> dict[str, Any]:
    """Visual-level categorical filter on the state column.

    ``territories=False`` keeps only the 50 states and DC (``In``). ``True`` keeps
    everything else (``Not In`` the same list), so unexpected codes show up in the
    territory visual and nothing is silently hidden.
    """
    ct, cp = split_column(col_ref)
    cond: dict[str, Any] = {
        "In": {
            "Expressions": [
                {
                    "Column": {
                        "Expression": {"SourceRef": {"Source": "c"}},
                        "Property": cp,
                    }
                }
            ],
            "Values": [[_lit(v)["expr"]] for v in STATE_VALUES],
        }
    }
    if territories:
        cond = {"Not": {"Expression": cond}}
    return {
        "name": ("territories_" if territories else "states_")
        + re.sub(r"\W", "_", cp)[:40],
        "field": _field("Column", ct, cp),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "c", "Entity": ct, "Type": 0}],
            "Where": [{"Condition": cond}],
        },
        "howCreated": "User",
    }


def _state_scope_filters(spec: VisualSpec) -> list[dict[str, Any]]:
    p = spec.params
    col = p.get("location") or p.get("x")
    if not col:
        return []
    if p.get("states_only"):
        return [_states_filter(col, territories=False)]
    if p.get("territories_only"):
        return [_states_filter(col, territories=True)]
    return []


def _color_scale_objects(ctx: _Ctx, measures: list[str]) -> list[dict[str, Any]]:
    """Gradient background formatting for the given measure columns."""
    out = []
    for m in measures:
        t = ctx.measure_table[m]
        out.append(
            {
                "properties": {
                    "backColor": {
                        "solid": {
                            "color": {
                                "expr": {
                                    "FillRule": {
                                        "Input": _field("Measure", t, m),
                                        "FillRule": {
                                            "linearGradient2": {
                                                "min": {
                                                    "color": {
                                                        "Literal": {
                                                            "Value": f"'{ctx.style['scale_min']}'"
                                                        }
                                                    }
                                                },
                                                "max": {
                                                    "color": {
                                                        "Literal": {
                                                            "Value": f"'{ctx.style['scale_max']}'"
                                                        }
                                                    }
                                                },
                                                "nullColoringStrategy": {
                                                    "strategy": {
                                                        "Literal": {
                                                            "Value": "'noColor'"
                                                        }
                                                    }
                                                },
                                            }
                                        },
                                    }
                                }
                            }
                        }
                    }
                },
                "selector": {
                    "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                    "metadata": f"{t}.{m}",
                },
            }
        )
    return out


def _build_one(
    ctx: _Ctx, spec: VisualSpec, name: str, z: int
) -> list[tuple[str, dict[str, Any]]]:
    """PBIR visual containers for one spec (``kpi_row`` expands to several)."""
    p = spec.params
    t = spec.type
    pos = _box(spec.grid)
    objects: dict[str, Any] = {}
    filters: list[dict[str, Any]] = _state_scope_filters(spec)
    roles: dict[str, list[dict[str, Any]]] = {}
    sort: list[dict[str, Any]] | None = None
    vtype = t

    if t == "kpi_row":
        ms = p["measures"]
        x, y, w, h = pos
        slot = (w + 2 * GAP) / len(ms)
        out = []
        for i, m in enumerate(ms):
            cx = round(x - GAP + i * slot + GAP)
            cw = round(slot - 2 * GAP)
            out.append(
                (
                    f"{name}_{i + 1}",
                    _visual(
                        f"{name}_{i + 1}",
                        "card",
                        (cx, y, cw, h),
                        {"Values": [ctx.measure(m)]},
                        z=z + i,
                        objects=_CARD_OBJECTS,
                    ),
                )
            )
        return out
    if t == "card":
        vtype, roles = "card", {"Values": [ctx.measure(p["measure"])]}
        objects.update(_CARD_OBJECTS)
    elif t in _CARTESIAN or t == "donut" or t == "treemap":
        cat = ctx.column(p["x"])
        ys = ctx.measures(p["y"])
        single = t in ("donut", "treemap", "waterfall", "funnel")
        ys = ys[:1] if single else ys
        if t == "treemap":
            vtype, roles = "treemap", {"Group": [cat], "Values": ys}
        elif t == "donut":
            vtype, roles = "donutChart", {"Category": [cat], "Y": ys}
        else:
            vtype = _CARTESIAN[t]
            roles = {"Category": [cat], "Y": ys}
            if t in ("bar", "column", "stacked_column") and not _looks_like(
                p["x"].split(".", 1)[-1], _DATE_WORDS
            ):
                direction = "Ascending" if p.get("sort") == "asc" else "Descending"
                sort = [{"field": ys[0]["field"], "direction": direction}]
            if "legend" in p and not single:
                roles["Series"] = [ctx.column(p["legend"])]
        if "legend" in p:
            objects["legend"] = [
                {"properties": {"show": _lit(True), "position": _lit("Bottom")}}
            ]
        if "small_multiples" in p:
            log.warning(
                "report visual %s: small_multiples ignored (role name unverified)", name
            )
        if "top_n" in p:
            if t in _TOPN:
                filters.append(_top_n_filter(ctx, p["x"], p["y"][0], p["top_n"]))
            else:
                log.warning("report visual %s: top_n not supported on %s", name, t)
    elif t == "combo":
        vtype = "lineClusteredColumnComboChart"
        roles = {
            "Category": [ctx.column(p["x"])],
            "Y": ctx.measures(p["columns"]),
            "Y2": ctx.measures(p["lines"]),
        }
        if "legend" in p:
            roles["Series"] = [ctx.column(p["legend"])]
            objects["legend"] = [{"properties": {"show": _lit(True)}}]
    elif t == "scatter":
        vtype = "scatterChart"
        roles = {
            "Category": [ctx.column(p["details"])],
            "X": [ctx.measure(p["x"])],
            "Y": [ctx.measure(p["y"])],
        }
        if "size" in p:
            roles["Size"] = [ctx.measure(p["size"])]
        if "legend" in p:
            roles["Series"] = [ctx.column(p["legend"])]
            objects["legend"] = [{"properties": {"show": _lit(True)}}]
    elif t == "gauge":
        vtype = "gauge"
        roles = {"Y": [ctx.measure(p["value"])]}
        if "target" in p:
            roles["TargetValue"] = [ctx.measure(p["target"])]
        axis: dict[str, Any] = {}
        for key, role in (("min", "MinValue"), ("max", "MaxValue")):
            if key not in p:
                continue
            if isinstance(p[key], str):
                roles[role] = [ctx.measure(p[key])]
            else:
                axis[key] = _lit(p[key])
        if axis:
            objects["axis"] = [{"properties": axis}]
    elif t in ("filled_map", "map"):
        # Azure Maps: zooms to the data (the legacy Bing filledMap rendered a world
        # view in exports) and is the current Power BI map visual. Bubbles sized by value.
        vtype = "azureMap"
        roles = {
            "Category": [ctx.column(p["location"])],
            "Size": [ctx.measure(p["value"])],
        }
        if "tooltips" in p:
            roles["Tooltips"] = ctx.measures(p["tooltips"])
    elif t == "decomposition_tree":
        vtype = "decompositionTreeVisual"
        roles = {
            "Analyze": [ctx.measure(p["analyze"])],
            "ExplainBy": [ctx.column(c) for c in p["explain_by"]],
        }
    elif t == "key_influencers":
        vtype = "keyDriversVisual"
        roles = {
            "Target": [ctx.any(p["target"])],
            "ExplainBy": [ctx.column(c) for c in p["explain_by"]],
        }
    elif t == "table":
        vtype = "tableEx"
        roles = {"Values": [ctx.any(c) for c in p["columns"]]}
        if "data_bars" in p:
            log.warning("report visual %s: data_bars ignored (shape unverified)", name)
        if "color_scale" in p:
            objects["values"] = _color_scale_objects(ctx, p["color_scale"])
    elif t == "matrix":
        vtype = "pivotTable"
        roles = {
            "Rows": [ctx.column(c) for c in p["rows"]],
            "Values": ctx.measures(p["values"]),
        }
        if "columns" in p:
            roles["Columns"] = [ctx.column(c) for c in p["columns"]]
        if "color_scale" in p:
            objects["values"] = _color_scale_objects(ctx, p["color_scale"])
    elif t == "slicer":
        vtype = "slicer"
        roles = {"Values": [ctx.column(p["field"])]}
        style = p.get("style", "list")
        if style == "dropdown":
            objects["data"] = [{"properties": {"mode": _lit("Dropdown")}}]
        elif style == "tile":
            log.warning("report visual %s: slicer style 'tile' -> list", name)
    elif t == "text":
        body = _textbox(
            name,
            pos,
            p["text"],
            size=p.get("size", 14),
            color=ctx.style["title"],
            z=z,
        )
        return [(name, body)]

    if t in _AXIS_TITLE_OFF:
        for axis_obj in ("categoryAxis", "valueAxis"):
            objects[axis_obj] = [{"properties": {"showAxisTitle": _lit(False)}}]
    if t in _DATA_LABELS:
        objects["labels"] = [{"properties": {"show": _lit(True)}}]
    return [
        (
            name,
            _visual(
                name,
                vtype,
                pos,
                roles,
                z=z,
                objects=objects or None,
                title=spec.title,
                filters=filters or None,
                sort=sort,
            ),
        )
    ]


def _page_files(ctx: _Ctx, page: PageSpec, all_pages: list[PageSpec]) -> dict[str, str]:
    st = ctx.style
    base = f"definition/pages/{page.name}"
    nav = len(all_pages) >= 2
    title_w = 690 if nav else PAGE_W - 2 * MARGIN
    visuals: dict[str, dict[str, Any]] = {
        "hdr_title": _textbox(
            "hdr_title",
            (MARGIN, 8, title_w, 46),
            page.title,
            size=title_size(page.title, title_w),
            color=st["title"],
            bold=True,
        ),
        "hdr_subtitle": _textbox(
            "hdr_subtitle",
            (MARGIN, 54, title_w, 40),  # room for descenders: 30 px clipped at 11 pt
            page.subtitle,
            size=subtitle_size(page.subtitle, title_w),
            color=st["subtitle"],
        ),
        "ftr_note": _textbox(
            "ftr_note",
            (MARGIN, PAGE_H - FOOTER_H, PAGE_W - 2 * MARGIN, FOOTER_H),
            footer_text(ctx.uc),
            size=9,
            color=st["footer"],
        ),
    }
    if nav:
        visuals["hdr_nav"] = _visual(
            "hdr_nav", "pageNavigator", (730, 16, PAGE_W - MARGIN - 730, 48)
        )
    for i, spec in enumerate(page.visuals, start=1):
        for n, v in _build_one(ctx, spec, f"v{i:02d}_{spec.type}", 10 * i):
            visuals[n] = v

    files = {
        f"{base}/page.json": json.dumps(
            {
                "$schema": f"{BASE}/page/2.0.0/schema.json",
                "name": page.name,
                "displayName": page.name.replace("_", " ").title(),
                "displayOption": "FitToPage",
                "height": PAGE_H,
                "width": PAGE_W,
                "objects": {
                    "background": [
                        {
                            "properties": {
                                "color": {"solid": {"color": _lit(st["page"])}},
                                "transparency": _lit(0),
                            }
                        }
                    ],
                    "outspace": [
                        {
                            "properties": {
                                "color": {"solid": {"color": _lit(st["page"])}},
                                "transparency": _lit(0),
                            }
                        }
                    ],
                },
            },
            indent=2,
        )
    }
    for name, vis in visuals.items():
        files[f"{base}/visuals/{name}/visual.json"] = json.dumps(vis, indent=2)
    return files


# -------------------------------------------------------------- default layout
_DATE_WORDS = ("date", "month", "week", "quarter", "year", "period", "day")
_CATEGORY_WORDS = (
    "zone", "type", "category", "status", "region", "state", "center", "name",
    "class", "level", "tier", "group", "segment", "dept", "department", "agency",
    "network", "program", "kind", "channel", "district", "facility", "branch",
)  # fmt: skip


def _looks_like(col: str, words: tuple[str, ...]) -> bool:
    parts = col.lower().split("_")
    return any(w in parts or col.lower().endswith(w) for w in words)


def default_spec(uc: UseCase) -> ReportSpec:
    """Conservative 3-page layout from measures and ``visual:`` hints only."""
    ms = [m.name for m in uc.measures]
    v = uc.visual
    value = v.value_measure if v and v.value_measure in ms else ms[0]
    theme = "va" if uc.id.startswith("va-") else "default"
    kpis = ms[:MAX_KPI_CARDS]
    overview: list[VisualSpec] = [
        VisualSpec("kpi_row", (0, 0, 12, 2), None, {"measures": kpis})
    ]
    explore: list[VisualSpec] = []
    details: list[VisualSpec] = []

    if v:
        t = v.category_table
        cols = [c for c in v.table_columns]
        cat = f"{t}.{v.category_column}"
        date_col = next(
            (c for c in [v.category_column, *cols] if _looks_like(c, _DATE_WORDS)), None
        )
        if date_col:
            overview.append(
                VisualSpec(
                    "line",
                    (0, 2, 7, 5),
                    f"{value} trend",
                    {"x": f"{t}.{date_col}", "y": [value]},
                )
            )
        else:
            overview.append(
                VisualSpec(
                    "column",
                    (0, 2, 7, 5),
                    f"{value} by {v.category_column}",
                    {"x": cat, "y": [value]},
                )
            )
        overview.append(
            VisualSpec(
                "bar",
                (7, 2, 5, 5),
                f"{value} by {v.category_column}",
                {"x": cat, "y": [value]},
            )
        )
        tcols = [f"{t}.{c}" for c in cols[:6]]
        overview.append(
            VisualSpec("table", (0, 7, 12, 5), "Detail", {"columns": [*tcols, value]})
        )
        cats = [cat]
        for c in cols:
            ref = f"{t}.{c}"
            if (
                ref not in cats
                and _looks_like(c, _CATEGORY_WORDS)
                and not _looks_like(c, _DATE_WORDS)
            ):
                cats.append(ref)
        cats = cats[:5]
        explore.append(
            VisualSpec(
                "decomposition_tree",
                (0, 0, 7, 12),
                f"What drives {value}",
                {"analyze": value, "explain_by": cats},
            )
        )
        explore.append(
            VisualSpec(
                "matrix",
                (7, 0, 5, 12),
                f"{value} by {v.category_column}",
                {"rows": [cat], "values": ms[:3]},
            )
        )
        details.append(
            VisualSpec(
                "table",
                (0, 0, 12, 12),
                "All records",
                {"columns": [*[f"{t}.{c}" for c in cols[:8]], *ms[:3]]},
            )
        )
    else:
        overview.append(
            VisualSpec("table", (0, 2, 12, 10), "Measures", {"columns": ms[:8]})
        )
        explore.append(
            VisualSpec("table", (0, 0, 12, 12), "Measures", {"columns": ms[:8]})
        )
        details.append(
            VisualSpec("table", (0, 0, 12, 12), "Measures", {"columns": ms[:8]})
        )

    return ReportSpec(
        theme,
        [
            PageSpec("overview", uc.title, "Key measures at a glance (synthetic data)", overview),
            PageSpec("explore", f"Explore: {uc.title}", "Break the headline measure down by category", explore),
            PageSpec("details", f"Details: {uc.title}", "Row-level view of the underlying gold data", details),
        ],
    )  # fmt: skip


# ---------------------------------------------------------------------- build
def build_report_files(uc: UseCase, model_id: str) -> dict[str, str]:
    """Return ``{path: json text}`` for the report definition, bound to ``model_id``."""
    spec = uc.report or default_spec(uc)
    style = THEME_STYLE[spec.theme]
    ctx = _Ctx(uc, style)
    theme_file = f"StaticResources/RegisteredResources/{style['file']}"

    files: dict[str, str] = {
        "definition.pbir": json.dumps(
            {
                "version": "4.0",
                "datasetReference": {
                    "byConnection": {
                        "connectionString": None,
                        "pbiServiceModelId": None,
                        "pbiModelVirtualServerName": "sobe_wowvirtualserver",
                        "pbiModelDatabaseName": model_id,
                        "name": "EntityDataSource",
                        "connectionType": "pbiServiceXmlaStyleLive",
                    }
                },
            },
            indent=2,
        ),
        "definition/version.json": json.dumps(
            {
                "$schema": f"{BASE}/versionMetadata/1.0.0/schema.json",
                "version": "2.0.0",
            },
            indent=2,
        ),
        "definition/report.json": json.dumps(
            {
                "$schema": f"{BASE}/report/2.0.0/schema.json",
                "themeCollection": {
                    "baseTheme": {
                        "name": "CY24SU10",
                        "reportVersionAtImport": "5.59",
                        "type": "SharedResources",
                    },
                    "customTheme": {
                        "name": style["file"],
                        "reportVersionAtImport": "5.59",
                        "type": "RegisteredResources",
                    },
                },
                "resourcePackages": [
                    {
                        "name": "SharedResources",
                        "type": "SharedResources",
                        "items": [
                            {
                                "name": "CY24SU10",
                                "path": "BaseThemes/CY24SU10.json",
                                "type": "BaseTheme",
                            }
                        ],
                    },
                    {
                        "name": "RegisteredResources",
                        "type": "RegisteredResources",
                        "items": [
                            {
                                "name": style["file"],
                                "path": style["file"],
                                "type": "CustomTheme",
                            }
                        ],
                    },
                ],
            },
            indent=2,
        ),
        theme_file: (THEMES_DIR / style["source"]).read_text(encoding="utf-8"),
        "definition/pages/pages.json": json.dumps(
            {
                "$schema": f"{BASE}/pagesMetadata/1.0.0/schema.json",
                "pageOrder": [p.name for p in spec.pages],
                "activePageName": spec.pages[0].name,
            },
            indent=2,
        ),
    }
    for page in spec.pages:
        files.update(_page_files(ctx, page, spec.pages))
    return files


def report_definition(files: dict[str, str]) -> dict[str, Any]:
    return {"parts": [f.part(p, t) for p, t in files.items()]}


def deploy_report(ws: str, uc: UseCase, model_id: str) -> str:
    return f.ensure_item(
        ws,
        report_name(uc),
        "Report",
        report_definition(build_report_files(uc, model_id)),
        f"Report for {uc.title}",
    )
