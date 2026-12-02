"""Mix Lab: Nifty 100 / Midcap 150 / Gold / S&P 500, judged against four goals, interactively.

Builds reports/mixlab/report.html from mixlab/template.html + mixlab/engine.js (the browser engine, a port of
portfolio_sim/flows.py). Before writing the report it checks that the JavaScript engine reproduces the Python
engine to the rupee for several mixes, rules and periods (needs Node; skipped with a warning if Node is missing).

Run from portfolio-sim/:  PYTHONPATH=. python mixlab/build.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.study import CLASS, COSTS, NAMES, OUT, monthly_prices, records, render, run_mix

HERE = Path(__file__).parent
ASSETS = ["L", "M", "G", "U"]                 # the four parts
BENCH = "N"                                   # Nifty 500, shown for reference
LUMP = 1_000_000.0

PRESETS = {                                   # first one is the default when the page opens
    "equal": ("Equal weight (default)", [25, 25, 25, 25]),
    "b": ("B (chosen, two-fund form)", [25, 20, 25, 30]),
    "a": ("A (growth)", [25, 35, 20, 20]),
    "c": ("C (steady)", [20, 15, 35, 30]),
}
RULES = {
    "band5": ("±5 points, checked each December", {"band": 0.05}),
    "band10": ("±10 points, checked each December", {"band": 0.10}),
    "yearly": ("Back to target every December", {"calendar": "annual"}),
    "never": ("Never rebalance", {}),
}
# Market events marked on the charts (month they started or peaked).
EVENTS = [
    ("2008-01", "Global financial crisis: Indian peak"),
    ("2008-10", "Lehman collapse fallout"),
    ("2009-05", "Election rally"),
    ("2011-08", "US downgrade, euro crisis"),
    ("2013-08", "Taper tantrum: rupee crash"),
    ("2014-05", "Modi elected"),
    ("2016-11", "Demonetisation"),
    ("2018-09", "IL&FS crisis, mid-cap slump"),
    ("2020-03", "COVID crash"),
    ("2022-02", "Ukraine war, rate hikes"),
    ("2024-09", "Nifty peak, foreign selling"),
    ("2025-04", "US tariff shock, gold rally"),
]
PERIODS = {                                   # quick buttons for the period slider
    "full": ("Full history", None, None),
    "gfc": ("2005–2012: boom, crash, recovery", "2005-04", "2012-12"),
    "mid": ("2013–2019: taper tantrum to pre-COVID", "2013-01", "2019-12"),
    "recent": ("2020–2026: COVID and after", "2020-01", None),
    "pre_gold": ("Before the gold rally (to Dec 2024)", None, "2024-12"),
}
THRESHOLDS = {"beat_share": 0.60, "giveup_vs_mid": 0.015, "ulcer_ratio": 0.55, "capture": 0.60, "bh_tolerance": 0.0025}


def reference(pm: pd.DataFrame) -> list:
    """Python engine results for the JS parity check: presets × rules × a few periods."""
    periods = [(pm.index[0], pm.index[-1]), (pd.Timestamp("2008-01-01"), pd.Timestamp("2014-12-31")),
               (pd.Timestamp("2016-06-01"), pm.index[-1])]
    out = []
    for key, (_, w) in PRESETS.items():
        for rk, (_, kw) in RULES.items():
            for s, e in periods:
                mix = dict(zip(ASSETS, w))
                r = run_mix(pm, mix, s, e, initial=LUMP, band=kw.get("band"), calendar=kw.get("calendar"))
                out.append({"preset": key, "rule": rk, "start": str(r.dates[0].date()), "end": str(r.dates[-1].date()),
                            "xirr": r.xirr, "final_after_tax": r.final_after_tax, "total_tax": r.total_tax,
                            "trades": r.trades, "max_dd": r.max_drawdown})
    for a in ASSETS + [BENCH]:
        r = run_mix(pm, {a: 100}, initial=LUMP)
        out.append({"preset": a, "rule": "never", "start": str(r.dates[0].date()), "end": str(r.dates[-1].date()),
                    "xirr": r.xirr, "final_after_tax": r.final_after_tax, "total_tax": r.total_tax,
                    "trades": r.trades, "max_dd": r.max_drawdown})
    return out


def parity(payload: dict) -> None:
    node = shutil.which("node")
    if not node:
        print("WARNING: node not found; skipped the JavaScript/Python parity check")
        return
    tmp = OUT.parent.parent / "build" / "mixlab_payload.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(payload))
    res = subprocess.run([node, str(HERE / "parity.js"), str(tmp)], capture_output=True, text=True)
    print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr)
        raise SystemExit("JavaScript engine does not match the Python engine")


# ---------------------------------------------------------------- stress scenarios (second report)
GOLD_FROM = "2025-01"                         # "the gold rally": everything after December 2024
FX_SHARE = 0.5                                # keep half of the rupee's long-run fall


RUPEE_CASES = {                               # key: (name, how the long-run trend of rupees per dollar changes)
    "actual": "Actual rupee",
    "half": "Falls half as fast",
    "flat": "Flat on average",
    "strong": "Strengthens 2% a year",
    "none": "No currency effect",
}
GOLD_CASES = {"actual": "Actual gold", "norally": "No gold rally after 2024"}


def retrend_rupee(pm: pd.DataFrame, case: str) -> pd.DataFrame:
    """Gold and the S&P 500 repriced for a different rupee path. The month-to-month rupee moves (including its sharp
    falls in crises) are kept; only the long-run trend changes. "none" removes the currency entirely (dollar returns,
    no trend and no crisis cushion)."""
    out = pm.copy()
    if case == "actual":
        return out
    t = (pm.index - pm.index[0]).days.to_numpy() / 365.25
    actual = np.log(pm.FX.iloc[-1] / pm.FX.iloc[0]) / t[-1]
    if case == "none":
        new_fx = pd.Series(pm.FX.iloc[0], index=pm.index)
    else:
        target = {"half": FX_SHARE * actual, "flat": 0.0, "strong": np.log1p(-0.02)}[case]
        new_fx = pm.FX * np.exp((target - actual) * t)
    for c in ("G", "U"):
        out[c] = pm[c] / pm.FX * new_fx
    out["FX"] = new_fx
    return out


def no_gold_rally(pm: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """From January 2025 gold keeps its month-to-month moves but grows at its median calendar-year return of
    2006–2024 (in rupees, in this scenario's own history) instead of its actual trend."""
    out = pm.copy()
    yr = pm.G.resample("YE").last().pct_change().dropna()
    median = float(yr[(yr.index.year >= 2006) & (yr.index.year <= 2024)].median())
    base = pm.index[pm.index < GOLD_FROM][-1]
    after = pm.index > base
    t = (pm.index[after] - base).days.to_numpy() / 365.25
    yrs = t[-1]
    actual = float(np.log(pm.G.iloc[-1] / pm.G.loc[base]) / yrs)
    out.loc[after, "G"] = pm.G[after] * np.exp((np.log1p(median) - actual) * t)
    return out, {"median": median, "actual": float(np.exp(actual) - 1), "from": str(base.date())}


def scenario_set(pm: pd.DataFrame) -> dict:
    """Every rupee case × gold case, keyed "rupee|gold"."""
    t = (pm.index - pm.index[0]).days.to_numpy() / 365.25
    fx_rate = lambda df: float((df.FX.iloc[-1] / df.FX.iloc[0]) ** (1 / t[-1]) - 1)
    pack = lambda df: {"prices": {a: [round(float(x), 6) for x in df[a]] for a in ASSETS + [BENCH]},
                       "fx": [round(float(x), 4) for x in df["FX"]]}
    out = {}
    for rk, rname in RUPEE_CASES.items():
        base = retrend_rupee(pm, rk)
        r = fx_rate(base)
        rdesc = ("the rupee fell {:.1%} a year against the dollar (what happened)".format(r) if rk == "actual" else
                 "no currency effect: gold and the S&P 500 earn their dollar returns, with no trend and no crisis cushion" if rk == "none" else
                 "the rupee keeps its real ups and downs but stays flat on average instead of falling {:.1%} a year".format(fx_rate(pm)) if abs(r) < 0.0005 else
                 "the rupee keeps its real ups and downs but {} {:.1%} a year on average instead of falling {:.1%}".format(
                     "falls" if r > 0 else "strengthens", abs(r), fx_rate(pm)))
        for gk, gname in GOLD_CASES.items():
            if gk == "actual":
                df, gdesc = base, "gold as it happened"
            else:
                df, info = no_gold_rally(base)
                gdesc = f"from Jan 2025 gold grows at its 2006–2024 median ({info['median']:.1%} a year in this case) instead of {info['actual']:.1%}"
            out[f"{rk}|{gk}"] = {"name": f"{rname} · {gname}", "rupee": rk, "gold": gk,
                                 "desc": f"{rdesc[0].upper() + rdesc[1:]}; {gdesc}.", "fx_rate": r, **pack(df)}
    return out


def build_template() -> Path:
    engine = (HERE / "engine.js").read_text(encoding="utf-8")
    tmp_tpl = OUT.parent.parent / "build" / "mixlab_template.html"
    tmp_tpl.parent.mkdir(parents=True, exist_ok=True)
    tmp_tpl.write_text((HERE / "template.html").read_text(encoding="utf-8").replace("/*__ENGINE__*/", engine, 1), encoding="utf-8")
    return tmp_tpl


def main():
    pm = monthly_prices(tuple(ASSETS + [BENCH, "FX"]))
    payload = {
        "dates": [str(d.date()) for d in pm.index],
        "assets": ASSETS, "bench": BENCH,
        "names": {a: NAMES[a] for a in ASSETS + [BENCH]},
        "classes": {a: CLASS[a] for a in ASSETS + [BENCH]},
        "costs": {a: COSTS[a] for a in ASSETS + [BENCH]},
        "prices": {a: [round(float(x), 6) for x in pm[a]] for a in ASSETS + [BENCH]},
        "fx": [round(float(x), 4) for x in pm["FX"]],
        "lump": LUMP, "presets": PRESETS, "rules": RULES, "events": EVENTS, "periods": PERIODS,
        "thresholds": THRESHOLDS,
    }
    payload["reference"] = reference(pm)
    parity(payload)
    payload.pop("reference")
    tpl = build_template()
    render(tpl, payload, "reports/mixlab/report.html")
    # second version: the same page with stress scenarios to switch between
    sc = scenario_set(pm)
    stress = {**payload, "scenarios": sc, "scenario": "actual|norally", "rupeeCases": RUPEE_CASES, "goldCases": GOLD_CASES,
              "title": "Mix Lab · stress scenarios"}
    for k, v in sc.items():
        print(f"  {k:14s} rupee {v['fx_rate']:+.2%}/yr: {v['desc'][:110]}")
    render(tpl, stress, "reports/mixlab-stress/report.html")


if __name__ == "__main__":
    sys.exit(main())
