"""Experiment 2: volatility targeting. Scale the share in the four parts so the portfolio's volatility stays near a
target; hold the rest in an arbitrage fund (or a liquid fund).

Base: equal weight Nifty 100 / Midcap 150 / Gold / S&P 500, ±5 checked each December. Each month-end, the equal-weight
mix's volatility over the previous 12 months is estimated from monthly returns; the share in the parts is
target ÷ estimate, capped at 100% (no borrowing) and rounded down to 10% steps so small wiggles don't cause trades.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/voltarget.py
Writes reports/experiments/voltarget/report.html and reports/analysis/experiment_voltarget.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from experiments import BASE, RISKY, Strategy, build, prices  # noqa: E402

pct = lambda x, d=1: f"{x * 100:.{d}f}%".replace("-", "−")
pts = lambda x: f"{'+' if x >= 0 else '−'}{abs(x) * 100:.1f} pts"
LOOKBACK = 12


def share_series(sig: pd.DataFrame, target: float, step: float = 0.10) -> pd.Series:
    w = np.array([BASE[a] for a in RISKY], float) / 100
    mix = (sig[RISKY].pct_change() * w).sum(axis=1, min_count=4)
    vol = mix.rolling(LOOKBACK).std() * np.sqrt(12)
    s = (target / vol).clip(upper=1.0)
    s = np.floor(s / step + 1e-9) * step
    return s.fillna(1.0).clip(lower=0.0)


def schedule(share: pd.Series, index, park: str) -> pd.DataFrame:
    sh = share.reindex(index, method="ffill")
    rows = [{**{a: BASE[a] / 100 * sh[d] for a in RISKY}, park: 1 - sh[d]} for d in index]
    return pd.DataFrame(rows, index=index)


def main():
    pm, sig = prices()
    idx = pm.index
    shares = {t: share_series(sig, t) for t in (0.08, 0.10, 0.12)}
    strats = [
        Strategy("base", "Equal weight, always invested (base)", BASE, ref=True),
        Strategy("vt10", "Target 10% volatility → arbitrage fund", schedule=schedule(shares[0.10], idx, "AR")),
        Strategy("vt8", "Target 8% volatility → arbitrage fund", schedule=schedule(shares[0.08], idx, "AR")),
        Strategy("vt12", "Target 12% volatility → arbitrage fund", schedule=schedule(shares[0.12], idx, "AR")),
        Strategy("vt10_lq", "Target 10% volatility → liquid fund", schedule=schedule(shares[0.10], idx, "LQ")),
        Strategy("n500", "Nifty 500 index fund only", {"N": 100}, ref=True),
    ]
    realised = {}

    def verdict(T, C, roll):
        b, v, v8, v12, lq, n = (T.loc[k] for k in ("base", "vt10", "vt8", "vt12", "vt10_lq", "n500"))
        gfc = next(c for c in C if c["name"].startswith("2008"))["ret"]
        cov = next(c for c in C if c["name"].startswith("COVID"))["ret"]
        return [
            f"<b>Smoother? Volatility {pct(v.vol)} vs {pct(b.vol)}</b> for always invested (target 10%); worst fall {pct(v.max_dd, 0)} vs {pct(b.max_dd, 0)}; Ulcer index {v.ulcer:.1f} vs {b.ulcer:.1f}. In 2008: {pct(gfc['vt10'], 0)} vs {pct(gfc['base'], 0)}; in the COVID crash {pct(cov['vt10'], 0)} vs {pct(cov['base'], 0)}.",
            f"<b>Return: {pts(v.cagr - b.cagr)} a year after tax</b> ({pct(v.cagr, 2)} vs {pct(b.cagr, 2)}), with {pct(v.exposure, 0)} invested on average. Return ÷ volatility {v.per_vol:.2f} vs {b.per_vol:.2f}.",
            f"<b>Trading and tax:</b> {int(v.trades)} rebalances vs {int(b.trades)}; tax {v.tax / 1e5:.1f} L vs {b.tax / 1e5:.1f} L, of which {v.st_gains / 1e5:.1f} L short-term gains.",
            f"<b>Other targets:</b> 8% gave {pct(v8.cagr, 2)} with a {pct(v8.max_dd, 0)} worst fall ({pct(v8.exposure, 0)} invested); 12% gave {pct(v12.cagr, 2)} and {pct(v12.max_dd, 0)} ({pct(v12.exposure, 0)} invested). Parking in a liquid fund instead of an arbitrage fund: {pct(lq.cagr, 2)} (slab-rate tax on the parked money).",
            f"<b>Rolling 5-year windows:</b> the 10% target beat always-invested in {pct(v.r5_ahead, 0)} of them (median {pct(v.r5_median)} vs {pct(b.r5_median)}, worst {pct(v.r5_worst)} vs {pct(b.r5_worst)}).",
        ]

    method = [
        f"Estimate: each month-end, the standard deviation of the equal-weight mix's monthly returns over the previous {LOOKBACK} months, a year (×√12). Share in the parts = target ÷ estimate, at most 100%, rounded down to 10% steps; the rest goes to the parking fund. Estimates use history from April 2005, so they are ready when the test starts.",
        "The four parts keep their equal weights inside the invested share. When the share changes, the portfolio is rebalanced that month; otherwise the usual ±5 check each December.",
        "The equal-weight mix's own volatility over the whole period was about 12–13%, so a 10% target mostly trims exposure after turbulent spells.",
    ]
    build("voltarget", "Volatility targeting: hold less when markets are rough",
          "Does keeping the portfolio's volatility near a target give a smoother ride with fewer dips, and what does it cost after tax?",
          strats, verdict, method, exposure_label="Share invested in the four parts (the rest in the parking fund)",
          extra={"targets": {str(k): [round(float(x), 2) for x in s.reindex(idx, method='ffill')] for k, s in shares.items()}})


if __name__ == "__main__":
    main()
