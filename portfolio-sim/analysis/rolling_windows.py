"""Rolling 3-, 5- and 7-year after-tax CAGR for every strategy in FINDINGS.md.

Each window starts on the first trading day of a month with a fresh ₹1 lakh,
rebalancing restarts in each window, and the result is after tax if sold.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/rolling_windows.py
Writes reports/analysis/rolling_{N}y_all.csv (one column per strategy) and
reports/analysis/summary_windows.csv (one row per strategy and window).
"""
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices
from portfolio_sim.metrics import rolling_cagr

YEARS = (3, 5, 7)
OUT = Path("reports/analysis")

px = load_prices({
    "L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
    "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "N": "data/nifty500.csv",
    "LM": "data/niftylargemidcap250.csv",
}, calendar="L")
A = px[["L", "M", "S", "G", "U"]]


def C(w, band=None, cal=None, check="daily"):
    w = np.asarray(w, dtype=float)
    return SimConfig(weights=tuple(w / w.sum()), band=band, calendar=cal, tax_rate=0.125, check=check)


# (group, label, prices, config); weights are Large/Mid/Small/Gold/S&P
STRATEGIES = [
    ("Benchmark", "Nifty 500 buy & hold", px[["N"]], C([1])),
    ("Single index", "100% Nifty 100", px[["L"]], C([1])),
    ("Single index", "100% Midcap 150", px[["M"]], C([1])),
    ("Single index", "100% Smallcap 250", px[["S"]], C([1])),
    ("Single index", "100% Gold", px[["G"]], C([1])),
    ("Single index", "100% S&P 500", px[["U"]], C([1])),
    ("India only", "33/33/33 buy & hold", A, C([1, 1, 1, 0, 0])),
    ("India only", "33/33/33 ±10", A, C([1, 1, 1, 0, 0], .10)),
    ("India only", "33/33/33 every year", A, C([1, 1, 1, 0, 0], None, "annual")),
    ("India only", "50/30/20 ±10", A, C([50, 30, 20, 0, 0], .10)),
    ("With gold & S&P", "25/20/15/20/20 buy & hold", A, C([25, 20, 15, 20, 20])),
    ("With gold & S&P", "25/20/15/20/20 ±10", A, C([25, 20, 15, 20, 20], .10)),
    ("With gold & S&P", "25/20/15/20/20 every year", A, C([25, 20, 15, 20, 20], None, "annual")),
    ("With gold & S&P", "20 each ±10", A, C([1, 1, 1, 1, 1], .10)),
    ("With gold & S&P", "40/20/10/15/15 ±10", A, C([40, 20, 10, 15, 15], .10)),
    # chosen mix (B) and the alternatives it was picked from; ±5 checked at year-end
    ("Chosen", "B: LargeMidcap 250 45 / Gold 25 / S&P 30 ±5 year-end", px[["LM", "G", "U"]], C([45, 25, 30], .05, None, "yearly")),
    ("Chosen", "A: Nifty 100 25 / Midcap 35 / Gold 20 / S&P 20 ±5 year-end", px[["L", "M", "G", "U"]], C([25, 35, 20, 20], .05, None, "yearly")),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in YEARS:
        R = pd.DataFrame({label: rolling_cagr(p, cfg, n) for _, label, p, cfg in STRATEGIES}) * 100
        R.round(3).to_csv(OUT / f"rolling_{n}y_all.csv", index_label="start")
        bench = R["Nifty 500 buy & hold"]
        for group, label, *_ in STRATEGIES:
            v = R[label]
            rows.append({
                "window_years": n, "group": group, "strategy": label, "windows": len(v),
                "median": v.median(), "worst": v.min(), "worst_start": v.idxmin().date(),
                "p10": v.quantile(.1), "best": v.max(),
                "pct_windows_loss": (v < 0).mean() * 100,
                "pct_beats_nifty500": np.nan if label == bench.name else (v > bench).mean() * 100,
            })
        print(f"{n}y: {len(R)} windows, starts {R.index[0].date()} → {R.index[-1].date()}")
    S = pd.DataFrame(rows)
    S.round(2).to_csv(OUT / "summary_windows.csv", index=False)
    pd.set_option("display.width", 220)
    for n in YEARS:
        print(f"\n=== {n}-year windows ===")
        print(S[S.window_years == n].drop(columns=["window_years", "group"]).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
