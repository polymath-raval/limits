"""Adding 10-year government bonds to the 5-asset mix.

The 25/20/15/20/20 mix (Nifty 100 / Midcap 150 / Smallcap 250 / Gold / S&P 500)
is scaled down to make room for 0–30% in the 10-year G-Sec total-return series.
Equity, gold and S&P gains are taxed at 12.5%, bond gains at 30% (slab rate).

Two periods: Apr 2005 – Nov 2026 (bonds rebuilt from yields before 2011, see
portfolio_sim/bonds.py) and Jan 2011 – Nov 2026 (real bond index only).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/bonds_mix.py
Writes reports/analysis/bonds_mix.csv and bonds_rolling.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import max_drawdown, rolling_cagr, summarize

OUT = Path("reports/analysis")
EQ_TAX, BOND_TAX = 0.125, 0.30
BASE = np.array([25, 20, 15, 20, 20], dtype=float)

px = load_prices({
    "L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
    "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "B": "data/gsec10y_tr.csv",
    "N": "data/nifty500.csv",
}, calendar="L")
A = px[["L", "M", "S", "G", "U", "B"]]
TAX = (EQ_TAX,) * 5 + (BOND_TAX,)


def mix(bond):
    w = np.append(BASE / BASE.sum() * (1 - bond), bond)
    return tuple(w)


def cfg(w, band=None, cal=None, label=""):
    return SimConfig(weights=w, band=band, calendar=cal, tax_rate=EQ_TAX, asset_tax=TAX, label=label)


def crash(values, start, end):
    """Peak-to-trough fall inside a crisis window."""
    v = values.loc[start:end]
    return float((v / v.cummax() - 1).min())


STRATS = []
for b in (0.0, 0.10, 0.20, 0.30):
    name = f"{int(b * 100)}% bonds"
    for rule, band, cal in (("buy & hold", None, None), ("±10", .10, None), ("every year", None, "annual")):
        STRATS.append((name, rule, mix(b), band, cal))


def run(prices, period):
    rows = []
    for name, rule, w, band, cal in STRATS:
        r = simulate(prices, cfg(w, band, cal, f"{name}, {rule}"))
        s = summarize(r)
        bond_sales = [e for e in r.events if e.trades[5] < -1]   # bonds sold to buy other assets
        rows.append({
            "period": period, "mix": name, "rule": rule,
            "after_tax_cagr": s["after_tax_cagr"] * 100, "max_drawdown": s["max_drawdown"] * 100,
            "worst_year": s["worst_year"] * 100, "volatility": s["volatility"] * 100,
            "crash_2008": crash(r.values, "2007-12-01", "2009-06-30") * 100 if period.startswith("2005") else np.nan,
            "crash_2020": crash(r.values, "2020-01-01", "2020-06-30") * 100,
            "rebalances": len(r.events), "bond_sales": len(bond_sales),
            "tax_paid": s["tax_paid"], "final_after_tax": s["after_tax_if_sold"],
        })
    n5 = simulate(prices[["N"]] if "N" in prices else px[["N"]].loc[prices.index],
                  SimConfig(weights=(1.0,), band=None, tax_rate=EQ_TAX, label="Nifty 500"))
    s = summarize(n5)
    rows.append({"period": period, "mix": "Nifty 500", "rule": "buy & hold",
                 "after_tax_cagr": s["after_tax_cagr"] * 100, "max_drawdown": s["max_drawdown"] * 100,
                 "worst_year": s["worst_year"] * 100, "volatility": s["volatility"] * 100,
                 "crash_2008": crash(n5.values, "2007-12-01", "2009-06-30") * 100 if period.startswith("2005") else np.nan,
                 "crash_2020": crash(n5.values, "2020-01-01", "2020-06-30") * 100,
                 "rebalances": 0, "bond_sales": 0, "tax_paid": 0.0, "final_after_tax": s["after_tax_if_sold"]})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = run(A, "2005-04 to 2026-11") + run(A.loc["2011-01-03":], "2011-01 to 2026-11 (real bond index)")
    T = pd.DataFrame(rows)
    T.round(3).to_csv(OUT / "bonds_mix.csv", index=False)
    pd.set_option("display.width", 250)
    for per, g in T.groupby("period", sort=False):
        print(f"\n=== {per} ===")
        print(g.drop(columns=["period"]).round(2).to_string(index=False))

    roll = []
    for n in (3, 5, 7):
        n5 = rolling_cagr(px[["N"]], SimConfig(weights=(1.0,), band=None, tax_rate=EQ_TAX), n) * 100
        for name, rule, w, band, cal in STRATS:
            if rule == "buy & hold":
                continue
            v = rolling_cagr(A, cfg(w, band, cal), n) * 100
            roll.append({"window_years": n, "mix": name, "rule": rule, "windows": len(v),
                         "median": v.median(), "worst": v.min(), "p10": v.quantile(.1),
                         "best": v.max(), "pct_windows_loss": (v < 0).mean() * 100,
                         "pct_beats_nifty500": (v > n5).mean() * 100})
    R = pd.DataFrame(roll)
    R.round(3).to_csv(OUT / "bonds_rolling.csv", index=False)
    for n, g in R.groupby("window_years"):
        print(f"\n=== rolling {n}-year (2005–2026, after tax if sold) ===")
        print(g.drop(columns=["window_years"]).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
