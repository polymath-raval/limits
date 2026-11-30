"""Walk-forward test of allocation methods for Nifty 100 / Midcap 150 / Gold / S&P 500 (no small caps).

Each December every method sets its target weights from the previous LOOKBACK months of returns only (no peeking).
The portfolio then follows the engine used everywhere else: ±5 band checked each December against the current
target, real Indian tax (FIFO lots, 20% / 12.5%, ₹1.25 lakh exemption, slab 30% for short-term gold and S&P 500),
index-fund costs, everything sold and taxed at the end. Results count only what happened after each decision.

Methods (long only, each asset 0–50%, 5% steps):
  equal       25 / 25 / 25 / 25, never re-estimated
  invvol      weight ∝ 1 / volatility
  riskparity  each asset contributes the same share of portfolio risk
  maxdiv      maximum diversification ratio (Choueifaty)
  minvar      lowest portfolio volatility
  maxsharpe   highest (return − 6%) / volatility, with returns and covariances shrunk 50% toward their averages
Fixed references: the growth mix A 25/35/20/20, and risk parity chosen with hindsight from all 2005–2026 data
(20/15/35/30), plus Nifty 500 alone.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/walkforward.py
Writes reports/walkforward/report.html and reports/analysis/walkforward_*.csv.
"""
from __future__ import annotations

import itertools
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.study import (NAMES as ALL_NAMES, OUT, SIP, cagr, mix as named, monthly_prices, records, render, risk,
                                 run_mix, windows)

ASSETS = ["L", "M", "G", "U"]
NAMES = {a: ALL_NAMES[a] for a in ASSETS}
LOOKBACK = 60
CAP, STEP, RF, SHRINK = 0.50, 5, 0.06, 0.5
METHODS = {
    "a": "Growth mix (A), fixed 25/35/20/20",
    "equal": "Equal weight 25 each",
    "invvol": "Inverse volatility",
    "riskparity": "Risk parity",
    "maxdiv": "Max diversification",
    "minvar": "Minimum variance",
    "maxsharpe": "Max Sharpe (shrunk)",
    "rp_hindsight": "Risk parity with hindsight, fixed 20/15/35/30",
    "n500": "Nifty 500 index fund only",
}
FIXED = {"a": [25, 35, 20, 20], "equal": [25, 25, 25, 25], "rp_hindsight": [20, 15, 35, 30]}
WINDOWS = (3, 5, 7)
CANDIDATES = {"a": [25, 35, 20, 20], "b": [25, 20, 25, 30], "equal": [25, 25, 25, 25], "rp_hindsight": [20, 15, 35, 30]}

GRID = np.array([w for w in itertools.product(range(0, int(CAP * 100) + 1, STEP), repeat=4) if sum(w) == 100]) / 100


def weights_for(method: str, R: pd.DataFrame) -> np.ndarray:
    if method in FIXED:
        return np.array(FIXED[method], float) / 100
    C = R.cov().to_numpy() * 12
    vol = np.sqrt(np.diag(C))
    if method == "invvol":
        w = (1 / vol) / (1 / vol).sum()
        for _ in range(10):                                   # respect the cap
            over = w > CAP
            if not over.any():
                break
            w[over] = CAP
            w[~over] *= (1 - CAP * over.sum()) / w[~over].sum()
        return w
    pv = np.sqrt(np.einsum("ij,jk,ik->i", GRID, C, GRID))
    if method == "minvar":
        return GRID[np.argmin(pv)]
    if method == "maxdiv":
        return GRID[np.argmax(GRID @ vol / pv)]
    if method == "riskparity":
        rc = GRID * (GRID @ C) / pv[:, None] ** 2
        return GRID[np.argmin(((rc - 0.25) ** 2).sum(1))]
    if method == "maxsharpe":
        mu = (1 + R.mean().to_numpy()) ** 12 - 1
        mu = (1 - SHRINK) * mu + SHRINK * mu.mean()
        Cs = (1 - SHRINK) * C + SHRINK * np.diag(np.diag(C))
        ps = np.sqrt(np.einsum("ij,jk,ik->i", GRID, Cs, GRID))
        return GRID[np.argmax((GRID @ mu - RF) / ps)]
    raise ValueError(method)


def schedule_for(method: str, pm: pd.DataFrame, lookback: int | None, start: pd.Timestamp) -> pd.DataFrame:
    R = pm[ASSETS].pct_change()
    rows = {}
    for d in pm.index[(pm.index.month == 12) & (pm.index >= start)]:
        hist = R.loc[:d].dropna()
        hist = hist if lookback is None else hist.iloc[-lookback:]
        rows[d] = weights_for(method, hist)
    return pd.DataFrame(rows, index=ASSETS).T


def run(pm, method, sched, start, end, initial=1_000_000.0, sip=0.0):
    if method == "n500":
        return run_mix(pm, named("n500"), start, end, initial=initial, sip=sip)
    w0 = sched.loc[:start].iloc[-1]
    return run_mix(pm, {a: float(w0[a]) for a in ASSETS}, start, end, initial=initial, sip=sip, schedule=sched)


def metrics(r):
    return {"cagr": cagr(r), **risk(r), "trades": r.trades, "tax": r.total_tax}


def job(args):
    pm, method, sched, start = args
    end = pm.index[-1]
    full = metrics(run(pm, method, sched, start, end))
    full["sip_xirr"] = run(pm, method, sched, start, end, initial=0.0, sip=SIP).xirr
    e24 = pm.index[pm.index <= "2024-12-31"][-1]                 # before the 2025-26 gold rally
    full["cagr_to_2024"] = cagr(run(pm, method, sched, start, e24))
    roll = {}
    for y in WINDOWS:
        roll[y] = [cagr(run(pm, method, sched, s0, e)) for s0, e in windows(pm.index[pm.index >= start], y)]
    return method, full, roll


def sens_job(args):
    pm, method, lookback, start = args
    sched = schedule_for(method, pm, lookback or None, start) if method != "n500" else None
    return method, lookback, metrics(run(pm, method, sched, start, pm.index[-1]))


def main():
    pm = monthly_prices()
    first = pm.index[LOOKBACK]                                # first date with LOOKBACK months of returns behind it
    start = pm.index[(pm.index.month == 12) & (pm.index >= first)][0]
    scheds = {m: (schedule_for(m, pm, LOOKBACK, start) if m != "n500" else None) for m in METHODS}
    with Pool(4) as pool:
        res = pool.map(job, [(pm, m, scheds[m], start) for m in METHODS])
        s_start = pm.index[(pm.index.month == 12) & (pm.index >= pm.index[120])][0]
        sens = pool.map(sens_job, [(pm, m, lb, s_start) for m in METHODS if m not in FIXED and m != "n500"
                                   for lb in (36, 60, 120, None)] + [(pm, m, 0, s_start) for m in ("a", "equal", "rp_hindsight", "n500")])
    rows, rolling = [], {}
    for m, full, roll in res:
        avg = scheds[m].mean().to_dict() if scheds[m] is not None else {}
        row = {"method": m, **full, **{f"avg_{k}": v for k, v in avg.items()}}
        if scheds[m] is not None:
            row["turnover"] = float(scheds[m].diff().abs().sum(axis=1).iloc[1:].mean() / 2)
        for y, v in roll.items():
            a = np.array(v)
            row.update({f"r{y}_median": float(np.median(a)), f"r{y}_worst": float(a.min()), f"r{y}_p10": float(np.percentile(a, 10)),
                        f"r{y}_neg": float((a < 0).mean()), f"r{y}_n": len(a)})
        rows.append(row)
        rolling[m] = {str(y): [round(x, 5) for x in v] for y, v in roll.items()}
    T = pd.DataFrame(rows)
    # head-to-head vs the growth mix A in rolling windows
    for y in WINDOWS:
        base = np.array(rolling["a"][str(y)])
        T[f"r{y}_beats_a"] = [float((np.array(rolling[m][str(y)]) > base + 1e-9).mean()) for m in T.method]
    S = pd.DataFrame([{"method": m, "lookback": "fixed" if lb == 0 else "all history" if lb is None else f"{lb} months", **mt} for m, lb, mt in sens])
    out = OUT; out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "walkforward.csv", index=False)
    S.to_csv(out / "walkforward_lookback.csv", index=False)
    W = pd.concat({m: s for m, s in scheds.items() if s is not None}, names=["method", "date"]).reset_index()
    W.to_csv(out / "walkforward_weights.csv", index=False)
    pd.set_option("display.width", 250)
    print(T[["method", "cagr", "cagr_to_2024", "sip_xirr", "vol", "max_dd", "worst_12m", "r5_median", "r5_worst", "r7_worst", "r5_beats_a",
             "avg_L", "avg_M", "avg_G", "avg_U", "turnover", "trades"]].round(3).to_string(index=False))
    print(S.pivot(index="method", columns="lookback", values="cagr").round(4))
    print(S.pivot(index="method", columns="lookback", values="max_dd").round(3))

    # fixed candidate mixes over the whole 2005-2026 period, including 2008 (in-sample: for scale, not proof)
    full_rows = []
    for k, w in CANDIDATES.items():
        sch = pd.DataFrame([np.array(w, float) / 100], index=[pm.index[0]], columns=ASSETS)
        for lab, e in (("2005–2026", pm.index[-1]), ("2005–2024", pm.index[pm.index <= "2024-12-31"][-1])):
            full_rows.append({"mix": k, "weights": w, "period": lab, **metrics(run(pm, "x", sch, pm.index[0], e))})
    for lab, e in (("2005–2026", pm.index[-1]), ("2005–2024", pm.index[pm.index <= "2024-12-31"][-1])):
        full_rows.append({"mix": "n500", "weights": None, "period": lab, **metrics(run(pm, "n500", None, pm.index[0], e))})
    F = pd.DataFrame(full_rows)
    F.to_csv(out / "walkforward_fixed_full.csv", index=False)
    print(F[["mix", "period", "cagr", "vol", "max_dd", "worst_12m"]].round(3).to_string(index=False))

    payload = {"fixed_full": records(F), "start": str(start.date()), "end": str(pm.index[-1].date()), "lookback": LOOKBACK, "sens_start": str(s_start.date()),
               "methods": METHODS, "assets": NAMES, "cap": CAP, "rf": RF, "shrink": SHRINK,
               "rows": records(T), "sens": records(S),
               "weights": {m: {"dates": [str(d.date())[:4] for d in s.index], **{a: s[a].round(3).tolist() for a in ASSETS}}
                           for m, s in scheds.items() if s is not None and m not in FIXED},
               "rolling": rolling, "windows": list(WINDOWS)}
    render(Path(__file__).parent / "walkforward_template.html", payload, "reports/walkforward/report.html")


if __name__ == "__main__":
    main()
