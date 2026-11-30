"""Analysis 2: real Indian tax rules, and harvesting the ₹1.25 lakh long-term gains exemption.

Main mix: Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 500 20. Two ways of investing:
  lump sum  ₹10 lakh on day one
  SIP       ₹25,000 every month-end
Rebalancing rules: never sell, ±5 checked in December, ±10 checked in December, every December.
Each with and without harvesting (every March, sell and rebuy Indian-equity units held over a year until the
year's long-term gains reach ₹1.25 lakh; the gain is tax-free and the cost basis steps up).
Also the old flat 12.5% assumption on the same engine, to show what the simplification hid.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/tax.py
Writes reports/tax/report.html and reports/analysis/tax_*.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.flows import FlowConfig, simulate_flows

import sys
sys.path.insert(0, str(Path(__file__).parent))
from sip import CLASS, monthly_prices  # noqa: E402

MIX = {"L": 25, "M": 35, "G": 20, "U": 20}
PLANS = {"lump": ("₹10 lakh lump sum", dict(initial=1_000_000, sip=0)),
         "sip": ("₹25,000 monthly SIP", dict(initial=0, sip=25_000))}
RULES = {"hold": ("Never sell", dict()),
         "band5": ("±5, checked in December", dict(band=0.05, check="yearly")),
         "band10": ("±10, checked in December", dict(band=0.10, check="yearly")),
         "yearly": ("Every December", dict(calendar="annual"))}
TAXMODES = {"real": ("Real rules", dict()),
            "harvest": ("Real rules + harvesting", dict(harvest=True)),
            "flat": ("Flat 12.5% (old assumption)", dict(flat=True))}
WINDOW_YEARS = 15


def run(pm, plan, rule, taxmode):
    cols = list(MIX)
    w = tuple(np.array([MIX[c] for c in cols], float) / 100)
    cfg = FlowConfig(weights=w, classes=tuple(CLASS[c] for c in cols), **PLANS[plan][1], **RULES[rule][1],
                     **TAXMODES[taxmode][1])
    return simulate_flows(pm[cols], cfg)


def row_of(r):
    g = r.gains
    during = r.total_tax - r.final_tax
    return {"xirr": r.xirr, "final_after_tax": r.final_after_tax, "invested": r.invested,
            "tax_total": r.total_tax, "tax_during": during, "tax_final": r.final_tax, "trades": r.trades,
            "harvested": r.harvested, "st_gains": g.get("eq_st", 0) + g.get("slab_st", 0),
            "lt_gains": g.get("eq_lt", 0) + g.get("oth_lt", 0), "max_dd": r.max_drawdown}


def main():
    pm = monthly_prices()
    rows = []
    for p in PLANS:
        for rl in RULES:
            for tm in TAXMODES:
                r = run(pm, p, rl, tm)
                rows.append({"plan": p, "rule": rl, "tax": tm, **row_of(r)})
    T = pd.DataFrame(rows)
    pd.set_option("display.width", 230)
    print(T.round(4).to_string(index=False))

    # rolling 15-year windows for the SIP plan: real vs harvest, per rule
    win = []
    for s0 in pm.index:
        e = s0 + pd.DateOffset(years=WINDOW_YEARS)
        if e > pm.index[-1] + pd.Timedelta(days=3):
            break
        sub = pm.loc[s0:e]
        rec = {"start": str(s0.date())}
        for p in PLANS:
            for rl in RULES:
                for tm in ("real", "harvest"):
                    r = run(sub, p, rl, tm)
                    rec[f"{p}:{rl}:{tm}"] = r.xirr
                    rec[f"{p}:{rl}:{tm}:final"] = r.final_after_tax
        win.append(rec)
    W = pd.DataFrame(win)
    stats = []
    for p in PLANS:
        for rl in RULES:
            a, b = W[f"{p}:{rl}:real"], W[f"{p}:{rl}:harvest"]
            fa, fb = W[f"{p}:{rl}:real:final"], W[f"{p}:{rl}:harvest:final"]
            stats.append({"plan": p, "rule": rl, "windows": len(W), "median_real": a.median(), "median_harvest": b.median(),
                          "worst_real": a.min(), "worst_harvest": b.min(), "gain_median_pp": (b - a).median(),
                          "gain_min_pp": (b - a).min(), "harvest_wins": float((b > a + 1e-9).mean()),
                          "extra_corpus_median": float((fb - fa).median())})
        # rule ranking under real rules
    S = pd.DataFrame(stats)
    print(S.round(4).to_string(index=False))
    rank = []
    for p in PLANS:
        for rl in RULES:
            v = W[f"{p}:{rl}:real"]
            rank.append({"plan": p, "rule": rl, "median": v.median(), "worst": v.min(),
                         "beats_hold": float((v > W[f"{p}:hold:real"] + 1e-9).mean()),
                         "beats_band5": float((v > W[f"{p}:band5:real"] + 1e-9).mean())})
    RK = pd.DataFrame(rank)
    print(RK.round(4).to_string(index=False))

    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "tax_full.csv", index=False)
    S.to_csv(out / "tax_harvest_windows.csv", index=False)
    RK.to_csv(out / "tax_rules_windows.csv", index=False)
    payload = {"start": str(pm.index[0].date()), "end": str(pm.index[-1].date()), "window_years": WINDOW_YEARS,
               "windows": len(W), "plans": {k: v[0] for k, v in PLANS.items()}, "rules": {k: v[0] for k, v in RULES.items()},
               "taxmodes": {k: v[0] for k, v in TAXMODES.items()},
               "full": json.loads(T.to_json(orient="records")), "harvest": json.loads(S.to_json(orient="records")),
               "ranking": json.loads(RK.to_json(orient="records"))}
    tpl = (Path(__file__).parent / "tax_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/tax/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
