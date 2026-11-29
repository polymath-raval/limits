"""Is the 20% bond slice worth it? Compare it with putting the same 20% into gold or the S&P 500.

Base: the 5-asset mix 25/20/15/20/20 (Nifty 100 / Midcap 150 / Smallcap 250 / Gold / S&P 500).
Variants scale it down by 20% and add 20% to bonds, gold or the S&P 500. Bond gains taxed at 30%,
everything else at 12.5%, after tax if sold. Three periods: Apr 2005 – Nov 2026, Apr 2005 – Dec 2024
(before gold's 2025 rally) and Jan 2011 – Nov 2026 (real bond index only).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/bonds_vs_gold.py
Writes reports/analysis/bonds_vs_gold.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import summarize

px = load_prices({
    "L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
    "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "B": "data/gsec10y_tr.csv",
}, calendar="L")
MIXES = {
    "5-asset 25/20/15/20/20": [25, 20, 15, 20, 20, 0],
    "+20% bonds (20/16/12/16/16 + 20 bonds)": [20, 16, 12, 16, 16, 20],
    "+20% gold instead (20/16/12/36/16)": [20, 16, 12, 36, 16, 0],
    "+20% S&P 500 instead (20/16/12/16/36)": [20, 16, 12, 16, 36, 0],
}
RULES = {
    "every year": dict(band=None, calendar="annual"),
    "±10 checked quarter-end": dict(band=0.10, check="quarterly"),
    "±5 checked year-end": dict(band=0.05, check="yearly"),
}
PERIODS = {
    "2005-04 to 2026-11": px,
    "2005-04 to 2024-12 (before 2025 gold rally)": px.loc[:"2024-12-31"],
    "2011-01 to 2026-11 (real bond index)": px.loc["2011-01-03":],
}
TAX = (0.125,) * 5 + (0.30,)


def main():
    rows = []
    for per, p in PERIODS.items():
        for rule, kw in RULES.items():
            for mix, w in MIXES.items():
                cfg = SimConfig(weights=tuple(np.array(w, float) / 100), tax_rate=0.125, asset_tax=TAX, **kw)
                s = summarize(simulate(p, cfg))
                rows.append({"period": per, "rule": rule, "mix": mix, "after_tax_cagr": s["after_tax_cagr"] * 100,
                             "max_drawdown": s["max_drawdown"] * 100, "worst_year": s["worst_year"] * 100,
                             "volatility": s["volatility"] * 100, "rebalances": s["rebalances"]})
    T = pd.DataFrame(rows)
    out = Path("reports/analysis")
    out.mkdir(parents=True, exist_ok=True)
    T.round(3).to_csv(out / "bonds_vs_gold.csv", index=False)
    pd.set_option("display.width", 220)
    for (per, rule), g in T.groupby(["period", "rule"], sort=False):
        print(f"\n== {per} | {rule}")
        print(g.drop(columns=["period", "rule"]).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
