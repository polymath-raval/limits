"""Experiment: lump sum vs spreading the same money over up to 3 years.

The same total (₹36 lakh) goes in at once, or evenly over 12, 24 or 36 months, or half now and half over 36 months,
for every start month from July 2006. Money waiting to go in sits in a liquid fund (real HDFC Liquid Fund NAV) and is
moved across each month (an STP); its interest is taxed at the slab rate. Everything is sold after 5, 7 or 10 years
from the start, so each plan is compared on the same dates with the same money.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/stagger.py
Writes reports/experiments/stagger/report.html and reports/analysis/experiment_stagger.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from experiments import BASE, prices  # noqa: E402

from portfolio_sim.study import daily_prices, month_end_prices, render, run_mix  # noqa: E402

TOTAL = 3_600_000.0
SLAB = 0.30
HORIZONS = (5, 7, 10)
PORTFOLIOS = {"lead": ("Lead mix: Nifty 100 / Midcap 150 / Gold / S&P 500, 25 each", BASE),
              "n500": ("Nifty 500 index fund only", {"N": 100}),
              "mid": ("Nifty Midcap 150 index fund only", {"M": 100})}
# key, name, share invested at once, months to spread the rest over
PLANS = [("lump", "All at once", 1.0, 0), ("s12", "Spread over 12 months", 0.0, 12), ("s24", "Spread over 24 months", 0.0, 24),
         ("s36", "Spread over 36 months", 0.0, 36), ("h36", "Half now, half over 36 months", 0.5, 36)]
OUT = Path("reports/experiments/stagger/report.html")
CSV = Path("reports/analysis/experiment_stagger.csv")


def run_plan(pm, mix, a: int, b: int, share_now: float, months: int) -> dict:
    """One plan from row a to row b (sold at b): money at the end after all tax, and the worst point on the way."""
    idx = pm.index
    initial = TOTAL * share_now
    sip = (TOTAL - initial) / months if months else 0.0
    r = run_mix(pm, mix, idx[a], idx[b], initial=initial, sip=sip, sip_months=months or None)
    # waiting money in the liquid fund: bought at the start, sold month by month; what is left over is its interest
    park = 0.0
    if months:
        c = pm["LQ"].to_numpy()[a:b + 1]
        units = sip * months / c[0] - sum(sip / c[t] for t in range(months))
        park = units * c[-1] * (1 - SLAB)
    along = r.total_tax - r.final_tax                     # rebalancing tax bills paid from pocket on the way
    put = np.cumsum([(sip if t < months else 0.0) + (initial if t == 0 else 0.0) for t in range(len(r.values))])
    worst = float(np.min(r.values.to_numpy() / put - 1))
    return {"end": r.final_after_tax + park - along, "park": park, "worst": worst, "tax": r.total_tax}


def market_state() -> pd.DataFrame:
    """Nifty 500 at each month-end: fall from its high so far (from 2005) and the return over the past 12 months."""
    n = month_end_prices(daily_prices(("N",)))["N"]
    return pd.DataFrame({"dd": n / n.cummax() - 1, "r12": n / n.shift(12) - 1})


def main():
    pm, _ = prices()
    idx = pm.index
    state = market_state().reindex(idx)
    rows = []
    for pk, (_, mix) in PORTFOLIOS.items():
        for h in HORIZONS:
            for a in range(0, len(idx) - 12 * h):
                b = a + 12 * h
                res = {k: run_plan(pm, mix, a, b, s, m) for k, _, s, m in PLANS}
                for k, *_ in PLANS:
                    rows.append({"portfolio": pk, "horizon": h, "start": idx[a].date(), "plan": k, **res[k],
                                 "vs_lump": res[k]["end"] / res["lump"]["end"] - 1,
                                 "dd": state["dd"].iloc[a], "r12": state["r12"].iloc[a]})
        print("done", pk)
    df = pd.DataFrame(rows)
    CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CSV, index=False)
    return df


pct = lambda x, d=0: f"{x * 100:.{d}f}%".replace("-", "−")
lakh = lambda x: f"₹{x / 1e5:.1f} L"
BUCKETS = [("near", "Nifty 500 within 5% of its high", lambda s: s.dd >= -0.05),
           ("mid", "Nifty 500 5–20% below its high", lambda s: (s.dd < -0.05) & (s.dd > -0.20)),
           ("fall", "Nifty 500 20% or more below its high", lambda s: s.dd <= -0.20),
           ("rally", "After a 30%+ rise in Nifty 500 over 12 months", lambda s: s.r12 >= 0.30)]


def summarise(df: pd.DataFrame) -> dict:
    out = {}
    for (pk, h), g in df.groupby(["portfolio", "horizon"]):
        end = g.pivot(index="start", columns="plan", values="end")
        vs = g.pivot(index="start", columns="plan", values="vs_lump")
        worst = g.pivot(index="start", columns="plan", values="worst")
        park = g.pivot(index="start", columns="plan", values="park")
        st = g[g.plan == "lump"].set_index("start")[["dd", "r12"]]
        plans = {}
        for k, *_ in PLANS:
            v = vs[k]
            plans[k] = {"win": float((v > 0).mean()), "med": float(v.median()), "lo": float(v.min()), "lo_at": str(v.idxmin()),
                        "hi": float(v.max()), "hi_at": str(v.idxmax()), "end_med": float(end[k].median()),
                        "end_p10": float(end[k].quantile(0.1)), "end_min": float(end[k].min()), "end_min_at": str(end[k].idxmin()),
                        "worst_med": float(worst[k].median()), "worst_min": float(worst[k].min()),
                        "worst_min_at": str(worst[k].idxmin()), "park_med": float(park[k].median())}
        buckets = []
        for bk, name, f in BUCKETS:
            m = f(st)
            buckets.append({"key": bk, "name": name, "n": int(m.sum()),
                            "plans": {k: {"win": float((vs[k][m] > 0).mean()) if m.any() else None,
                                          "med": float(vs[k][m].median()) if m.any() else None} for k, *_ in PLANS if k != "lump"}})
        years = sorted({str(d)[:4] for d in vs.index})
        by_year = {k: [float((vs[k][[str(d)[:4] == y for d in vs.index]] > 0).mean()) for y in years] for k, *_ in PLANS if k != "lump"}
        rally = st.r12 >= 0.30
        out[f"{pk}|{h}"] = {"n": len(vs), "rallyYears": sorted({str(d)[:4] for d in st.index[rally]}),
                            "winYears": [y for y, x in zip(years, by_year["s36"]) if x >= 0.5], "plans": plans, "buckets": buckets, "years": years, "byYear": by_year,
                            "series": {"starts": [str(d) for d in vs.index], "dd": [round(float(x), 4) for x in st.dd],
                                       **{k: [round(float(x), 4) for x in vs[k]] for k, *_ in PLANS if k != "lump"}}}
    return out


def verdict(S: dict) -> list[str]:
    L, N, M = S["lead|7"], S["n500|7"], S["mid|7"]
    l36, n36, m36 = L["plans"]["s36"], N["plans"]["s36"], M["plans"]["s36"]
    nr = next(b for b in N["buckets"] if b["key"] == "rally")
    nn = next(b for b in N["buckets"] if b["key"] == "near")
    lr = next(b for b in L["buckets"] if b["key"] == "rally")
    return [
        f"<b>No: spreading over 3 years usually ends with less.</b> Sold 7 years after the start, the lead mix spread over 36 months beat investing at once in {pct(l36['win'])} of {L['n']} start months, and ended a median {pct(-l36['med'])} poorer (₹36 lakh in: {lakh(l36['end_med'])} vs {lakh(L['plans']['lump']['end_med'])}). Nifty 500 alone: won in {pct(n36['win'])}, median {pct(n36['med'])}; Midcap 150 alone: {pct(m36['win'])}, median {pct(m36['med'])}. Shorter spreads cost less: 12 months won {pct(L['plans']['s12']['win'])} of the time for the lead mix ({pct(N['plans']['s12']['win'])} for Nifty 500).",
        f"<b>Why:</b> over 36 months the money is on average only half invested, earning a liquid fund's ~6–7% (taxed at the slab rate) instead of equity's ~12–15%. Markets rose in most 3-year stretches, so waiting usually meant buying higher. Spreading wins only when a big fall comes during the spreading years: for Nifty 500 it won in most start months of {', '.join(N['winYears']) or 'no year'}; for the lead mix in {', '.join(L['winYears']) or 'no year'}.",
        f"<b>It hardly depends on when you start, for the lead mix:</b> even after a 30%+ yearly rise in Nifty 500 the 36-month spread won only {pct(next(p for k, p in lr['plans'].items() if k == 's36')['win'])} of the time. The mix's gold and S&amp;P 500 already cushion an Indian crash, and rebalancing buys the dip for you. <b>For a single Indian equity fund it does:</b> after a 30%+ rally ({nr['n']} such start months across {len(N['rallyYears'])} years, overlapping, so weaker evidence than the count suggests) spreading Nifty 500 over 36 months won {pct(nr['plans']['s36']['win'])} of the time (median {'+' if nr['plans']['s36']['med'] >= 0 else ''}{pct(nr['plans']['s36']['med'], 1)}); starting within 5% of a high, {pct(nn['plans']['s36']['win'])}.",
        f"<b>What spreading does buy: a smaller worst moment.</b> The deepest the portfolio fell below the money put in so far: lead mix {pct(l36['worst_min'])} spread vs {pct(L['plans']['lump']['worst_min'])} at once; Nifty 500 {pct(n36['worst_min'])} vs {pct(N['plans']['lump']['worst_min'])}. If a 60% paper loss on a fresh lump would make you sell, spreading (or the mix) is cheap insurance; if not, it is a cost.",
        f"<b>Worst outcomes:</b> the lowest ending amount across all start months was {lakh(l36['end_min'])} spread vs {lakh(L['plans']['lump']['end_min'])} at once for the lead mix; Nifty 500 {lakh(n36['end_min'])} vs {lakh(N['plans']['lump']['end_min'])}. Spreading lifts the very worst case a little for a single fund, not for the mix.",
        f"<b>Half now, half over 36 months</b> sits in between, as expected: it wins in the same start months as the full spread, with half the gain or loss (lead mix median {pct(L['plans']['h36']['med'], 1)}).",
    ]


METHOD = [
    f"₹{TOTAL / 1e5:.0f} lakh, every start month from July 2006 (the first month with liquid-fund history) for which the holding period fits; everything sold after 5, 7 or 10 years from the start. Start months overlap, so they are far from independent: the 2008 crash and the 2020 dip drive most of the wins.",
    "Spread plans buy the same amount at each month-end (the first instalment in the start month). Waiting money sits in a liquid fund (HDFC Liquid Fund NAV) and is moved across each month; its gain is taxed at the 30% slab rate.",
    "Each plan uses the portfolio engine (portfolio_sim/flows.py): month-end prices after fund costs, FIFO tax lots, current Indian tax rules, the mix rebalanced to target when a holding is 5+ points off in December. Money at the end = value after selling and paying tax, plus the liquid fund's interest after tax, minus any tax bills paid along the way.",
    "\"Worst point vs money put in\" = the lowest the portfolio's value was against the total invested by that month (a paper loss on your own money).",
    "Market state at the start uses Nifty 500's month-end level against its highest level since April 2005, and its return over the previous 12 months.",
]


if __name__ == "__main__":
    df = main()
    S = summarise(df)
    payload = {"title": "Lump sum vs spreading over 3 years", "total": TOTAL, "horizons": list(HORIZONS),
               "portfolios": {k: v[0] for k, v in PORTFOLIOS.items()}, "plans": [[k, n] for k, n, *_ in PLANS],
               "summary": S, "verdict": verdict(S), "method": METHOD,
               "period": f"{pd.Timestamp(df.start.min()):%b %Y} onwards (as far as each holding period allows)"}
    render(Path(__file__).parent / "stagger_template.html", payload, OUT)
    for v in payload["verdict"]:
        print("-", v)
