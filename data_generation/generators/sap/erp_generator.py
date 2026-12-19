"""SAP ERP shaped sales and finance tables for the SAP-to-Fabric migration demo.

``build_sap_erp`` returns twelve frames keyed by their bronze file stem. The
tables and field names follow SAP's: T001 (company codes), TVKO (sales
organisations), MARA (materials), KNA1 (customers), VBAK/VBAP (sales order
header/item), VBRK/VBRP (billing header/item), BKPF/BSEG (accounting document
header/line), TCURR (exchange rates) and a financial-statement-version style GL
hierarchy. Every company, customer, material and city is invented.

Conventions
-----------
* Dates are 'YYYYMMDD' strings, as an SAP extract delivers them (``AUDAT``,
  ``FKDAT``, ``BUDAT``). ``GDATU`` in TCURR is SAP's inverted date,
  ``str(99999999 - int(valid_from))``.
* Keys are zero-padded text: ``MATNR`` 18 chars, ``KUNNR`` and ``HKONT`` 10,
  ``VBELN``/``BELNR`` 10, ``POSNR`` 6.
* Amounts are positive floats rounded to the currency's decimals (JPY 0, others
  2). ``DMBTR`` (local) equals ``WRBTR`` (document) because each sales org bills
  in its company-code currency. ``SHKZG`` carries the sign ('S' debit, 'H' credit).
* TCURR quotations are mixed on purpose, like SAP: EUR direct, GBP indirect
  (negative ``UKURS``), JPY direct with ``FFACT`` 100. Use :func:`convert_amount`.
* The GL hierarchy has three levels; the level-3 nodes are the leaves and each
  carries one ``HKONT``. Service revenue is its own leaf (``REVS``).
* Seeded runs are deterministic: the same seed and dates give identical frames.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

from ..base_generator import BaseGenerator

Frames = dict[str, pd.DataFrame]

# BUKRS -> (BUTXT, WAERS, LAND1)
COMPANY_CODES: dict[str, tuple[str, str, str]] = {
    "1000": ("Halvorne Flow Technologies Inc.", "USD", "US"),
    "2000": ("Halvorne Flow Technologies GmbH", "EUR", "DE"),
    "3000": ("Halvorne Flow Technologies Ltd", "GBP", "GB"),
    "4000": ("Halvorne Flow Technologies K.K.", "JPY", "JP"),
}
# VKORG -> (VTEXT, BUKRS)
SALES_ORGS: dict[str, tuple[str, str]] = {
    "1010": ("Sales Org North America", "1000"),
    "2010": ("Sales Org Europe Central", "2000"),
    "3010": ("Sales Org United Kingdom", "3000"),
    "4010": ("Sales Org Japan", "4000"),
}
_ORG_WEIGHTS = {"1010": 0.40, "2010": 0.30, "3010": 0.15, "4010": 0.15}

_REV_PRODUCTS = "0000800000"
_REV_SERVICES = "0000810000"
# MATKL -> material type, unit, USD unit price range, quantity range,
#          order-mix weight, cost-of-sales ratio
MATERIAL_GROUPS: dict[str, dict[str, Any]] = {
    "ZPUMPS": {"mtart": "FERT", "meins": "EA", "price": (1800, 9000), "qty": (1, 7), "w": 0.16, "cost": 0.62},
    "ZVALVES": {"mtart": "FERT", "meins": "EA", "price": (250, 1800), "qty": (2, 21), "w": 0.18, "cost": 0.64},
    "ZSENSORS": {"mtart": "FERT", "meins": "EA", "price": (60, 600), "qty": (5, 51), "w": 0.17, "cost": 0.60},
    "ZDRIVES": {"mtart": "FERT", "meins": "EA", "price": (1200, 7000), "qty": (1, 6), "w": 0.14, "cost": 0.66},
    "ZSEALS": {"mtart": "HAWA", "meins": "EA", "price": (8, 90), "qty": (20, 301), "w": 0.15, "cost": 0.58},
    "ZSPARES": {"mtart": "HAWA", "meins": "EA", "price": (15, 300), "qty": (5, 101), "w": 0.12, "cost": 0.55},
    "ZSERVICE": {"mtart": "DIEN", "meins": "H", "price": (90, 180), "qty": (8, 81), "w": 0.08, "cost": 0.50},
}  # fmt: skip
_GROUP_NOUNS = {
    "ZPUMPS": ["Centrifugal pump", "Gear pump", "Diaphragm pump", "Booster pump"],
    "ZVALVES": ["Ball valve", "Gate valve", "Check valve", "Control valve"],
    "ZSENSORS": ["Pressure sensor", "Flow sensor", "Level sensor", "Temperature probe"],
    "ZDRIVES": ["Variable drive", "Motor drive", "Soft starter", "Servo drive"],
    "ZSEALS": ["Shaft seal", "Gasket set", "O-ring kit", "Packing ring"],
    "ZSPARES": ["Impeller", "Bearing kit", "Coupling", "Wear plate"],
    "ZSERVICE": ["Commissioning", "Field repair", "Inspection", "Retrofit labour"],
}

# GL accounts (HKONT)
ACC_CASH = "0000100000"
ACC_RECEIVABLES = "0000140000"
ACC_PAYABLES = "0000160000"
ACC_INVENTORY = "0000300000"
ACC_COGS = "0000500000"
ACC_PERSONNEL = "0000620000"
ACC_SELLING = "0000640000"
ACC_ADMIN = "0000660000"

# node_id, parent, text, level, HKONT (leaves only)
_HIERARCHY: list[tuple[str, str | None, str, int, str | None]] = [
    ("PL", None, "Operating profit", 1, None),
    ("BS", None, "Balance sheet", 1, None),
    ("GM", "PL", "Gross margin", 2, None),
    ("OPEX", "PL", "Operating expenses", 2, None),
    ("ASSETS", "BS", "Assets", 2, None),
    ("LIAB", "BS", "Liabilities", 2, None),
    ("REV", "GM", "Revenue", 3, _REV_PRODUCTS),
    ("REVS", "GM", "Service revenue", 3, _REV_SERVICES),
    ("COGS", "GM", "Cost of sales", 3, ACC_COGS),
    ("PERS", "OPEX", "Personnel", 3, ACC_PERSONNEL),
    ("SELL", "OPEX", "Selling and distribution", 3, ACC_SELLING),
    ("ADMIN", "OPEX", "General and administration", 3, ACC_ADMIN),
    ("REC", "ASSETS", "Receivables", 3, ACC_RECEIVABLES),
    ("CASH", "ASSETS", "Cash and bank", 3, ACC_CASH),
    ("INV", "ASSETS", "Inventory", 3, ACC_INVENTORY),
    ("PAY", "LIAB", "Payables", 3, ACC_PAYABLES),
]
HIERARCHY_LEAVES: dict[str, str] = {n: h for n, _, _, _, h in _HIERARCHY if h}

# Opex per month as a share of that company's billed revenue, split by account.
_OPEX_RATIO = 0.22
_OPEX_SPLIT = ((ACC_PERSONNEL, 0.50), (ACC_SELLING, 0.20), (ACC_ADMIN, 0.30))

_NAME_A = [
    "Halvorne", "Brindlecross", "Tessmoor", "Kovanta", "Ravenhollow", "Ostrelle",
    "Wexmere", "Dunmarrow", "Pellacourt", "Ixley", "Marrowgate", "Quillfeather",
    "Sablethorn", "Veridane", "Lorrimer", "Callowfen",
]  # fmt: skip
_NAME_B = [
    "Industrial", "Fluid Systems", "Process Group", "Engineering", "Mechanical",
    "Works", "Holdings", "Utilities", "Water Services", "Marine Supply",
]  # fmt: skip
_CITIES = {
    "US": ["Columbus", "Dayton", "Tulsa", "Omaha", "Raleigh", "Toledo", "Boise"],
    "DE": ["Essen", "Kassel", "Ulm", "Bremen", "Mainz", "Erfurt", "Hagen"],
    "GB": ["Leeds", "Derby", "Bolton", "Exeter", "Hull", "Preston", "Slough"],
    "JP": ["Nagoya", "Sendai", "Niigata", "Kobe", "Okayama", "Shizuoka", "Kumamoto"],
}
_CCY_DECIMALS = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0}
_ITEM_COUNT_P = [0.5, 0.3, 0.2]  # 1, 2 or 3 items per order


# --------------------------------------------------------------------------
# Pure helpers
# --------------------------------------------------------------------------


def invert_date(yyyymmdd: str) -> str:
    """SAP's inverted date for TCURR.GDATU: ``99999999 - YYYYMMDD`` as 8 chars."""
    return str(99999999 - int(yyyymmdd))


def uninvert_date(gdatu: str) -> str:
    """Inverse of :func:`invert_date`."""
    return f"{99999999 - int(gdatu):08d}"


def convert_amount(amount: float, ukurs: float, ffact: float, tfact: float) -> float:
    """Convert with an SAP TCURR row.

    ``rate = ukurs`` when positive (direct quotation), else ``1 / abs(ukurs)``
    (indirect); ``result = amount * rate * tfact / ffact``.
    """
    rate = ukurs if ukurs > 0 else 1 / abs(ukurs)
    return amount * rate * tfact / ffact


def rate_in_force(
    tcurr: pd.DataFrame,
    fcurr: str,
    yyyymmdd: str,
    kurst: str = "M",
    to_ccy: str = "USD",
) -> tuple[float, float, float]:
    """``(UKURS, FFACT, TFACT)`` of the row with the latest valid-from <= date."""
    rows = tcurr[
        (tcurr["KURST"] == kurst)
        & (tcurr["FCURR"] == fcurr)
        & (tcurr["TCURR"] == to_ccy)
    ]
    valid_from = rows["GDATU"].map(uninvert_date)
    eligible = rows[valid_from <= yyyymmdd]
    if eligible.empty:
        raise ValueError(f"no {fcurr}->{to_ccy} rate valid on {yyyymmdd}")
    best = valid_from[eligible.index].idxmax()
    return (
        _f(eligible.at[best, "UKURS"]),
        _f(eligible.at[best, "FFACT"]),
        _f(eligible.at[best, "TFACT"]),
    )


def _f(value: Any) -> float:
    return float(value)


def _ymd(d: date) -> str:
    return d.strftime("%Y%m%d")


def _add_months(d: date, months: int) -> date:
    idx = d.year * 12 + (d.month - 1) + months
    return date(idx // 12, idx % 12 + 1, 1)


def _month_end(d: date) -> date:
    return _add_months(d, 1) - timedelta(days=1)


def _pad(width: int, value: int) -> str:
    return f"{value:0{width}d}"


# --------------------------------------------------------------------------
# Generator
# --------------------------------------------------------------------------


class SapErpGenerator(BaseGenerator):
    """Builds the twelve SAP-shaped bronze tables.

    ``num_items`` is the target number of sales-order items; billing items are
    slightly fewer because orders in the last weeks are not yet billed.
    """

    def __init__(
        self,
        num_items: int = 40_000,
        seed: int | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> None:
        super().__init__(seed=seed, start_date=start_date, end_date=end_date)
        self.num_items = max(10, num_items)
        self._start: date = self.start_date.date()
        self._end: date = self.end_date.date()
        self._tcurr = self._build_tcurr()
        self._fx = self._fx_lookup()
        self._materials = self._build_materials()
        self._by_group = {
            g: [m for m in self._materials if m["MATKL"] == g] for g in MATERIAL_GROUPS
        }
        self._customers = self._build_customers()
        self._order_seq = 0

    # -- reference data -------------------------------------------------
    def _build_tcurr(self) -> pd.DataFrame:
        first = _add_months(self._start.replace(day=1), -1)
        last = self._end.replace(day=1)
        months: list[date] = []
        m = first
        while m <= last:
            months.append(m)
            m = _add_months(m, 1)
        # random walk on USD-per-unit value, +/- 1-3% a month
        levels = {"EUR": 1.08, "GBP": 1.27, "JPY": 0.67}
        rows: list[dict[str, Any]] = []
        for month in months:
            for fcurr in ("EUR", "GBP", "JPY"):
                step = float(self.rng.uniform(0.01, 0.03)) * float(
                    self.rng.choice([-1.0, 1.0])
                )
                levels[fcurr] *= 1 + step
                usd = levels[fcurr]
                if fcurr == "EUR":
                    ukurs, ffact = round(usd, 5), 1.0
                elif fcurr == "GBP":
                    ukurs, ffact = -round(1 / usd, 5), 1.0  # GBP per 1 USD
                else:
                    ukurs, ffact = round(usd, 5), 100.0  # USD per 100 JPY
                rows.append(
                    {
                        "KURST": "M",
                        "FCURR": fcurr,
                        "TCURR": "USD",
                        "GDATU": invert_date(_ymd(month)),
                        "UKURS": ukurs,
                        "FFACT": ffact,
                        "TFACT": 1.0,
                    }
                )
        return pd.DataFrame(rows)

    def _fx_lookup(self) -> dict[tuple[str, str], tuple[float, float, float]]:
        out: dict[tuple[str, str], tuple[float, float, float]] = {}
        for r in self._tcurr.to_dict("records"):
            ym = uninvert_date(str(r["GDATU"]))[:6]
            out[(str(r["FCURR"]), ym)] = (
                float(r["UKURS"]),
                float(r["FFACT"]),
                float(r["TFACT"]),
            )
        return out

    def _to_usd_rate(self, ccy: str, yyyymmdd: str) -> float:
        """USD per 1 unit of ``ccy`` from the monthly rate in force."""
        if ccy == "USD":
            return 1.0
        ukurs, ffact, tfact = self._fx[(ccy, yyyymmdd[:6])]
        return convert_amount(1.0, ukurs, ffact, tfact)

    def _build_materials(self) -> list[dict[str, Any]]:
        mats: list[dict[str, Any]] = []
        seq = 10000
        for matkl, spec in MATERIAL_GROUPS.items():
            nouns = _GROUP_NOUNS[matkl]
            lo, hi = spec["price"]
            for i in range(8):
                seq += 1
                mats.append(
                    {
                        "MATNR": _pad(18, seq),
                        "MAKTX": f"{nouns[i % len(nouns)]} {matkl[1:4]}-{100 + 10 * i}",
                        "MTART": spec["mtart"],
                        "MATKL": matkl,
                        "MEINS": spec["meins"],
                        "usd": float(self.rng.uniform(lo, hi)),
                    }
                )
        return mats

    def _build_customers(self) -> dict[str, list[dict[str, Any]]]:
        total = max(8, self.num_items // 40)
        out: dict[str, list[dict[str, Any]]] = {}
        seq = 1000
        used: set[str] = set()
        for vkorg, share in _ORG_WEIGHTS.items():
            land = COMPANY_CODES[SALES_ORGS[vkorg][1]][2]
            custs: list[dict[str, Any]] = []
            for _ in range(max(2, round(total * share))):
                name = f"{self.rng.choice(_NAME_A)} {self.rng.choice(_NAME_B)}"
                if name in used:
                    name = f"{name} {land}{len(used)}"
                used.add(name)
                seq += 1
                custs.append(
                    {
                        "KUNNR": _pad(10, seq),
                        "NAME1": name,
                        "LAND1": land,
                        "ORT01": str(self.rng.choice(_CITIES[land])),
                        "KDGRP": str(self.rng.choice(["01", "02", "03"])),
                    }
                )
            out[vkorg] = custs
        return out

    # -- records --------------------------------------------------------
    def generate_record(self) -> dict[str, Any]:
        """One sales order: header fields, ``items`` and the planned billing date."""
        self._order_seq += 1
        span = max(0, (self._end - self._start).days)
        audat = self._start + timedelta(days=int(self.rng.integers(0, span + 1)))
        vkorg = str(self.rng.choice(list(_ORG_WEIGHTS), p=list(_ORG_WEIGHTS.values())))
        bukrs = SALES_ORGS[vkorg][1]
        waers = COMPANY_CODES[bukrs][1]
        dp = _CCY_DECIMALS[waers]
        custs = self._customers[vkorg]
        cust = custs[int(self.rng.integers(0, len(custs)))]
        rate = self._to_usd_rate(waers, _ymd(audat))
        groups = list(MATERIAL_GROUPS)
        weights = np.array([MATERIAL_GROUPS[g]["w"] for g in groups])
        n_items = int(self.rng.choice([1, 2, 3], p=_ITEM_COUNT_P))
        items = []
        for pos in range(1, n_items + 1):
            matkl = str(self.rng.choice(groups, p=weights / weights.sum()))
            pool = self._by_group[matkl]
            mat = pool[int(self.rng.integers(0, len(pool)))]
            lo, hi = MATERIAL_GROUPS[matkl]["qty"]
            qty = int(self.rng.integers(lo, hi))
            unit_usd = mat["usd"] * float(self.rng.uniform(0.92, 1.08))
            items.append(
                {
                    "POSNR": _pad(6, pos * 10),
                    "MATNR": mat["MATNR"],
                    "MATKL": matkl,
                    "KWMENG": qty,
                    "NETWR": round(qty * unit_usd / rate, dp),
                }
            )
        return {
            "VBELN": _pad(10, 100000 + self._order_seq),
            "AUDAT": _ymd(audat),
            "VKORG": vkorg,
            "VTWEG": str(self.rng.choice(["10", "20"], p=[0.7, 0.3])),
            "SPART": "00",
            "KUNNR": cust["KUNNR"],
            "WAERK": waers,
            "BUKRS": bukrs,
            "bill_date": audat + timedelta(days=int(self.rng.integers(0, 31))),
            "items": items,
        }

    # -- build ----------------------------------------------------------
    def build(self) -> Frames:
        n_orders = max(6, round(self.num_items / 1.7))
        vbak: list[dict[str, Any]] = []
        vbap: list[dict[str, Any]] = []
        vbrk: list[dict[str, Any]] = []
        vbrp: list[dict[str, Any]] = []
        docs: list[dict[str, Any]] = []  # accounting documents before numbering
        rev_by_co_month: dict[tuple[str, str], float] = {}
        bill_seq = 0
        for _ in range(n_orders):
            o = self.generate_record()
            dp = _CCY_DECIMALS[o["WAERK"]]
            items = o["items"]
            net = round(sum(i["NETWR"] for i in items), dp)
            vbak.append(
                {
                    "VBELN": o["VBELN"],
                    "AUDAT": o["AUDAT"],
                    "VKORG": o["VKORG"],
                    "VTWEG": o["VTWEG"],
                    "SPART": o["SPART"],
                    "KUNNR": o["KUNNR"],
                    "NETWR": net,
                    "WAERK": o["WAERK"],
                }
            )
            for i in items:
                vbap.append(
                    {
                        "VBELN": o["VBELN"],
                        "POSNR": i["POSNR"],
                        "MATNR": i["MATNR"],
                        "KWMENG": float(i["KWMENG"]),
                        "NETWR": i["NETWR"],
                    }
                )
            if o["bill_date"] > self._end:
                continue  # not yet billed
            bill_seq += 1
            vbeln_b = _pad(10, 90000000 + bill_seq)
            fkdat = _ymd(o["bill_date"])
            vbrk.append(
                {
                    "VBELN": vbeln_b,
                    "FKART": "F2",
                    "FKDAT": fkdat,
                    "VKORG": o["VKORG"],
                    "KUNAG": o["KUNNR"],
                    "NETWR": net,
                    "WAERK": o["WAERK"],
                }
            )
            rev_lines: list[tuple[str, float]] = []
            cogs_lines: list[float] = []
            for i in items:
                vbrp.append(
                    {
                        "VBELN": vbeln_b,
                        "POSNR": i["POSNR"],
                        "MATNR": i["MATNR"],
                        "FKIMG": float(i["KWMENG"]),
                        "NETWR": i["NETWR"],
                        "AUBEL": o["VBELN"],
                        "AUPOS": i["POSNR"],
                    }
                )
                acc = _REV_SERVICES if i["MATKL"] == "ZSERVICE" else _REV_PRODUCTS
                rev_lines.append((acc, i["NETWR"]))
                ratio = MATERIAL_GROUPS[i["MATKL"]]["cost"] * float(
                    self.rng.uniform(0.95, 1.05)
                )
                cogs_lines.append(round(i["NETWR"] * ratio, dp))
            docs.append(
                {
                    "bukrs": o["BUKRS"],
                    "budat": fkdat,
                    "blart": "RV",
                    "waers": o["WAERK"],
                    "lines": [("S", ACC_RECEIVABLES, net)]
                    + [("H", a, v) for a, v in rev_lines],
                }
            )
            docs.append(
                {
                    "bukrs": o["BUKRS"],
                    "budat": fkdat,
                    "blart": "WL",
                    "waers": o["WAERK"],
                    "lines": [("S", ACC_COGS, c) for c in cogs_lines]
                    + [("H", ACC_INVENTORY, round(sum(cogs_lines), dp))],
                }
            )
            key = (o["BUKRS"], fkdat[:6])
            rev_by_co_month[key] = rev_by_co_month.get(key, 0.0) + net

        # monthly operating expenses, posted on the month's last day
        for (bukrs, ym), revenue in sorted(rev_by_co_month.items()):
            waers = COMPANY_CODES[bukrs][1]
            dp = _CCY_DECIMALS[waers]
            budat = min(
                _ymd(_month_end(date(int(ym[:4]), int(ym[4:]), 1))), _ymd(self._end)
            )
            noise = float(self.rng.uniform(0.9, 1.1))
            debits = [
                ("S", acc, round(revenue * _OPEX_RATIO * share * noise, dp))
                for acc, share in _OPEX_SPLIT
            ]
            cash = round(sum(v for _, _, v in debits), dp)
            docs.append(
                {
                    "bukrs": bukrs,
                    "budat": budat,
                    "blart": "SA",
                    "waers": waers,
                    "lines": [*debits, ("H", ACC_CASH, cash)],
                }
            )

        bkpf, bseg = self._number_documents(docs)
        t001 = pd.DataFrame(
            [
                {"BUKRS": k, "BUTXT": v[0], "WAERS": v[1], "LAND1": v[2]}
                for k, v in COMPANY_CODES.items()
            ]
        )
        tvko = pd.DataFrame(
            [{"VKORG": k, "VTEXT": v[0], "BUKRS": v[1]} for k, v in SALES_ORGS.items()]
        )
        mara = pd.DataFrame(self._materials)[
            ["MATNR", "MAKTX", "MTART", "MATKL", "MEINS"]
        ]
        kna1 = pd.DataFrame([c for cs in self._customers.values() for c in cs])
        return {
            "bronze_sap_t001": t001,
            "bronze_sap_tvko": tvko,
            "bronze_sap_mara": mara,
            "bronze_sap_kna1": kna1,
            "bronze_sap_vbak": pd.DataFrame(vbak),
            "bronze_sap_vbap": pd.DataFrame(vbap),
            "bronze_sap_vbrk": pd.DataFrame(vbrk),
            "bronze_sap_vbrp": pd.DataFrame(vbrp),
            "bronze_sap_bkpf": bkpf,
            "bronze_sap_bseg": bseg,
            "bronze_sap_tcurr": self._tcurr.copy(),
            "bronze_sap_gl_hierarchy": pd.DataFrame(
                _HIERARCHY,
                columns=["node_id", "parent_node_id", "node_text", "level", "HKONT"],
            ),
        }

    @staticmethod
    def _number_documents(
        docs: list[dict[str, Any]],
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Assign BELNR per (BUKRS, GJAHR) in posting-date order; flatten to BKPF/BSEG."""
        order = sorted(
            range(len(docs)), key=lambda i: (docs[i]["bukrs"], docs[i]["budat"], i)
        )
        counters: dict[tuple[str, str], int] = {}
        bkpf: list[dict[str, Any]] = []
        bseg: list[dict[str, Any]] = []
        for idx in order:
            d = docs[idx]
            gjahr = d["budat"][:4]
            ck = (d["bukrs"], gjahr)
            counters[ck] = counters.get(ck, 0) + 1
            belnr = _pad(10, 100000000 + counters[ck])
            bkpf.append(
                {
                    "BUKRS": d["bukrs"],
                    "BELNR": belnr,
                    "GJAHR": gjahr,
                    "BLART": d["blart"],
                    "BUDAT": d["budat"],
                    "WAERS": d["waers"],
                }
            )
            for buzei, (shkzg, hkont, amt) in enumerate(d["lines"], start=1):
                bseg.append(
                    {
                        "BUKRS": d["bukrs"],
                        "BELNR": belnr,
                        "GJAHR": gjahr,
                        "BUZEI": _pad(3, buzei),
                        "HKONT": hkont,
                        "SHKZG": shkzg,
                        "DMBTR": amt,
                        "WRBTR": amt,
                    }
                )
        return pd.DataFrame(bkpf), pd.DataFrame(bseg)


def build_sap_erp(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    """Builder behind ``generate.py --dataset sap_erp`` (``n`` = sales-order items)."""
    return SapErpGenerator(
        num_items=n, seed=seed, start_date=start, end_date=end
    ).build()


__all__ = [
    "COMPANY_CODES",
    "HIERARCHY_LEAVES",
    "MATERIAL_GROUPS",
    "SALES_ORGS",
    "SapErpGenerator",
    "build_sap_erp",
    "convert_amount",
    "invert_date",
    "rate_in_force",
    "uninvert_date",
]
