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
    template = HERE / "template.html"
    engine = (HERE / "engine.js").read_text(encoding="utf-8")
    tmp_tpl = OUT.parent.parent / "build" / "mixlab_template.html"
    tmp_tpl.write_text(template.read_text(encoding="utf-8").replace("/*__ENGINE__*/", engine, 1), encoding="utf-8")
    render(tmp_tpl, payload, "reports/mixlab/report.html")


if __name__ == "__main__":
    sys.exit(main())
