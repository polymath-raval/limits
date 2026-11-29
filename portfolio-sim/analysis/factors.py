"""Indian factor indices: on their own, against each other, and inside the 5-asset mix.

Part 1  Each factor index held alone vs Nifty 100 / Midcap 150 / Nifty 500: all-time, rolling 3/5/10y,
        drawdowns, crashes, and the gap to Nifty 100 before vs after the index's launch date (indices are
        back-calculated to Apr 2005, so pre-launch history is a hindsight backtest).
Part 2  Correlation of monthly returns, and of returns in excess of Nifty 100.
Part 3  Factor variants of the Balanced mix (25/20/15/20/20), ±5 checked at year-end.

All figures are after a typical index-fund/ETF expense ratio (factor funds ~0.45%/yr, plain index funds
0.2-0.5%) and after tax if sold (12.5%).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/factors.py
Writes reports/factors/report.html and reports/analysis/factors_*.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import rolling_cagr, summarize

TAX = 0.125
D = "data/factors/"
# key: (display name, file, family, launch date or None, yearly fund cost)
FACTORS = {
    "mom30":   ("Nifty200 Momentum 30", D + "nifty200momentum30.csv", "Momentum", "2020-08-25", 0.0045),
    "midmom":  ("Midcap150 Momentum 50", D + "niftymidcap150momentum50.csv", "Momentum", "2022-08-16", 0.0045),
    "qual30":  ("Nifty200 Quality 30", D + "nifty200quality30.csv", "Quality", "2018-04-17", 0.0045),
    "midqual": ("Midcap150 Quality 50", D + "niftymidcap150quality50.csv", "Quality", "2019-10-24", 0.0045),
    "lowvol":  ("Nifty100 Low Volatility 30", D + "nifty100lowvolatility30.csv", "Low volatility", "2016-07-08", 0.0045),
    "value30": ("Nifty200 Value 30", D + "nifty200value30.csv", "Value", "2024-06-12", 0.0045),
    "alpha50": ("Nifty Alpha 50", D + "niftyalpha50.csv", "Alpha (momentum-like)", "2012-11-19", 0.0045),
    "alv30":   ("Nifty Alpha Low-Volatility 30", D + "niftyalphalow-volatility30.csv", "Multi-factor", "2017-07-13", 0.0045),
    "qlv30":   ("Nifty Quality Low-Volatility 30", D + "niftyqualitylow-volatility30.csv", "Multi-factor", "2017-07-13", 0.0045),
    "mqvlv":   ("Nifty500 Multifactor MQVLv 50", D + "nifty500multifactormqvlv50.csv", "Multi-factor", "2025-02-06", 0.0045),
    "eqw100":  ("Nifty100 Equal Weight", D + "nifty100equalweight.csv", "Equal weight", None, 0.0040),
}
BASE = {
    "L": ("Nifty 100", "data/nifty100.csv", 0.0020), "M": ("Midcap 150", "data/midcap150.csv", 0.0020),
    "S": ("Smallcap 250", "data/smallcap250.csv", 0.0025), "N": ("Nifty 500", "data/nifty500.csv", 0.0020),
    "G": ("Gold", "data/gold_inr.csv", 0.0040), "U": ("S&P 500", "data/sp500tr_inr.csv", 0.0050),
}
# Balanced-mix variants: {asset key: weight %}
VARIANTS = [
    ("base", "Balanced (Large/Mid/Small 25/20/15)", {"L": 25, "M": 20, "S": 15, "G": 20, "U": 20}),
    ("nosmall", "No small caps (Large 25, Mid 35)", {"L": 25, "M": 35, "G": 20, "U": 20}),
    ("lowvolcore", "Low Volatility 30 instead of Nifty 100", {"lowvol": 25, "M": 20, "S": 15, "G": 20, "U": 20}),
    ("qualcore", "Quality 30 instead of Nifty 100", {"qual30": 25, "M": 20, "S": 15, "G": 20, "U": 20}),
    ("midmom", "Midcap150 Momentum 50 instead of Midcap 150", {"L": 25, "midmom": 20, "S": 15, "G": 20, "U": 20}),
    ("momlv", "India = Momentum 30 + Low Volatility 30 (30/30)", {"mom30": 30, "lowvol": 30, "G": 20, "U": 20}),
    ("alv", "India = Alpha Low-Volatility 30 (60)", {"alv30": 60, "G": 20, "U": 20}),
    ("qualmom", "India = Quality 30 + Midcap150 Momentum 50 (30/30)", {"qual30": 30, "midmom": 30, "G": 20, "U": 20}),
    ("mqvlv", "India = Multifactor MQVLv 50 (60)", {"mqvlv": 60, "G": 20, "U": 20}),
]
LIVE_FROM = "2020-08-25"   # by then every index used in the variants except MQVLv 50 and Value 30 was live


def with_costs(px: pd.DataFrame, costs: dict) -> pd.DataFrame:
    t = (px.index - px.index[0]).days.to_numpy() / 365.25
    return px * np.exp(-np.outer(t, [costs[c] for c in px.columns]))


def worst_in(v: pd.Series, a: str, b: str) -> float:
    seg = v.loc[a:b]
    return float((seg / seg.cummax() - 1).min())


def bh(p: pd.Series) -> SimConfig:
    return SimConfig(weights=(1.0,), band=None, tax_rate=TAX)


def cagr_between(p: pd.Series, a, b) -> float:
    seg = p.loc[a:b]
    yrs = (seg.index[-1] - seg.index[0]).days / 365.25
    ratio = seg.iloc[-1] / seg.iloc[0]
    return (ratio - TAX * max(0.0, ratio - 1)) ** (1 / yrs) - 1


def main():
    sources = {k: v[1] for k, v in BASE.items()} | {k: v[1] for k, v in FACTORS.items()}
    raw = load_prices(sources, calendar="L")
    costs = {k: v[2] for k, v in BASE.items()} | {k: v[4] for k, v in FACTORS.items()}
    px = with_costs(raw, costs)
    E = px.index[-1]
    names = {k: v[0] for k, v in BASE.items()} | {k: v[0] for k, v in FACTORS.items()}

    # ---------- Part 1: single indices ----------
    single = []
    for k in ["L", "M", "N"] + list(FACTORS):
        p = px[[k]]
        cfg = SimConfig(weights=(1.0,), band=None, tax_rate=TAX)
        r = simulate(p, cfg)
        s = summarize(r)
        row = {"key": k, "name": names[k], "family": FACTORS[k][2] if k in FACTORS else "Benchmark",
               "launch": FACTORS[k][3] if k in FACTORS else None,
               "all_cagr": s["after_tax_cagr"], "vol": s["volatility"], "max_dd": s["max_drawdown"],
               "worst_year": s["worst_year"],
               "crash_2008": worst_in(r.values, "2007-12-01", "2009-06-30"),
               "crash_2020": worst_in(r.values, "2020-01-01", "2020-06-30"),
               "crash_2024": worst_in(r.values, "2024-09-01", "2025-06-30")}
        for n in (3, 5, 10):
            rc = rolling_cagr(p, cfg, n)
            row[f"roll{n}_median"], row[f"roll{n}_worst"] = float(rc.median()), float(rc.min())
            row[f"roll{n}_loss"] = float((rc < 0).mean())
        m = pd.DataFrame({"x": px[k], "n": px["N"]}).resample("ME").last().pct_change().dropna()
        row["corr_n500"] = float(m.x.corr(m.n))
        row["beta_n500"] = float(m.x.cov(m.n) / m.n.var())
        launch = row["launch"]
        if launch and pd.Timestamp(launch) < E - pd.DateOffset(years=1):
            row["pre_excess"] = cagr_between(px[k], None, launch) - cagr_between(px["L"], None, launch)
            row["post_excess"] = cagr_between(px[k], launch, None) - cagr_between(px["L"], launch, None)
            row["post_years"] = (E - pd.Timestamp(launch)).days / 365.25
        else:
            row["pre_excess"] = row["post_excess"] = row["post_years"] = None
        single.append(row)
        print(f"{names[k]:32s} {row['all_cagr']:.2%}  DD {row['max_dd']:.1%}  vol {row['vol']:.1%}  "
              f"corrN500 {row['corr_n500']:.2f}  pre/post excess vs N100: {row['pre_excess']} / {row['post_excess']}")

    # ---------- Part 2: correlations ----------
    keys = ["L", "M"] + list(FACTORS)
    mret = px[keys + ["G", "U"]].resample("ME").last().pct_change().dropna()
    corr = mret[keys].corr()
    excess = mret[list(FACTORS)].sub(mret["L"], axis=0)
    xcorr = excess.corr()

    # ---------- Part 3: variants of the Balanced mix ----------
    var_rows = []
    growth = {}
    for vkey, label, mix in VARIANTS:
        cols = list(mix)
        w = np.array([mix[c] for c in cols], float) / 100
        p = px[cols]
        cfg = SimConfig(weights=tuple(w), band=0.05, check="yearly", tax_rate=TAX)
        r = simulate(p, cfg)
        s = summarize(r)
        row = {"key": vkey, "name": label, "mix": {names[c]: mix[c] for c in cols},
               "all_cagr": s["after_tax_cagr"], "vol": s["volatility"], "max_dd": s["max_drawdown"],
               "worst_year": s["worst_year"], "trades": s["rebalances"],
               "crash_2008": worst_in(r.values, "2007-12-01", "2009-06-30"),
               "crash_2020": worst_in(r.values, "2020-01-01", "2020-06-30"),
               "crash_2024": worst_in(r.values, "2024-09-01", "2025-06-30"),
               "live_cagr": summarize(simulate(p.loc[LIVE_FROM:], cfg))["after_tax_cagr"],
               "pre2025_cagr": summarize(simulate(p.loc[:"2024-12-31"], cfg))["after_tax_cagr"]}
        for n in (3, 5, 10):
            rc = rolling_cagr(p, cfg, n)
            row[f"roll{n}_median"], row[f"roll{n}_worst"] = float(rc.median()), float(rc.min())
            row[f"roll{n}_loss"] = float((rc < 0).mean())
        var_rows.append(row)
        growth[vkey] = r.values
        print(f"{label:52s} {row['all_cagr']:.2%}  DD {row['max_dd']:.1%}  live-since-2020 {row['live_cagr']:.2%}  "
              f"3y worst {row['roll3_worst']:.2%}  10y median {row['roll10_median']:.2%}")

    out = Path("reports/analysis")
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(single).to_csv(out / "factors_single.csv", index=False)
    pd.DataFrame([{**{k: v for k, v in r.items() if k != "mix"}, "mix": json.dumps(r["mix"])} for r in var_rows]
                 ).to_csv(out / "factors_variants.csv", index=False)
    corr.rename(index=names, columns=names).round(3).to_csv(out / "factors_correlation.csv")
    xcorr.rename(index=names, columns=names).round(3).to_csv(out / "factors_excess_correlation.csv")

    week = growth["base"].resample("W-FRI").last().index
    days = sorted(set([px.index[px.index <= d][-1] for d in week] + [E]))
    single_growth = {k: [round(float(px[k].loc[d] / px[k].iloc[0]), 4) for d in days] for k in ["L", "M", "N"] + list(FACTORS)}
    payload = {
        "end": str(E.date()), "start": str(px.index[0].date()), "live_from": LIVE_FROM,
        "single": single, "variants": var_rows, "costs": costs,
        "corr": {"labels": [names[k] for k in keys], "values": corr.round(2).to_numpy().tolist()},
        "xcorr": {"labels": [names[k] for k in FACTORS], "values": xcorr.round(2).to_numpy().tolist()},
        "growth": {"dates": [str(d.date()) for d in days],
                   "variants": {k: [round(float(v.loc[d]) / 1e5, 4) for d in days] for k, v in growth.items()},
                   "single": single_growth},
    }
    tpl = (Path(__file__).parent / "factors_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/factors/report.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
