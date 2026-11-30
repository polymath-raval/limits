"""Rupee stress test: what if the rupee stops falling against the dollar?

Gold and the S&P 500 are held in rupees, so part of their 2005–2026 return came from the rupee falling from ₹43.7 to
₹93 per dollar (about 3.5% a year). Here the USD/INR path is re-trended: the same ups and downs (so the rupee still
weakens in a crisis, cushioning the fall), but a different long-run trend:
  actual   the real path (≈ +3.5% a year)
  2%       rupee falls 2% a year on average
  0%       rupee flat on average
  −2%      rupee strengthens 2% a year on average
  usd      no currency effect at all (gold and S&P 500 in dollars: no trend and no crisis cushion)

Mixes (±5 band checked each December, real Indian tax, index-fund costs): chosen B, growth A, steady C, and
Indian equity alone (LargeMidcap 250, Nifty 500) which the rupee doesn't affect.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/rupee.py
Writes reports/rupee/report.html and reports/analysis/rupee_*.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.data import load_prices
from portfolio_sim.flows import FlowConfig, month_end_prices, simulate_flows

sys.path.insert(0, str(Path(__file__).parent))
from sip import CLASS, COSTS  # noqa: E402

MIXES = {
    "b": ("Chosen B: LargeMidcap 250 45 / Gold 25 / S&P 30", {"LM": 45, "G": 25, "U": 30}),
    "a": ("Growth A: Nifty 100 25 / Midcap 35 / Gold 20 / S&P 20", {"L": 25, "M": 35, "G": 20, "U": 20}),
    "c": ("Steady C: Nifty 100 20 / Midcap 15 / Gold 35 / S&P 30", {"L": 20, "M": 15, "G": 35, "U": 30}),
    "lm": ("LargeMidcap 250 alone", {"LM": 100}),
    "n500": ("Nifty 500 alone", {"N": 100}),
}
SCENARIOS = {"actual": ("Actual rupee (fell ≈3.5% a year)", None), "dep2": ("Rupee falls 2% a year", 0.02),
             "flat": ("Rupee flat on average", 0.0), "app2": ("Rupee strengthens 2% a year", -0.02),
             "usd": ("No currency effect (dollar returns)", "usd")}
WINDOWS = (5, 10)
LUMP, SIP = 1_000_000.0, 25_000.0


def daily():
    return load_prices({"L": "data/nifty100.csv", "M": "data/midcap150.csv", "LM": "data/niftylargemidcap250.csv",
                        "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "N": "data/nifty500.csv",
                        "FX": "data/usdinr.csv"}, calendar="L")


def scenario_prices(raw: pd.DataFrame, trend) -> tuple[pd.DataFrame, float]:
    px = raw.copy()
    t = (px.index - px.index[0]).days.to_numpy() / 365.25
    fx = px.pop("FX")
    actual = float(np.log(fx.iloc[-1] / fx.iloc[0]) / t[-1])
    if trend == "usd":
        new_fx = pd.Series(fx.iloc[0], index=fx.index)
    elif trend is None:
        new_fx = fx
    else:
        new_fx = fx * np.exp((np.log1p(trend) - actual) * t)        # same wiggles, new long-run trend
    for c in ("G", "U"):
        px[c] = px[c] / fx * new_fx
    px = px * np.exp(-np.outer(t, [COSTS[c] for c in px.columns]))
    return month_end_prices(px), actual


def run(pm, mix, start, end, initial=LUMP, sip=0.0):
    cols = list(mix)
    w = np.array([mix[c] for c in cols], float) / 100
    cfg = FlowConfig(weights=tuple(w), classes=tuple(CLASS[c] for c in cols), initial=initial, sip=sip,
                     band=0.05 if len(cols) > 1 else None, check="yearly")
    return simulate_flows(pm.loc[start:end, cols], cfg)


def cagr_of(r, s, e):
    return (r.final_after_tax / r.invested) ** (1 / ((e - s).days / 365.25)) - 1


def main():
    raw = daily()
    rows, fx_paths, rolling = [], {}, {}
    for sk, (sname, trend) in SCENARIOS.items():
        pm, actual = scenario_prices(raw, trend)
        start, end = pm.index[0], pm.index[-1]
        fxm = month_end_prices(raw[["FX"]])["FX"]
        if trend is None:
            fx_paths[sk] = fxm.round(2).tolist()
        elif trend != "usd":
            tt = (fxm.index - fxm.index[0]).days.to_numpy() / 365.25
            fx_paths[sk] = (fxm * np.exp((np.log1p(trend) - actual) * tt)).round(2).tolist()
        for mk, (mname, mix) in MIXES.items():
            r = run(pm, mix, start, end)
            row = {"scenario": sk, "mix": mk, "cagr": cagr_of(r, start, end),
                   "sip_xirr": run(pm, mix, start, end, initial=0.0, sip=SIP).xirr,
                   "max_dd": r.max_drawdown, "worst_12m": float(r.nav.pct_change(12).min()),
                   "vol": float(r.nav.pct_change().std() * np.sqrt(12))}
            for y in WINDOWS:
                vals = []
                for s0 in pm.index:
                    e = s0 + pd.DateOffset(years=y)
                    if e > end + pd.Timedelta(days=3):
                        break
                    e = pm.index[pm.index <= e + pd.Timedelta(days=3)][-1]
                    vals.append(cagr_of(run(pm, mix, s0, e), s0, e))
                a = np.array(vals)
                rolling[f"{sk}:{mk}:{y}"] = a.round(5).tolist()
                row.update({f"r{y}_median": float(np.median(a)), f"r{y}_worst": float(a.min())})
            rows.append(row)
        print(f"{sk}: done", flush=True)
    T = pd.DataFrame(rows)
    for y in WINDOWS:
        T[f"r{y}_beats_lm"] = [float((np.array(rolling[f"{s}:{m}:{y}"]) > np.array(rolling[f"{s}:lm:{y}"]) + 1e-9).mean())
                               for s, m in zip(T.scenario, T.mix)]
    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "rupee.csv", index=False)
    # asset-level: gold and S&P 500 CAGR (index, before costs) under each scenario
    assets = []
    for sk, (_, trend) in SCENARIOS.items():
        pm, actual = scenario_prices(raw, trend)
        yrs = (pm.index[-1] - pm.index[0]).days / 365.25
        assets.append({"scenario": sk, **{c: float((pm[c].iloc[-1] / pm[c].iloc[0]) ** (1 / yrs) - 1) for c in ("LM", "N", "G", "U")}})
    A = pd.DataFrame(assets)
    A.to_csv(out / "rupee_assets.csv", index=False)
    pd.set_option("display.width", 250)
    print(A.round(4).to_string(index=False))
    print(T[["scenario", "mix", "cagr", "sip_xirr", "max_dd", "worst_12m", "r5_median", "r5_worst", "r10_median", "r10_worst",
             "r5_beats_lm", "r10_beats_lm"]].round(3).to_string(index=False))
    fxm = month_end_prices(raw[["FX"]])["FX"]
    payload = {"start": str(fxm.index[0].date()), "end": str(fxm.index[-1].date()), "actual_trend": float(np.exp(actual) - 1),
               "scenarios": {k: v[0] for k, v in SCENARIOS.items()}, "mixes": {k: v[0] for k, v in MIXES.items()},
               "rows": json.loads(T.to_json(orient="records")), "assets": json.loads(A.to_json(orient="records")),
               "fx_dates": [str(d.date())[:7] for d in fxm.index], "fx": fx_paths, "rolling": rolling}
    tpl = (Path(__file__).parent / "rupee_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/rupee/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
