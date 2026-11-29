"""How often to check drift: daily, month-end, quarter-end or year-end.

For the 5-asset mix (25/20/15/20/20) and the 6-asset mix with 20% bonds, each
band (±5, ±10) is checked at each frequency; "every year" (always rebalance)
is shown for comparison. Apr 2005 – Nov 2026, after tax if sold.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/check_frequency.py
Writes reports/analysis/check_frequency.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import rolling_cagr, summarize

OUT = Path("reports/analysis")
px = load_prices({
    "L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
    "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "B": "data/gsec10y_tr.csv",
}, calendar="L")
w5 = np.array([25, 20, 15, 20, 20.]) / 100
MIXES = {
    "5-asset 25/20/15/20/20": (px[["L", "M", "S", "G", "U"]], tuple(w5), None),
    "6-asset with 20% bonds": (px, tuple(np.append(w5 * 0.8, 0.2)), (0.125,) * 5 + (0.30,)),
}


def main():
    rows = []
    for mix, (p, w, atax) in MIXES.items():
        rules = [(f"±{int(b * 100)}, checked {c}", dict(band=b, check=c))
                 for b in (0.05, 0.10) for c in ("daily", "monthly", "quarterly", "yearly")]
        rules.append(("every year (always rebalance)", dict(band=None, calendar="annual")))
        for label, kw in rules:
            cfg = SimConfig(weights=w, tax_rate=0.125, asset_tax=atax, **kw)
            s = summarize(simulate(p, cfg))
            r3, r7 = rolling_cagr(p, cfg, 3) * 100, rolling_cagr(p, cfg, 7) * 100
            rows.append({"mix": mix, "rule": label, "after_tax_cagr": s["after_tax_cagr"] * 100,
                         "max_drawdown": s["max_drawdown"] * 100, "rebalances": s["rebalances"],
                         "tax_paid": s["tax_paid"], "roll3_worst": r3.min(), "roll3_loss_pct": (r3 < 0).mean() * 100,
                         "roll7_median": r7.median(), "roll7_worst": r7.min()})
    T = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    T.round(3).to_csv(OUT / "check_frequency.csv", index=False)
    pd.set_option("display.width", 220)
    for mix, g in T.groupby("mix", sort=False):
        print(f"\n=== {mix} ===")
        print(g.drop(columns="mix").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
