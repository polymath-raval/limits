"""Five allocation scenarios across Nifty 100 / Midcap 150 / Smallcap 250 / Gold / S&P 500.

Each scenario is rebalanced with the ±5-point band checked at year-end (the most tax-efficient rule found
in FINDINGS.md), after tax if sold at 12.5%. Measured over:
  near term  : trailing 1 and 3 years; rolling 1- and 3-year windows
  mid term   : trailing 5 years; rolling 5-year windows
  long term  : trailing 10 years; rolling 10-year windows
  all time   : Apr 2005 – Nov 2026
plus risk: volatility, worst fall, worst/best year, 2008 and 2020 crashes, longest time below a previous high.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/scenarios.py
Writes reports/scenarios/report.html and reports/analysis/scenarios*.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import calendar_returns, rolling_cagr, summarize

TAX = 0.125
ASSETS = ["Nifty 100", "Midcap 150", "Smallcap 250", "Gold", "S&P 500"]
SCENARIOS = [
    {"key": "preserve", "name": "Capital preserver", "weights": [35, 10, 0, 35, 20],
     "who": "A goal 3–5 years away, close to or in retirement, or low tolerance for falls. Gold stands in for the "
            "stability bonds usually give (bonds were tested and lost to gold here). Money needed within 1–2 years "
            "belongs in a liquid or short-term debt fund, outside this portfolio."},
    {"key": "balanced", "name": "Balanced (current candidate)", "weights": [25, 20, 15, 20, 20],
     "who": "Mid-career, 7–10 year horizon, can sit through a 35–45% fall without selling."},
    {"key": "growth", "name": "Growth", "weights": [25, 30, 15, 10, 20],
     "who": "30s–40s with steady income and a 10+ year horizon. Gold at 10% (inside the World Gold Council's "
            "7.5–15% range for Indian portfolios), 20% international."},
    {"key": "aggressive", "name": "Aggressive", "weights": [15, 35, 25, 10, 15],
     "who": "20s or early 30s, 15+ year horizon, secure income, and proven calm in crashes. Most of the "
            "wealth is still future earnings (the life-cycle argument for more equity when young)."},
    {"key": "global", "name": "Global / rupee hedge", "weights": [20, 15, 5, 15, 45],
     "who": "Expects to spend in dollars (education abroad, emigration, foreign travel in retirement) or wants "
            "less dependence on India. Limited by S&P 500 access from India (fund caps, LRS)."},
]
BENCH = {"key": "n500", "name": "Nifty 500 buy & hold (benchmark)"}
STRESS = {
    "Apr 2005 – Dec 2024 (before gold's 2025 rally)": ("2005-04-01", "2024-12-31"),
    "2013 – 2018 (gold slump: gold −0.4% a year)": ("2013-01-01", "2018-12-31"),
    "2019 – Nov 2026 (recent)": ("2019-01-01", "2026-12-31"),
}


def longest_underwater(values: pd.Series) -> tuple[float, float]:
    """(longest stretch below a previous high, time from the max-drawdown peak back to that high) in years."""
    peak = values.cummax()
    under = values < peak * (1 - 1e-9)
    longest, start = 0.0, None
    for d, u in under.items():
        if u and start is None:
            start = d
        elif not u and start is not None:
            longest = max(longest, (d - start).days / 365.25)
            start = None
    if start is not None:
        longest = max(longest, (values.index[-1] - start).days / 365.25)
    dd = values / peak - 1
    trough = dd.idxmin()
    pk = values.loc[:trough].idxmax()
    rec = values.loc[trough:][values.loc[trough:] >= values[pk]]
    recovery = (rec.index[0] - pk).days / 365.25 if len(rec) else np.nan
    return longest, recovery


def stats_for(p: pd.DataFrame, cfg: SimConfig, E: pd.Timestamp) -> dict:
    r = simulate(p, cfg)
    s = summarize(r)
    cal = calendar_returns(r.values)
    out = {
        "all_cagr": s["after_tax_cagr"], "final": s["after_tax_if_sold"], "vol": s["volatility"],
        "max_dd": s["max_drawdown"], "worst_year": s["worst_year"], "best_year": s["best_year"],
        "worst_year_label": int(cal.idxmin()), "best_year_label": int(cal.idxmax()),
        "rebalances": s["rebalances"],
    }
    v = r.values
    for lab, a, b in (("crash_2008", "2007-12-01", "2009-06-30"), ("crash_2020", "2020-01-01", "2020-06-30"),
                      ("crash_2024", "2024-09-01", "2025-06-30")):
        seg = v.loc[a:b]
        out[lab] = float((seg / seg.cummax() - 1).min())
    out["underwater_years"], out["recovery_years"] = longest_underwater(v)
    for n in (1, 3, 5, 10):
        s0 = p.index[p.index >= E - pd.DateOffset(years=n)][0]
        out[f"trail_{n}"] = summarize(simulate(p.loc[s0:], cfg))["after_tax_cagr"]
    for n in (1, 3, 5, 10):
        rc = rolling_cagr(p, cfg, n)
        out[f"roll{n}_median"] = float(rc.median())
        out[f"roll{n}_worst"] = float(rc.min())
        out[f"roll{n}_p10"] = float(rc.quantile(.1))
        out[f"roll{n}_loss"] = float((rc < 0).mean())
        out[f"roll{n}_windows"] = int(len(rc))
    for lab, (a, b) in STRESS.items():
        ss = summarize(simulate(p.loc[a:b], cfg))
        out[f"stress::{lab}::cagr"] = ss["after_tax_cagr"]
        out[f"stress::{lab}::dd"] = ss["max_drawdown"]
    out["growth"] = v
    return out


def main():
    px = load_prices({"L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
                      "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "N": "data/nifty500.csv"},
                     calendar="L")
    A = px[["L", "M", "S", "G", "U"]]
    E = px.index[-1]
    m = A.resample("ME").last().pct_change().dropna()
    corr = m.corr().round(2)

    rows, growth = [], {}
    for sc in SCENARIOS:
        w = np.array(sc["weights"], float) / 100
        cfg = SimConfig(weights=tuple(w), band=0.05, check="yearly", tax_rate=TAX)
        st = stats_for(A, cfg, E)
        growth[sc["key"]] = st.pop("growth")
        rows.append({**{k: v for k, v in sc.items() if k != "weights"}, "weights": sc["weights"], **st})
        print(f"{sc['name']:30s} all-time {st['all_cagr']:.2%}  maxDD {st['max_dd']:.1%}  vol {st['vol']:.1%}  "
              f"3y loss {st['roll3_loss']:.0%}  10y median {st['roll10_median']:.2%}")
    st = stats_for(px[["N"]], SimConfig(weights=(1.0,), band=None, tax_rate=TAX), E)
    growth["n500"] = st.pop("growth")
    rows.append({**BENCH, "who": "Single index fund, no rebalancing.", "weights": None, **st})
    print(f"{BENCH['name']:30s} all-time {st['all_cagr']:.2%}  maxDD {st['max_dd']:.1%}")

    T = pd.DataFrame(rows)
    out = Path("reports/analysis")
    out.mkdir(parents=True, exist_ok=True)
    T.drop(columns=["who"]).to_csv(out / "scenarios.csv", index=False)

    # weekly growth series for the chart
    idx = growth["balanced"].resample("W-FRI").last().index
    days = [growth["balanced"].index[growth["balanced"].index <= d][-1] for d in idx] + [E]
    days = sorted(set(days))
    payload = {
        "end": str(E.date()), "start": str(px.index[0].date()), "assets": ASSETS,
        "rows": json.loads(T.to_json(orient="records")),
        "corr": {"labels": ASSETS, "values": corr.to_numpy().tolist()},
        "stress": list(STRESS),
        "growth": {"dates": [str(d.date()) for d in days],
                   "series": {k: [round(float(v.loc[d]) / 1e5, 4) for d in days] for k, v in growth.items()}},
    }
    tpl = (Path(__file__).parent / "scenarios_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/scenarios/report.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
