"""Rupee stress test: what if the rupee stops falling against the dollar?

Gold and the S&P 500 are held in rupees, so part of their 2005–2026 return came from the rupee falling from ₹43.7 to
₹93 per dollar (about 3.5% a year). Here the USD/INR path is re-trended: the same ups and downs (so the rupee still
weakens in a crisis, cushioning the fall), but a different long-run trend:
  actual   the real path (≈ +3.5% a year)
  dep2     rupee falls 2% a year on average
  flat     rupee flat on average
  app2     rupee strengthens 2% a year on average
  usd      no currency effect at all (gold and S&P 500 in dollars: no trend and no crisis cushion)

Mixes (±5 band checked each December, real Indian tax, index-fund costs): chosen B, growth A, steady C, and
Indian equity alone (LargeMidcap 250, Nifty 500), which the rupee doesn't affect.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/rupee.py
Writes reports/rupee/report.html and reports/analysis/rupee_*.csv.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.flows import month_end_prices
from portfolio_sim.study import (OUT, SIP, apply_costs, cagr, daily_prices, mix as named, records, render, risk,
                                 rolling_cagr, run_mix, share_beating, window_stats, years_between)

MIXES = {k: named(k) for k in ("b", "a", "c", "lm")} | {"n500": named("n500", name="Nifty 500 alone")}
SCENARIOS = {"actual": ("Actual rupee (fell ≈3.5% a year)", None), "dep2": ("Rupee falls 2% a year", 0.02),
             "flat": ("Rupee flat on average", 0.0), "app2": ("Rupee strengthens 2% a year", -0.02),
             "usd": ("No currency effect (dollar returns)", "usd")}
WINDOWS = (5, 10)
ASSETS = ("L", "M", "LM", "G", "U", "N", "FX")


def retrend(fx: pd.Series, trend) -> pd.Series:
    """USD/INR with the same moves but a new long-run trend (None = actual, "usd" = constant)."""
    if trend is None:
        return fx
    if trend == "usd":
        return pd.Series(fx.iloc[0], index=fx.index)
    t = (fx.index - fx.index[0]).days.to_numpy() / 365.25
    actual = np.log(fx.iloc[-1] / fx.iloc[0]) / t[-1]
    return fx * np.exp((np.log1p(trend) - actual) * t)


def scenario_prices(raw: pd.DataFrame, trend) -> pd.DataFrame:
    px = raw.drop(columns="FX").copy()
    new_fx = retrend(raw.FX, trend)
    for c in ("G", "U"):
        px[c] = px[c] / raw.FX * new_fx
    return month_end_prices(apply_costs(px))


def main():
    raw = daily_prices(ASSETS)
    fxm = month_end_prices(raw[["FX"]]).FX
    actual_trend = float((fxm.iloc[-1] / fxm.iloc[0]) ** (1 / years_between(fxm.index[0], fxm.index[-1])) - 1)
    rows, fx_paths, rolling, assets = [], {}, {}, []
    for sk, (sname, trend) in SCENARIOS.items():
        pm = scenario_prices(raw, trend)
        if trend != "usd":
            fx_paths[sk] = retrend(fxm, trend).round(2).tolist()
        yrs = years_between(pm.index[0], pm.index[-1])
        assets.append({"scenario": sk, **{c: float((pm[c].iloc[-1] / pm[c].iloc[0]) ** (1 / yrs) - 1) for c in ("LM", "N", "G", "U")}})
        for mk, m in MIXES.items():
            r = run_mix(pm, m)
            row = {"scenario": sk, "mix": mk, "cagr": cagr(r), "sip_xirr": run_mix(pm, m, initial=0.0, sip=SIP).xirr, **risk(r)}
            for y in WINDOWS:
                a = rolling_cagr(pm, m, y)
                rolling[f"{sk}:{mk}:{y}"] = a.round(5).tolist()
                row.update(window_stats(a, f"r{y}"))
            rows.append(row)
        print(f"{sk}: done", flush=True)
    T = pd.DataFrame(rows)
    for y in WINDOWS:
        T[f"r{y}_beats_lm"] = [share_beating(rolling[f"{s}:{m}:{y}"], rolling[f"{s}:lm:{y}"]) for s, m in zip(T.scenario, T.mix)]
    A = pd.DataFrame(assets)
    OUT.mkdir(parents=True, exist_ok=True)
    T.to_csv(OUT / "rupee.csv", index=False)
    A.to_csv(OUT / "rupee_assets.csv", index=False)
    pd.set_option("display.width", 250)
    print(A.round(4).to_string(index=False))
    print(T[["scenario", "mix", "cagr", "sip_xirr", "max_dd", "worst_12m", "r5_median", "r5_worst", "r10_median", "r10_worst",
             "r5_beats_lm", "r10_beats_lm"]].round(3).to_string(index=False))
    payload = {"start": str(fxm.index[0].date()), "end": str(fxm.index[-1].date()), "actual_trend": actual_trend,
               "scenarios": {k: v[0] for k, v in SCENARIOS.items()}, "mixes": {k: m.name for k, m in MIXES.items()},
               "rows": records(T), "assets": records(A), "fx_dates": [str(d.date())[:7] for d in fxm.index],
               "fx": fx_paths, "rolling": rolling}
    render(Path(__file__).parent / "rupee_template.html", payload, "reports/rupee/report.html")


if __name__ == "__main__":
    main()
