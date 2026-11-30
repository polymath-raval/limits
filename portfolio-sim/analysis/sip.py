"""Analysis 1: monthly SIPs, and rebalancing with new money instead of selling.

Mixes (Gold 20 + S&P 500 20 in both):
  main      Nifty 100 25 / Midcap 150 35            (the plain no-small-caps candidate)
  balanced  Nifty 100 25 / Midcap 150 20 / Smallcap 250 15
Ways to run each, with a ₹25,000 monthly SIP:
  hold      SIP split at target weights, never sell
  band      SIP at target weights + sell back to target when any asset is >5 points off (checked each December)
  direct    SIP sent to whichever assets are below target, never sell
  hybrid    direct + the ±5 December band as a backstop
  yearly    SIP at target weights + rebalance every December
Benchmark: ₹25,000 a month into a Nifty 500 index fund.

Real Indian tax rules via portfolio_sim/flows.py (FIFO lots, 20% short-term equity, 12.5% long-term with the
₹1.25 lakh exemption, slab 30% for short-term gold/international), tax paid from pocket each financial year,
after a typical index-fund cost. Monthly data (month-end).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/sip.py
Writes reports/sip/report.html and reports/analysis/sip_*.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import load_prices
from portfolio_sim.flows import FlowConfig, month_end_prices, simulate_flows

SIP = 25_000.0
COSTS = {"L": 0.0020, "M": 0.0020, "S": 0.0025, "G": 0.0040, "U": 0.0050, "N": 0.0020, "LM": 0.0030}
CLASS = {"L": "eq", "M": "eq", "S": "eq", "N": "eq", "LM": "eq", "G": "gold", "U": "intl"}
NAMES = {"L": "Nifty 100", "M": "Midcap 150", "S": "Smallcap 250", "G": "Gold", "U": "S&P 500", "N": "Nifty 500"}
MIXES = {
    "main": ("Main: Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20", {"L": 25, "M": 35, "G": 20, "U": 20}),
    "balanced": ("Balanced: Nifty 100 25 / Mid 20 / Small 15 / Gold 20 / S&P 20", {"L": 25, "M": 20, "S": 15, "G": 20, "U": 20}),
}
METHODS = {
    "hold": ("SIP at target, never sell", dict(contrib="prorata")),
    "band": ("SIP at target + ±5 band (Dec)", dict(contrib="prorata", band=0.05, check="yearly")),
    "direct": ("SIP to underweight, never sell", dict(contrib="underweight")),
    "hybrid": ("SIP to underweight + ±5 band (Dec)", dict(contrib="underweight", band=0.05, check="yearly")),
    "yearly": ("SIP at target + rebalance every Dec", dict(contrib="prorata", calendar="annual")),
}
WINDOWS = (10, 15)


def monthly_prices() -> pd.DataFrame:
    raw = load_prices({"L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
                       "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "N": "data/nifty500.csv",
                       "LM": "data/niftylargemidcap250.csv"}, calendar="L")
    t = (raw.index - raw.index[0]).days.to_numpy() / 365.25
    px = raw * np.exp(-np.outer(t, [COSTS[c] for c in raw.columns]))
    return month_end_prices(px)


def config(mix: dict, method: dict) -> tuple[list, FlowConfig]:
    cols = list(mix)
    w = tuple(np.array([mix[c] for c in cols], float) / 100)
    return cols, FlowConfig(weights=w, classes=tuple(CLASS[c] for c in cols), sip=SIP, **method)


def summary(r, cols) -> dict:
    dev = (r.weights - np.array(r.config.weights)).abs().max(axis=1)
    return {"xirr": r.xirr, "invested": r.invested, "final_after_tax": r.final_after_tax, "final": r.final_value,
            "tax": r.total_tax, "trades": r.trades, "max_dd": r.max_drawdown,
            "drift_max": float(dev.max()), "drift_avg": float(dev.mean()),
            "multiple": r.final_after_tax / r.invested}


def main():
    pm = monthly_prices()
    rows, paths = [], {}
    # ---- full period ----
    for mk, (mname, mix) in MIXES.items():
        for k, (lab, kw) in METHODS.items():
            cols, cfg = config(mix, kw)
            r = simulate_flows(pm[cols], cfg)
            s = summary(r, cols)
            rows.append({"mix": mk, "mix_name": mname, "method": k, "method_name": lab, **s})
            paths[f"{mk}:{k}"] = {"value": r.values, "drift": (r.weights - np.array(cfg.weights)).abs().max(axis=1)}
            print(f"{mk:9s} {lab:38s} XIRR {s['xirr']:.2%}  ₹{s['final_after_tax']/1e5:,.1f}L after tax  "
                  f"tax ₹{s['tax']/1e5:.2f}L  trades {s['trades']}  maxDD {s['max_dd']:.1%}  drift max {s['drift_max']:.1%}")
    cols, cfg = ["N"], FlowConfig(weights=(1.0,), classes=("eq",), sip=SIP)
    r = simulate_flows(pm[cols], cfg)
    s = summary(r, cols)
    rows.append({"mix": "n500", "mix_name": "Nifty 500 SIP (benchmark)", "method": "hold", "method_name": "SIP, never sell", **s})
    paths["n500:hold"] = {"value": r.values, "drift": None}
    print(f"Nifty 500 SIP XIRR {s['xirr']:.2%}  ₹{s['final_after_tax']/1e5:,.1f}L")
    full = pd.DataFrame(rows)

    # ---- rolling SIP windows ----
    roll = []
    starts = pm.index
    for n in WINDOWS:
        for si, s0 in enumerate(starts):
            e = s0 + pd.DateOffset(years=n)
            if e > starts[-1] + pd.Timedelta(days=3):
                break
            win = pm.loc[s0:e]
            rec = {"years": n, "start": str(s0.date())}
            for mk, (_, mix) in MIXES.items():
                for k, (_, kw) in METHODS.items():
                    cols, cfg = config(mix, kw)
                    r = simulate_flows(win[cols], cfg)
                    rec[f"{mk}:{k}"] = r.xirr
                    rec[f"{mk}:{k}:tax"] = r.total_tax
            r = simulate_flows(win[["N"]], FlowConfig(weights=(1.0,), classes=("eq",), sip=SIP))
            rec["n500:hold"] = r.xirr
            roll.append(rec)
        print(f"rolling {n}y SIP windows: {sum(1 for x in roll if x['years'] == n)}")
    R = pd.DataFrame(roll)
    stats = []
    for n in WINDOWS:
        g = R[R.years == n]
        for key in [f"{m}:{k}" for m in MIXES for k in METHODS] + ["n500:hold"]:
            v = g[key]
            row = {"years": n, "key": key, "windows": len(v), "median": v.median(), "worst": v.min(),
                   "p10": v.quantile(.1), "best": v.max()}
            if key != "n500:hold":
                m = key.split(":")[0]
                row["beats_hold"] = float((v > g[f"{m}:hold"] + 1e-9).mean())
                row["beats_band"] = float((v > g[f"{m}:band"] + 1e-9).mean())
                row["median_tax"] = float(g[key + ":tax"].median())
            stats.append(row)
    S = pd.DataFrame(stats)

    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    full.to_csv(out / "sip_full.csv", index=False)
    S.to_csv(out / "sip_rolling.csv", index=False)
    R.to_csv(out / "sip_rolling_windows.csv", index=False)
    pd.set_option("display.width", 220)
    print(S.round(4).to_string(index=False))

    dates = [str(d.date()) for d in pm.index]
    invested = list(np.arange(1, len(pm) + 1) * SIP)
    payload = {
        "sip": SIP, "start": dates[0], "end": dates[-1], "names": NAMES,
        "mixes": {k: {"name": v[0], "mix": {NAMES[c]: w for c, w in v[1].items()}} for k, v in MIXES.items()},
        "methods": {k: v[0] for k, v in METHODS.items()},
        "full": json.loads(full.to_json(orient="records")),
        "rolling": json.loads(S.to_json(orient="records")),
        "chart": {"dates": dates, "invested": [min(x, invested[-2]) for x in invested],
                  "value": {k: [round(float(x), 0) for x in v["value"]] for k, v in paths.items()},
                  "drift": {k: [round(float(x), 4) for x in v["drift"]] for k, v in paths.items() if v["drift"] is not None}},
    }
    tpl = (Path(__file__).parent / "sip_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/sip/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
