"""The four goals, as pass/fail tests (the same rules and thresholds as Mix Lab's scorecard).

1. Best return per unit of risk: return ÷ volatility and return ÷ worst fall beat every part.
2. Better than its parts: beats the same mix left untouched (better return ÷ volatility, return not lower by more than
   0.25 pts), and has better return ÷ volatility than each part in at least 60% of rolling windows (5 and 7 years;
   3 and 5 for periods under 7 years).
3. A real cushion in falls: smaller worst fall, milder worst 12 months and shorter time below a previous peak than every
   equity part (Nifty 100, Midcap 150, S&P 500), and no more than 60% of Nifty 100's falling months.
4. Not much return given up, a smoother ride: return within 1.5 pts a year of Midcap 150, at least Nifty 100's and
   Nifty 500's, and an Ulcer index (depth × length of dips) at most 55% of Nifty 100's.

Returns are XIRR after all tax (= after-tax CAGR for a lump sum); risk measures use month-end values per unit.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from .flows import FlowResult
from .study import mix as named, run_mix, windows

PARTS = ["L", "M", "G", "U"]
EQUITY = ["L", "M", "U"]
BENCH = "N"
THRESHOLDS = {"beat_share": 0.60, "giveup_vs_mid": 0.015, "ulcer_ratio": 0.55, "capture": 0.60, "bh_tolerance": 0.0025}


def stats(r: FlowResult) -> dict:
    nav = r.nav.to_numpy(dtype=float)
    rets = nav[1:] / nav[:-1] - 1
    dd = nav / np.maximum.accumulate(nav) - 1
    vol = float(np.std(rets, ddof=1) * np.sqrt(12))
    w12 = (nav[12:] / nav[:-12] - 1).min() if len(nav) > 12 else np.nan
    peak, start, best = nav[0], 0, 0
    for i, v in enumerate(nav):
        if v >= peak:
            best = max(best, i - start); peak, start = v, i
    underwater = max(best, len(nav) - 1 - start)
    ret = r.xirr
    return {"ret": ret, "vol": vol, "max_dd": float(dd.min()), "worst_12m": float(w12), "underwater": int(underwater),
            "ulcer": float(np.sqrt(np.mean((100 * dd) ** 2))), "neg_months": float((rets < 0).mean()),
            "per_vol": ret / vol, "per_dd": ret / abs(float(dd.min())), "nav": nav}


def capture(mix_nav: np.ndarray, bench_nav: np.ndarray) -> float:
    a, b = mix_nav[1:] / mix_nav[:-1] - 1, bench_nav[1:] / bench_nav[:-1] - 1
    down = b < 0
    return float(a[down].sum() / b[down].sum())


def score(pm: pd.DataFrame, run: Callable, untouched: Callable, start=None, end=None, part_cache: dict | None = None,
          parts: list | None = None) -> dict:
    """Score a strategy on the four goals over [start, end].

    run(s, e) -> FlowResult for the strategy; untouched(s, e) -> FlowResult for the same mix never rebalanced (for a
    strategy with moving weights, its base mix left untouched).
    """
    T = THRESHOLDS
    PARTS = parts or globals()["PARTS"]                  # e.g. ["L", "M", "G", "W"] when MSCI World replaces the S&P 500
    EQUITY = [a for a in PARTS if a != "G"]
    cache = {} if part_cache is None else part_cache
    idx = pm.index
    s0 = idx[0] if start is None else idx[idx >= pd.Timestamp(start)][0]
    e0 = idx[-1] if end is None else idx[idx <= pd.Timestamp(end)][-1]

    def part(a, s, e):
        k = (a, s, e)
        if k not in cache:
            cache[k] = stats(run_mix(pm, {a: 100}, s, e))
        return cache[k]

    mix, bh = stats(run(s0, e0)), stats(untouched(s0, e0))
    P = {a: part(a, s0, e0) for a in PARTS + [BENCH]}
    span = (e0 - s0).days / 365.25
    ys = [5, 7] if span >= 7 else [3, 5] if span >= 5 else [3]
    sub = idx[(idx >= s0) & (idx <= e0)]
    wins = {}
    for y in ys:
        W = list(windows(sub, y))
        m = [stats(run(s, e))["per_vol"] for s, e in W]
        wins[y] = {a: float(np.mean([m[k] > part(a, s, e)["per_vol"] for k, (s, e) in enumerate(W)])) if W else np.nan for a in PARTS}
        wins[y]["n"] = len(W)
    cap = capture(mix["nav"], P["L"]["nav"])
    g1 = {a: bool(mix["per_vol"] > P[a]["per_vol"] and mix["per_dd"] > P[a]["per_dd"]) for a in PARTS}
    bh_ok = bool(mix["per_vol"] >= bh["per_vol"] and mix["ret"] >= bh["ret"] - T["bh_tolerance"])
    g2 = {a: all(wins[y][a] >= T["beat_share"] for y in ys) for a in PARTS}
    g3 = {a: bool(mix["max_dd"] > P[a]["max_dd"] and mix["worst_12m"] > P[a]["worst_12m"] and mix["underwater"] < P[a]["underwater"]) for a in EQUITY}
    g4 = {"mid": mix["ret"] >= P["M"]["ret"] - T["giveup_vs_mid"], "l": mix["ret"] >= P["L"]["ret"], "n": mix["ret"] >= P[BENCH]["ret"],
          "ulcer": mix["ulcer"] <= T["ulcer_ratio"] * P["L"]["ulcer"]}
    passes = [all(g1.values()), bh_ok and all(g2.values()), all(g3.values()) and cap <= T["capture"], all(g4.values())]
    strip = lambda d: {k: v for k, v in d.items() if k != "nav"}
    return {"start": str(s0.date()), "end": str(e0.date()), "passes": passes, "n_pass": int(sum(passes)),
            "verdict": "Approved" if all(passes) else "Approved with caveats" if sum(passes) == 3 else "Rejected",
            "mix": strip(mix), "untouched": strip(bh), "parts": {a: strip(v) for a, v in P.items()}, "windows": wins, "years": ys,
            "capture": cap, "g1": g1, "bh_ok": bh_ok, "g2": g2, "g3": g3, "g4": g4}


def score_mix(pm: pd.DataFrame, weights: dict | str, start=None, end=None, part_cache=None, parts=None, **kw) -> dict:
    """Score a fixed mix (±5 band checked each December by default)."""
    w = named(weights).weights if isinstance(weights, str) else weights
    return score(pm, lambda s, e: run_mix(pm, w, s, e, **kw), lambda s, e: run_mix(pm, w, s, e, band=None),
                 start, end, part_cache, parts)
