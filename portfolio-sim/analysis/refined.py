"""A refined 5-asset mix built from what held up in the factor analysis.

Candidates keep Gold 20% and S&P 500 20% and change the India part: Nifty100 Low Volatility 30 as the large-cap
core, Midcap150 Momentum 50 for mid caps, no small caps. A plain-index "no small caps" mix separates the factor
effect from the small-cap effect. All: ±5 band checked at year-end, typical fund costs, after tax if sold (12.5%).

Three views of history:
  as published  index data as NSE back-calculates it to Apr 2005
  pessimistic   before each factor index's launch, its return is cut by how much its lead over Nifty 100 shrank
                after launch (Midcap150 Momentum 50: 8.3% -> 5.6% a year, so -2.7%; Low Volatility 30: 4.8% -> 0.1%,
                so -4.7%), i.e. assume the backtest flatters the index by that much
  live only     from Aug 2022, when Midcap150 Momentum 50 launched (both factor indices live)

Run from portfolio-sim/:  PYTHONPATH=. python analysis/refined.py
Writes reports/refined/report.html and reports/analysis/refined.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import calendar_returns, rolling_cagr, summarize

TAX = 0.125
SRC = {
    "L": ("Nifty 100", "data/nifty100.csv", 0.0020),
    "M": ("Midcap 150", "data/midcap150.csv", 0.0020),
    "S": ("Smallcap 250", "data/smallcap250.csv", 0.0025),
    "LV": ("Low Volatility 30", "data/factors/nifty100lowvolatility30.csv", 0.0045),
    "MM": ("Midcap150 Momentum 50", "data/factors/niftymidcap150momentum50.csv", 0.0045),
    "G": ("Gold", "data/gold_inr.csv", 0.0040),
    "U": ("S&P 500", "data/sp500tr_inr.csv", 0.0050),
    "N": ("Nifty 500", "data/nifty500.csv", 0.0020),
}
LAUNCH = {"LV": "2016-07-08", "MM": "2022-08-16"}
HAIRCUT = {"LV": 0.047, "MM": 0.027}          # yearly cut applied before launch in the pessimistic view
LIVE_FROM = "2022-08-16"
CANDIDATES = [
    ("balanced", "Balanced (current)", {"L": 25, "M": 20, "S": 15, "G": 20, "U": 20},
     "The current candidate: plain Nifty 100 / Midcap 150 / Smallcap 250."),
    ("plain", "Plain, no small caps", {"L": 25, "M": 35, "G": 20, "U": 20},
     "Same idea with plain index funds only: drops small caps, moves that 15% to mid caps. Isolates the small-cap effect."),
    ("refined", "Refined", {"LV": 25, "MM": 35, "G": 20, "U": 20},
     "Low Volatility 30 as the large-cap core, Midcap150 Momentum 50 for all mid caps, no small caps."),
    ("hedged", "Refined, hedged", {"LV": 25, "M": 15, "MM": 20, "G": 20, "U": 20},
     "As Refined, but mid caps split between plain Midcap 150 and Momentum, in case momentum's edge fades."),
    ("defensive", "Refined, defensive", {"LV": 35, "MM": 25, "G": 20, "U": 20},
     "More Low Volatility, less Momentum: aims for smaller falls."),
]
BENCH = ("n500", "Nifty 500 (benchmark)")


def with_costs(px: pd.DataFrame) -> pd.DataFrame:
    t = (px.index - px.index[0]).days.to_numpy() / 365.25
    return px * np.exp(-np.outer(t, [SRC[c][2] for c in px.columns]))


def pessimistic(px: pd.DataFrame) -> pd.DataFrame:
    """Cut each factor index's growth before its launch date by HAIRCUT a year; keep later growth unchanged."""
    out = px.copy()
    for c, h in HAIRCUT.items():
        launch = pd.Timestamp(LAUNCH[c])
        t = np.minimum((px.index - px.index[0]).days.to_numpy(), (launch - px.index[0]).days) / 365.25
        out[c] = px[c] * np.exp(-h * t)
    return out


def worst_in(v, a, b):
    seg = v.loc[a:b]
    return float((seg / seg.cummax() - 1).min())


def recovery_years(v: pd.Series) -> float:
    peak = v.cummax(); dd = v / peak - 1; trough = dd.idxmin(); pk = v.loc[:trough].idxmax()
    rec = v.loc[trough:][v.loc[trough:] >= v[pk]]
    return (rec.index[0] - pk).days / 365.25 if len(rec) else float("nan")


def evaluate(px: pd.DataFrame, pess: pd.DataFrame, mix: dict | None) -> tuple[dict, pd.Series]:
    if mix is None:
        cols, w, cfg_kw = ["N"], (1.0,), dict(band=None)
    else:
        cols = list(mix); w = tuple(np.array([mix[c] for c in cols], float) / 100)
        cfg_kw = dict(band=0.05, check="yearly")
    cfg = SimConfig(weights=w, tax_rate=TAX, **cfg_kw)
    p = px[cols]
    r = simulate(p, cfg); s = summarize(r); cal = calendar_returns(r.values)
    E = p.index[-1]
    row = {
        "all_cagr": s["after_tax_cagr"], "final": s["after_tax_if_sold"], "vol": s["volatility"],
        "max_dd": s["max_drawdown"], "worst_year": s["worst_year"], "worst_year_label": int(cal.idxmin()),
        "recovery": recovery_years(r.values), "trades": s["rebalances"], "tax": s["tax_paid"],
        "crash_2008": worst_in(r.values, "2007-12-01", "2009-06-30"),
        "crash_2020": worst_in(r.values, "2020-01-01", "2020-06-30"),
        "crash_2024": worst_in(r.values, "2024-09-01", "2025-06-30"),
        "pess_cagr": summarize(simulate(pess[cols], cfg))["after_tax_cagr"],
        "pess_dd": summarize(simulate(pess[cols], cfg))["max_drawdown"],
        "live_cagr": summarize(simulate(p.loc[LIVE_FROM:], cfg))["after_tax_cagr"],
        "live_dd": summarize(simulate(p.loc[LIVE_FROM:], cfg))["max_drawdown"],
        "since2016_cagr": summarize(simulate(p.loc["2016-07-08":], cfg))["after_tax_cagr"],
        "pre2025_cagr": summarize(simulate(p.loc[:"2024-12-31"], cfg))["after_tax_cagr"],
    }
    for n in (1, 3, 5):
        s0 = p.index[p.index >= E - pd.DateOffset(years=n)][0]
        row[f"trail_{n}"] = summarize(simulate(p.loc[s0:], cfg))["after_tax_cagr"]
    for n in (3, 5, 10):
        rc = rolling_cagr(p, cfg, n)
        row[f"roll{n}_median"], row[f"roll{n}_worst"] = float(rc.median()), float(rc.min())
        row[f"roll{n}_loss"] = float((rc < 0).mean())
        rp = rolling_cagr(pess[cols], cfg, n)
        row[f"pess_roll{n}_median"], row[f"pess_roll{n}_worst"] = float(rp.median()), float(rp.min())
    return row, r.values


def main():
    raw = load_prices({k: v[1] for k, v in SRC.items()}, calendar="L")
    px = with_costs(raw)
    pess = pessimistic(px)
    E = px.index[-1]
    rows, growth = [], {}
    for key, name, mix, why in CANDIDATES:
        row, v = evaluate(px, pess, mix)
        rows.append({"key": key, "name": name, "why": why, "mix": {SRC[c][0]: w for c, w in mix.items()}, **row})
        growth[key] = v
        print(f"{name:22s} all {row['all_cagr']:.2%}  pess {row['pess_cagr']:.2%}  live {row['live_cagr']:.2%}  "
              f"DD {row['max_dd']:.1%} (pess {row['pess_dd']:.1%})  3y worst {row['roll3_worst']:.2%}  10y med {row['roll10_median']:.2%}")
    row, v = evaluate(px, pess, None)
    rows.append({"key": BENCH[0], "name": BENCH[1], "why": "Single index fund, bought once and held.", "mix": None, **row})
    growth[BENCH[0]] = v
    print(f"{BENCH[1]:22s} all {row['all_cagr']:.2%}  live {row['live_cagr']:.2%}  DD {row['max_dd']:.1%}")

    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{**{k: v for k, v in r.items() if k != "mix"}, "mix": json.dumps(r["mix"])} for r in rows]).to_csv(
        out / "refined.csv", index=False)
    week = growth["balanced"].resample("W-FRI").last().index
    days = sorted(set([px.index[px.index <= d][-1] for d in week] + [E]))
    inst = json.loads(Path("data/instruments.json").read_text(encoding="utf-8"))
    names_to_inst = {"Nifty 100": "Nifty 100", "Midcap 150": "Nifty Midcap 150", "Smallcap 250": "Nifty Smallcap 250",
                     "Low Volatility 30": "Nifty100 Low Volatility 30", "Midcap150 Momentum 50": "Nifty Midcap150 Momentum 50",
                     "Gold": "Gold", "S&P 500": "S&P 500"}
    funds = {n: inst["assets"].get(k) for n, k in names_to_inst.items()}
    payload = {"funds": funds, "funds_asof": inst.get("as_of"), "end": str(E.date()), "start": str(px.index[0].date()), "live_from": LIVE_FROM,
               "launch": LAUNCH, "haircut": HAIRCUT, "costs": {SRC[k][0]: v[2] for k, v in SRC.items()},
               "rows": rows,
               "growth": {"dates": [str(d.date()) for d in days],
                          "series": {k: [round(float(v.loc[d]) / 1e5, 4) for d in days] for k, v in growth.items()}}}
    tpl = (Path(__file__).parent / "refined_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/refined/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
