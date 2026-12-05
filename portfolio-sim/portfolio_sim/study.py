"""Shared building blocks for the analysis scripts that use the cash-flow engine (flows.py).

One place for: where each index lives, fund costs and tax classes, the named mixes, month-end prices after costs,
running a mix, after-tax CAGR, rolling windows, index-fund tracking checks, and rendering a report template.

Asset keys: L Nifty 100, M Midcap 150, S Smallcap 250, LM LargeMidcap 250, MC Microcap 250, N Nifty 500,
G gold (₹), U S&P 500 total return (₹), FX USD/INR.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd

from .data import load_prices
from .flows import FlowConfig, FlowResult, month_end_prices, simulate_flows

SOURCES = {
    "L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
    "LM": "data/niftylargemidcap250.csv", "MC": "data/niftymicrocap250.csv", "N": "data/nifty500.csv",
    "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "FX": "data/usdinr.csv",
    "LQ": "data/liquid_fund.csv", "AR": "data/arbitrage_fund.csv", "GS": "data/gsec10y_tr.csv",
    "MO": "data/factors/nifty500momentum50.csv", "VA": "data/factors/nifty500value50.csv",
    "W": "data/msciworld_tr_inr.csv",
}
NAMES = {"L": "Nifty 100", "M": "Midcap 150", "S": "Smallcap 250", "LM": "LargeMidcap 250", "MC": "Microcap 250",
         "N": "Nifty 500", "G": "Gold", "U": "S&P 500", "FX": "USD/INR",
         "LQ": "Liquid fund", "AR": "Arbitrage fund", "GS": "10-year G-Sec",
         "MO": "Nifty500 Momentum 50", "VA": "Nifty500 Value 50", "W": "MSCI World"}
# Yearly drag for a typical Direct-plan index fund / ETF on each index. Microcap: what the only fund actually trailed
# its index by (2023-2026), far above its expense ratio.
# Liquid and arbitrage funds are real fund NAVs (regular plans), already after their costs.
COSTS = {"L": 0.0020, "M": 0.0020, "S": 0.0025, "LM": 0.0030, "MC": 0.0150, "N": 0.0020, "G": 0.0040, "U": 0.0050,
         "LQ": 0.0, "AR": 0.0, "GS": 0.0020, "MO": 0.0040, "VA": 0.0040, "W": 0.0050}
# Arbitrage funds are taxed as equity; liquid funds and bonds bought since Apr 2023 at the slab rate ("debt").
CLASS = {"L": "eq", "M": "eq", "S": "eq", "LM": "eq", "MC": "eq", "N": "eq", "G": "gold", "U": "intl",
         "AR": "eq", "LQ": "debt", "GS": "debt", "MO": "eq", "VA": "eq", "W": "intl"}
DEFAULT_ASSETS = ("L", "M", "S", "G", "U", "N", "LM")
LUMP, SIP = 1_000_000.0, 25_000.0


@dataclass(frozen=True)
class Mix:
    key: str
    name: str
    weights: dict                         # asset key -> percent

    @property
    def assets(self) -> list:
        return list(self.weights)


def _mix(key, name, **w) -> Mix:
    return Mix(key, name, w)


# The named mixes used across reports. B is the chosen mix.
MIXES = {m.key: m for m in [
    _mix("b", "Chosen B: LargeMidcap 250 45 / Gold 25 / S&P 30", LM=45, G=25, U=30),
    _mix("a", "Growth A: Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20", L=25, M=35, G=20, U=20),
    _mix("c", "Steady C: Nifty 100 20 / Midcap 150 15 / Gold 35 / S&P 30", L=20, M=15, G=35, U=30),
    _mix("balanced", "Balanced: Nifty 100 25 / Mid 20 / Small 15 / Gold 20 / S&P 20", L=25, M=20, S=15, G=20, U=20),
    _mix("preserve", "Capital preserver: Nifty 100 35 / Mid 10 / Gold 35 / S&P 20", L=35, M=10, G=35, U=20),
    _mix("aggressive", "Aggressive: Nifty 100 15 / Mid 35 / Small 25 / Gold 10 / S&P 15", L=15, M=35, S=25, G=10, U=15),
    _mix("lm", "LargeMidcap 250 alone", LM=100),
    _mix("n500", "Nifty 500 index fund only", N=100),
]}


def mix(key: str, **override) -> Mix:
    """A registered mix, optionally with a different name: mix("b"), mix("n500", name="Nifty 500 alone")."""
    m = MIXES[key]
    return Mix(m.key, override.get("name", m.name), dict(m.weights))


# ---------------------------------------------------------------- prices
def daily_prices(assets=DEFAULT_ASSETS) -> pd.DataFrame:
    """Daily index levels (before costs) on the Nifty 100 (Indian) trading calendar."""
    keys = list(dict.fromkeys(["L", *assets]))
    return load_prices({a: SOURCES[a] for a in keys}, calendar="L")[list(assets)]


def apply_costs(daily: pd.DataFrame, costs: dict = COSTS) -> pd.DataFrame:
    """Deduct each fund's yearly cost continuously; columns without a cost (e.g. FX) are left alone."""
    t = (daily.index - daily.index[0]).days.to_numpy() / 365.25
    return daily * np.exp(-np.outer(t, [costs.get(c, 0.0) for c in daily.columns]))


def monthly_prices(assets=DEFAULT_ASSETS, costs: dict = COSTS) -> pd.DataFrame:
    """Month-end prices after fund costs: the input every cash-flow study uses."""
    return month_end_prices(apply_costs(daily_prices(assets), costs))


# ---------------------------------------------------------------- running mixes
def weights_of(m: Mix | dict) -> dict:
    return m.weights if isinstance(m, Mix) else m


def flow_config(m: Mix | dict, initial: float = LUMP, sip: float = 0.0, band: float | None = 0.05,
                check: str = "yearly", **kw) -> FlowConfig:
    """Config for a mix: ±5 band checked each December by default (none for a single asset)."""
    w = weights_of(m)
    cols = list(w)
    arr = np.array([w[c] for c in cols], float)
    return FlowConfig(weights=tuple(arr / arr.sum()), classes=tuple(CLASS[c] for c in cols), initial=initial, sip=sip,
                      band=band if len(cols) > 1 else None, check=check, **kw)


def run_mix(pm: pd.DataFrame, m: Mix | dict, start=None, end=None, *, initial: float = LUMP, sip: float = 0.0,
            schedule: pd.DataFrame | None = None, **kw) -> FlowResult:
    cols = list(weights_of(m))
    sub = pm.loc[start:end, cols]
    cfg = flow_config(m, initial=initial, sip=sip, **kw)
    if schedule is not None:
        schedule = schedule.loc[start:end]
    return simulate_flows(sub, cfg, schedule=schedule)


def years_between(start, end) -> float:
    return (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25


def cagr(r: FlowResult) -> float:
    """After-tax CAGR of a lump-sum run (final value after the sale's tax vs money put in)."""
    return (r.final_after_tax / r.invested) ** (1 / years_between(r.dates[0], r.dates[-1])) - 1


def risk(r: FlowResult) -> dict:
    nav = r.nav
    return {"vol": float(nav.pct_change().std() * np.sqrt(12)), "max_dd": r.max_drawdown,
            "worst_12m": float(nav.pct_change(12).min())}


# ---------------------------------------------------------------- rolling windows
def windows(index: pd.DatetimeIndex, years: int) -> Iterator[tuple[pd.Timestamp, pd.Timestamp]]:
    """(start, end) for every month-end start with a full `years` ahead; end = last month-end within 3 days of
    start + years."""
    last = index[-1]
    for s0 in index:
        e = s0 + pd.DateOffset(years=years)
        if e > last + pd.Timedelta(days=3):
            break
        yield s0, index[index <= e + pd.Timedelta(days=3)][-1]


def rolling_cagr(pm: pd.DataFrame, m: Mix | dict, years: int, **kw) -> np.ndarray:
    """After-tax CAGR of a fresh lump sum in every rolling window."""
    return np.array([cagr(run_mix(pm, m, s, e, **kw)) for s, e in windows(pm.index, years)])


def window_stats(values: np.ndarray, prefix: str) -> dict:
    v = np.asarray(values)
    return {f"{prefix}_median": float(np.median(v)), f"{prefix}_worst": float(v.min()),
            f"{prefix}_p10": float(np.percentile(v, 10)), f"{prefix}_neg": float((v < 0).mean()), f"{prefix}_n": int(len(v))}


def share_beating(a, b) -> float:
    return float((np.asarray(a) > np.asarray(b) + 1e-9).mean())


# ---------------------------------------------------------------- real funds
def fund_vs_index(code: int, index: pd.Series) -> dict:
    """A fund's return since launch (mfapi.in NAVs, skipping the first month) against its index."""
    import requests
    j = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=30).json()
    nav = pd.Series({pd.to_datetime(d["date"], dayfirst=True): float(d["nav"]) for d in j["data"]}).sort_index()
    nav = nav[nav.index >= nav.index[0] + pd.Timedelta(days=30)]
    nav = nav[:index.index[-1]]
    i = index.reindex(nav.index, method="ffill")
    y = years_between(nav.index[0], nav.index[-1])
    fc, ic = (nav.iloc[-1] / nav.iloc[0]) ** (1 / y) - 1, (i.iloc[-1] / i.iloc[0]) ** (1 / y) - 1
    return {"fund": j["meta"]["scheme_name"], "scheme_code": code, "since": str(nav.index[0].date()),
            "to": str(nav.index[-1].date()), "fund_cagr": float(fc), "index_cagr": float(ic), "gap": float(fc - ic),
            "tracking_error": float((nav.pct_change() - i.pct_change()).dropna().std() * np.sqrt(250))}


def funds_vs_index(codes: dict, index: pd.Series, cache: Path) -> pd.DataFrame:
    """fund_vs_index for several funds {code: label}; falls back to the cached CSV when offline."""
    try:
        F = pd.DataFrame([{"amc": lab, **fund_vs_index(code, index)} for code, lab in codes.items()])
        F.to_csv(cache, index=False)
        return F
    except Exception as exc:                                  # noqa: BLE001 - any network failure
        print("fund NAV download failed, using cached file:", exc)
        return pd.read_csv(cache) if Path(cache).exists() else pd.DataFrame()


# ---------------------------------------------------------------- reports
BASE_CSS = Path(__file__).with_name("report_base.css")
OUT = Path("reports/analysis")


def render(template: Path, payload: dict, dest: Path) -> Path:
    """Fill a report template: shared stylesheet at /*__BASE_CSS__*/, data at /*__DATA__*/null."""
    html = Path(template).read_text(encoding="utf-8")
    html = html.replace("/*__BASE_CSS__*/", BASE_CSS.read_text(encoding="utf-8"), 1)
    data = json.dumps(payload, separators=(",", ":"), default=_json_default).replace("</", "<\\/")
    html = html.replace("/*__DATA__*/null", data, 1)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")
    return dest


def records(df: pd.DataFrame) -> list:
    """DataFrame -> JSON-safe list of dicts (NaN -> null)."""
    return json.loads(df.to_json(orient="records"))


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (pd.Timestamp,)):
        return str(o.date())
    raise TypeError(type(o))
