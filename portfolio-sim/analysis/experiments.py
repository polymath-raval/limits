"""Shared machinery for the three experiment reports (trend filter, volatility targeting, safe sleeve).

Every strategy is a lump sum of ₹10 lakh run through the realistic engine (portfolio_sim/flows.py): month-end prices
after fund costs, FIFO tax lots, current Indian tax rules (liquid funds and bonds at the 30% slab rate whatever the
holding period; arbitrage funds as equity), tax paid each March from your pocket, everything sold at the end.
Strategies whose target weights move (trend, volatility) pass a monthly schedule and rebalance whenever the target
changes, plus the usual ±5 check each December.

The period starts in July 2006, when the arbitrage-fund history begins.
Reports go to reports/experiments/<name>/report.html, outside the main hub, so nothing existing changes.
"""
from __future__ import annotations

from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.goals import score as goal_score
from portfolio_sim.study import (LUMP, NAMES, cagr, monthly_prices, records, render, risk, run_mix, windows)

BASE = {"L": 25, "M": 25, "G": 25, "U": 25}               # equal weight: Mix Lab's default
RISKY = list(BASE)
CASH = ["LQ", "AR", "GS"]
START = "2006-07-01"
HORIZONS = (3, 5, 7, 10)
CRASHES = [                                                # (name, first month-end, last month-end)
    ("2008 crisis", "2007-12", "2009-02"),
    ("2011 euro crisis", "2010-10", "2011-12"),
    ("2013 taper tantrum", "2013-05", "2013-08"),
    ("2015–16 slide", "2015-02", "2016-02"),
    ("COVID crash", "2020-01", "2020-03"),
    ("2024–25 correction", "2024-09", "2025-02"),
]
OUT_DIR = Path("reports/experiments")
TEMPLATE = Path(__file__).parent / "experiment_template.html"


def prices() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(pm, sig): month-end prices after costs from July 2006 for trading, and the longer history (from 2005) of the
    risky parts for signals that need a look-back."""
    pm = monthly_prices(("L", "M", "G", "U", "N", "LQ", "AR", "GS", "MO", "VA", "W"))
    pm = pm.loc[START:]
    sig = monthly_prices(("L", "M", "G", "U", "N"))
    return pm, sig


def weights(d: dict) -> dict:
    t = sum(d.values())
    return {k: v / t for k, v in d.items() if v > 0}


class Strategy:
    """A fixed mix, or a schedule of target weights (rows = month-ends) that the engine follows."""

    def __init__(self, key, name, mix=None, schedule: pd.DataFrame | None = None, ref=False, color=None, note="", dash=False,
                 parts=None, run_kw=None):
        self.key, self.name, self.ref, self.color, self.note, self.dash = key, name, ref, color, note, dash
        self.run_kw = run_kw or {}                         # extra engine options, e.g. {"withdraw": 0.01}
        self.parts = parts                                  # the goal yardsticks, if not Nifty 100 / Midcap 150 / Gold / S&P 500
        self.mix = weights(mix) if mix else None
        self.schedule = None if schedule is None else schedule.div(schedule.sum(axis=1), axis=0)

    def run(self, pm, s=None, e=None):
        s = pm.index[0] if s is None else s
        if self.schedule is None:
            return run_mix(pm, self.mix, s, e, **self.run_kw)
        sch = self.schedule.loc[:e] if e is not None else self.schedule
        w0 = sch.loc[:s].iloc[-1]
        cols = [c for c in sch.columns if (sch[c] > 0).any()]
        return run_mix(pm, {c: float(w0[c]) for c in cols}, s, e, schedule=sch[cols], on_target_change=True)

    def exposure(self, pm):
        """Share outside cash-like funds each month (1.0 for a fixed mix of the parts or Nifty 500)."""
        if self.schedule is None:
            return pd.Series(sum(v for k, v in self.mix.items() if k not in CASH), index=pm.index)
        return self.schedule.reindex(pm.index, method="ffill")[[c for c in RISKY if c in self.schedule]].sum(axis=1)


def _ulcer(nav: pd.Series) -> float:
    dd = nav / nav.cummax() - 1
    return float(np.sqrt(((100 * dd) ** 2).mean()))


def _underwater(nav: pd.Series) -> int:
    peak, start, best = nav.iloc[0], 0, 0
    for i, v in enumerate(nav.to_numpy()):
        if v >= peak:
            best = max(best, i - start); peak, start = v, i
    return max(best, len(nav) - 1 - start)


def metrics(st: Strategy, pm: pd.DataFrame) -> tuple[dict, object]:
    r = st.run(pm)
    g = r.gains
    # return = XIRR on every cash flow, so the tax paid each March along the way counts (it matters for strategies
    # that trade often)
    row = {"key": st.key, "name": st.name, "ref": st.ref, "cagr": r.xirr, **risk(r), "ulcer": _ulcer(r.nav),
           "underwater": _underwater(r.nav), "trades": r.trades, "tax": r.total_tax, "final": r.final_after_tax,
           "st_gains": g.get("eq_st", 0) + g.get("slab_st", 0), "exposure": float(st.exposure(pm).mean())}
    row["per_vol"] = row["cagr"] / row["vol"]
    row["per_dd"] = row["cagr"] / abs(row["max_dd"])
    return row, r


def _roll_job(args):
    st, pm, y = args
    out = []
    for s, e in windows(pm.index, y):
        out.append(st.run(pm, s, e).xirr)
    return st.key, y, out


def rolling(strats: list[Strategy], pm: pd.DataFrame) -> dict:
    with Pool(4) as pool:
        res = pool.map(_roll_job, [(st, pm, y) for st in strats for y in HORIZONS])
    out = {str(y): {"starts": [str(s.date())[:7] for s, _ in windows(pm.index, y)]} for y in HORIZONS}
    for k, y, v in res:
        out[str(y)][k] = [round(x, 5) for x in v]
    return out


def crashes(results: dict, pm: pd.DataFrame) -> list:
    out = []
    for name, a, b in CRASHES:
        ia = pm.index[pm.index.strftime("%Y-%m") == a]
        ib = pm.index[pm.index.strftime("%Y-%m") == b]
        if not len(ia) or not len(ib):
            continue
        i0, i1 = pm.index.get_loc(ia[0]), pm.index.get_loc(ib[0])
        i0 = max(0, i0 - 1)                                 # from the month-end before the window
        out.append({"name": name, "from": str(pm.index[i0].date())[:7], "to": b,
                    "ret": {k: float(r.nav.iloc[i1] / r.nav.iloc[i0] - 1) for k, r in results.items()}})
    return out


def build(name: str, title: str, question: str, strats: list[Strategy], verdict_fn, method: list[str],
          exposure_label: str = "Share in Nifty 100 / Midcap 150 / Gold / S&P 500", extra: dict | None = None,
          own_untouched: bool = False, promotion: bool = True):
    """own_untouched: goal 2 compares each fixed mix with itself left untouched (default: the equal-weight base left
    untouched, right for strategies that move the base mix's weights)."""
    pm, _ = prices()
    rows, results = [], {}
    for st in strats:
        row, r = metrics(st, pm)
        rows.append(row); results[st.key] = r
    T = pd.DataFrame(rows)
    roll = rolling(strats, pm)
    base_key = strats[0].key
    for y in HORIZONS:
        d = roll[str(y)]
        b = np.array(d[base_key])
        for i, k in enumerate(T.key):
            v = np.array(d[k])
            T.loc[i, f"r{y}_median"] = float(np.median(v)); T.loc[i, f"r{y}_worst"] = float(v.min())
            T.loc[i, f"r{y}_ahead"] = float((v > b + 1e-9).mean()); T.loc[i, f"r{y}_lost"] = float((v < 0).mean())
    C = crashes(results, pm)
    # the four goals, for every strategy that is not a reference (the base mix included); "left untouched" = the
    # equal-weight base mix never rebalanced
    untouched = lambda a, b: run_mix(pm, weights(BASE), a, b, band=None)
    cache, goals = {}, {}
    for st in strats:
        if st.ref and st.key != strats[0].key:
            continue
        unt = (lambda a, b, st=st: run_mix(pm, st.mix, a, b, band=None)) if own_untouched and st.mix else untouched
        g = goal_score(pm, lambda a, b, st=st: st.run(pm, a, b), unt, part_cache=cache, parts=st.parts)
        goals[st.key] = {k: g[k] for k in ("passes", "n_pass", "verdict", "capture", "years", "bh_ok", "start", "end")}
        goals[st.key]["mix"] = g["mix"]; goals[st.key]["parts"] = g["parts"]
        goals[st.key]["windows"] = {str(y): v for y, v in g["windows"].items()}
        print(f"goals {st.key:8s} {g['passes']} {g['verdict']}")
    base_goal = goals[strats[0].key]
    for k, g in goals.items():
        if not promotion:
            g["promote"] = None
            continue
        g["promote"] = k != strats[0].key and (g["n_pass"] > base_goal["n_pass"] or (
            g["n_pass"] == base_goal["n_pass"] and g["mix"]["per_vol"] > base_goal["mix"]["per_vol"] and g["mix"]["ret"] >= base_goal["mix"]["ret"] - 0.015))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (Path("reports/analysis")).mkdir(parents=True, exist_ok=True)
    T.to_csv(f"reports/analysis/experiment_{name}.csv", index=False)
    pd.set_option("display.width", 250)
    print(T[["key", "cagr", "vol", "max_dd", "worst_12m", "ulcer", "per_vol", "trades", "tax", "st_gains", "exposure",
             "r5_median", "r5_worst", "r5_ahead"]].round(3).to_string(index=False))
    for c in C:
        print(c["name"], {k: round(v, 3) for k, v in c["ret"].items()})
    payload = {
        "title": title, "question": question, "start": str(pm.index[0].date()), "end": str(pm.index[-1].date()),
        "strategies": [{"key": s.key, "name": s.name, "ref": s.ref, "color": s.color, "note": s.note, "dash": s.dash} for s in strats],
        "rows": records(T), "dates": [str(d.date())[:7] for d in pm.index],
        "series": {k: {"values": [round(float(x), 0) for x in r.values], "nav": [round(float(x), 6) for x in r.nav]}
                   for k, r in results.items()},
        "exposure": {s.key: [round(float(x), 3) for x in s.exposure(pm)] for s in strats},
        "exposure_label": exposure_label, "rolling": roll, "horizons": list(HORIZONS), "crashes": C,
        "verdict": verdict_fn(T.set_index("key"), C, roll), "method": method + COMMON_METHOD, "names": NAMES,
        "goals": goals,
        **(extra or {}),
    }
    render(TEMPLATE, payload, OUT_DIR / name / "report.html")
    return T, goals


COMMON_METHOD = [
    "₹10 lakh lump sum, Jul 2006 – Nov 2026 (the arbitrage-fund history starts in July 2006). Month-end prices: total-return indices less typical index-fund costs (Nifty 100 and Midcap 150 0.2%, gold 0.4%, S&P 500 0.5% a year); liquid and arbitrage funds are real NAVs of HDFC Liquid Fund and UTI Arbitrage Fund (regular plans, after their costs); the 10-year G-Sec is the NIFTY 10 yr benchmark total-return index (rebuilt from yields before 2011).",
    "Real Indian tax with FIFO lots: equity and arbitrage funds 20% within a year, 12.5% after with the ₹1.25 lakh yearly exemption; gold and the S&P 500 at the 30% slab within one and two years, 12.5% after; liquid funds and bonds at the 30% slab at any holding period (rules for purchases since April 2023). Tax is paid from your pocket each March; everything is sold and taxed at the end. Return = XIRR on every rupee: the investment, each year's tax bill and the final after-tax value, so frequent trading's tax drag is counted in full.",
    "Worst fall, volatility and the Ulcer index (depth × length of dips) use month-end values. Rolling windows start every month-end with a fresh ₹10 lakh.",
    "One history; signals and targets use only data available at each month-end, but the rules themselves are well known from other markets and were not tuned to this data.",
]
