"""Experiment 1: trend filter. Hold each part only while it is above its 10-month average; otherwise park that slice
in a liquid fund (or an arbitrage fund).

Base: equal weight Nifty 100 / Midcap 150 / Gold / S&P 500, ±5 checked each December. Each month-end, a part whose
month-end price is below the average of its last 10 month-end prices is moved to the parking fund; it comes back when
it closes above again. Signals use only prices known at that month-end (traded at that close); a variant trades a month
later to show how sensitive the result is to that.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/trend.py
Writes reports/experiments/trend/report.html and reports/analysis/experiment_trend.csv.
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


def signals(sig: pd.DataFrame, months: int = 10, lag: int = 0) -> pd.DataFrame:
    """1 = above its 10-month average (hold), 0 = below (park). lag = trade that many months later."""
    sma = sig[RISKY].rolling(months).mean()
    on = (sig[RISKY] >= sma).astype(float)
    on[sma.isna()] = 1.0
    return on.shift(lag).fillna(1.0)


def schedule(on: pd.DataFrame, index, park: str, filtered=RISKY) -> pd.DataFrame:
    on = on.reindex(index, method="ffill")
    rows = []
    for d in index:
        w = {a: BASE[a] / 100 * (on.at[d, a] if a in filtered else 1.0) for a in RISKY}
        w[park] = 1.0 - sum(w.values())
        rows.append(w)
    return pd.DataFrame(rows, index=index).fillna(0.0)


def whipsaws(on: pd.DataFrame, index, filtered=RISKY) -> int:
    """Times a part was parked and bought back within 3 months."""
    on = on.reindex(index, method="ffill")
    n = 0
    for a in filtered:
        s = on[a].to_numpy()
        for i in range(1, len(s)):
            if s[i - 1] == 1 and s[i] == 0 and (s[i + 1:i + 4] == 1).any():
                n += 1
    return n


def main():
    pm, sig = prices()
    on, on_lag = signals(sig), signals(sig, lag=1)
    idx = pm.index
    strats = [
        Strategy("base", "Equal weight, always invested (base)", BASE, ref=True),
        Strategy("tf_all", "Trend filter on all four → liquid fund", schedule=schedule(on, idx, "LQ")),
        Strategy("tf_eq", "Trend filter on equity only (gold always held) → liquid fund", schedule=schedule(on, idx, "LQ", ["L", "M", "U"])),
        Strategy("tf_arb", "Trend filter on all four → arbitrage fund", schedule=schedule(on, idx, "AR")),
        Strategy("tf_lag", "Trend filter on all four, traded a month later → liquid fund", schedule=schedule(on_lag, idx, "LQ")),
        Strategy("n500", "Nifty 500 index fund only", {"N": 100}, ref=True),
    ]
    ws = {"tf_all": whipsaws(on, idx), "tf_eq": whipsaws(on, idx, ["L", "M", "U"]), "tf_arb": whipsaws(on, idx),
          "tf_lag": whipsaws(on_lag, idx)}
    parked = {a: float(1 - on.reindex(idx, method="ffill")[a].mean()) for a in RISKY}

    def verdict(T, C, roll):
        b, a, q, e, lg, n = (T.loc[k] for k in ("base", "tf_all", "tf_arb", "tf_eq", "tf_lag", "n500"))
        gfc = next(c for c in C if c["name"].startswith("2008"))["ret"]
        cov = next(c for c in C if c["name"].startswith("COVID"))["ret"]
        best = max(("tf_all", "tf_eq", "tf_arb"), key=lambda k: T.loc[k, "per_vol"])
        return [
            f"<b>Falls: {'smaller' if a.max_dd > b.max_dd else 'not smaller'}.</b> Worst fall {pct(a.max_dd, 0)} with the filter vs {pct(b.max_dd, 0)} always invested; in the 2008 crisis {pct(gfc['tf_all'], 0)} vs {pct(gfc['base'], 0)}. In the fast COVID crash it {'helped little' if abs(cov['tf_all'] - cov['base']) < 0.04 else 'helped less'}: {pct(cov['tf_all'], 0)} vs {pct(cov['base'], 0)}; a month-end signal only reacts once a fall is under way, so it protects most in long, grinding declines.",
            f"<b>Return: {pts(a.cagr - b.cagr)} a year after tax</b> ({pct(a.cagr, 2)} vs {pct(b.cagr, 2)}). Return ÷ volatility {a.per_vol:.2f} vs {b.per_vol:.2f}; Ulcer index {a.ulcer:.1f} vs {b.ulcer:.1f}.",
            f"<b>Cost of trading:</b> {int(a.trades)} rebalances vs {int(b.trades)}, {ws['tf_all']} whipsaws (parked and bought back within 3 months), {pct(a.exposure, 0)} of the time invested on average. Tax paid {a.tax / 1e5:.1f} L vs {b.tax / 1e5:.1f} L, including {a.st_gains / 1e5:.1f} L of short-term gains taxed at 20–30%.",
            f"<b>Rolling 5-year windows:</b> the filter beat always-invested in {pct(a.r5_ahead, 0)} of them (median {pct(a.r5_median)} vs {pct(b.r5_median)}, worst {pct(a.r5_worst)} vs {pct(b.r5_worst)}).",
            f"<b>Variants:</b> parking in an arbitrage fund instead (taxed as equity) gave {pct(q.cagr, 2)}; filtering only the equity parts and always holding gold gave {pct(e.cagr, 2)} with a worst fall of {pct(e.max_dd, 0)}; trading a month later gave {pct(lg.cagr, 2)} and {pct(lg.max_dd, 0)}, so the result {'depends' if abs(lg.cagr - a.cagr) > 0.01 else 'does not depend much'} on trading at the signal's own close. Best return per risk: {T.loc[best, 'name']}.",
        ]

    method = [
        "Signal: each month-end, a part is held if its month-end index level (after fund costs) is at or above the average of its last 10 month-ends, and parked otherwise. The 10-month rule follows Faber (2007), 'A Quantitative Approach to Tactical Asset Allocation'. Signals use history from April 2005, so they are ready when the test starts in July 2006.",
        "When a signal changes, the portfolio is rebalanced to the new targets that month (selling the part being parked, or the parking fund when it comes back); otherwise the usual ±5 check each December.",
        f"Average share of time parked over the test: Nifty 100 {pct(parked['L'], 0)}, Midcap 150 {pct(parked['M'], 0)}, gold {pct(parked['G'], 0)}, S&P 500 {pct(parked['U'], 0)}.",
    ]
    build("trend", "Trend filter: step aside when a part falls below its 10-month average",
          "Does parking a part in a liquid fund while it is below its 10-month average cut the big falls, and what does it cost after tax?",
          strats, verdict, method, extra={"whipsaws": ws})


if __name__ == "__main__":
    main()
