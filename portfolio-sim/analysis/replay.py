"""Replay: ₹10 lakh in the lead mix (Nifty 100 / Midcap 150 / Gold / S&P 500, 25 each, ±5 points checked each
December) from April 2005, month by month, next to the same mix never rebalanced and a Nifty 500 index fund.

Same engine as every other report (portfolio_sim/flows.py): month-end prices after fund costs, FIFO tax lots,
current Indian tax rules, rebalancing tax paid each March from your pocket. The page plays it back as an animation
with each chapter of market history judged against Nifty 500; analysis/replay_video.py records it as an MP4.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/replay.py
Writes reports/replay/report.html.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.study import monthly_prices, render, run_mix

LEAD = {"L": 25, "M": 25, "G": 25, "U": 25}
PARTS = list(LEAD)
OUT = Path("reports/replay/report.html")
TEMPLATE = Path(__file__).parent / "replay_template.html"
# (name, first month, last month, why). Judged on the numbers: the mix's return vs Nifty 500 over the chapter.
CHAPTERS = [
    ("India's boom", "2005-04", "2007-12",
     "Indian shares more than tripled. The mix held only half in India, so it trailed, and each December it sold "
     "Indian shares that had run ahead to top up gold and the S&P 500."),
    ("The 2008 crash", "2008-01", "2009-02",
     "Indian shares lost more than half. Gold rose, so the mix fell far less. In December 2008 the check sold gold "
     "near its high and bought Indian shares near the bottom. Gold had grown to 45% of the mix, the widest drift "
     "of the whole run."),
    ("The rebound", "2009-03", "2010-12",
     "India doubled off the bottom. The mix gained less in percent, but from a much higher base, and the shares "
     "bought in December 2008 did the heavy lifting."),
    ("Euro crisis and a falling rupee", "2011-01", "2013-12",
     "Indian shares went nowhere and fell hard in 2011 while the rupee slid. Gold and then the S&P 500, both priced "
     "in dollars, carried the mix."),
    ("India's midcap run", "2014-01", "2017-12",
     "A long Indian rally led by midcaps. Gold went sideways. Over the four years the mix ended about 3 points a year "
     "behind a pure Indian fund: the stretch where holding it takes the most patience."),
    ("Midcap slump, US strength", "2018-01", "2019-12",
     "Midcaps fell while the S&P 500 and gold rose. The mix pulled ahead with less drama."),
    ("COVID crash and recovery", "2020-01", "2020-12",
     "A sharp fall in March and a fast recovery. Gold cushioned the fall and every part ended the year up."),
    ("Post-COVID India boom", "2021-01", "2023-12",
     "Midcaps more than doubled while the S&P 500 fell in 2022. The mix kept up in some years and lagged in "
     "others, ending a little behind."),
    ("Gold's run", "2024-01", "2026-11",
     "Gold rose about 70% in 2025 alone while Indian shares stalled. The mix pulled clearly ahead, and the December "
     "2025 check sold gold to buy Indian shares again, with a tax bill to match."),
]


def chapter_stats(dates, mix, bh, n5, parts):
    out = []
    for name, a, b, why in CHAPTERS:
        ia = max(0, int(np.searchsorted(dates, pd.Timestamp(a))) - 1)        # value at the end of the month before
        ib = int(np.searchsorted(dates, pd.Timestamp(b) + pd.offsets.MonthEnd(0), side="right")) - 1

        def ret(s):
            return float(s[ib] / s[ia] - 1)

        def dd(s):
            seg = s[ia:ib + 1]
            return float((seg / np.maximum.accumulate(seg) - 1).min())
        m, n = ret(mix), ret(n5)
        gap = (1 + m) ** (12 / max(ib - ia, 1)) - (1 + n) ** (12 / max(ib - ia, 1))     # a year, so chapters compare
        verdict = "good" if gap > 0.02 else "bad" if gap < -0.02 else "even"
        out.append({"name": name, "a": ia, "b": ib, "why": why, "mix": m, "bh": ret(bh), "n500": n, "gap": gap,
                    "dd_mix": dd(mix), "dd_n500": dd(n5), "parts": {k: ret(parts[k]) for k in PARTS},
                    "verdict": verdict})
    return out


def main():
    pm = monthly_prices(("L", "M", "G", "U", "N"))
    r = run_mix(pm, LEAD)
    bh = run_mix(pm, LEAD, band=None)
    n5 = run_mix(pm, {"N": 100})
    dates = pm.index
    T = len(dates)

    w = r.weights[PARTS].to_numpy()
    px = pm[PARTS].to_numpy()
    val = r.values.to_numpy()
    # weights just before each row's trades: last row's weights drifted by this month's price moves
    pre = np.vstack([w[:1], w[:-1] * px[1:] / px[:-1]])
    pre = pre / pre.sum(axis=1, keepdims=True)
    trades = []
    for t in range(1, T - 1):
        if np.abs(w[t] - pre[t]).max() > 0.005:
            trades.append({"t": t, "pre": pre[t].round(4).tolist(), "post": w[t].round(4).tolist(),
                           "amt": ((w[t] - pre[t]) * val[t]).round(0).tolist()})
    # tax by financial year is paid in March at the end of that year (the last FY is the final sale)
    tax = [{"t": int(np.searchsorted(dates, pd.Timestamp(f"{fy}-03-31"), side="right")) - 1, "fy": fy, "amt": round(v)}
           for fy, v in sorted(r.tax_by_fy.items()) if v > 0 and fy < max(r.tax_by_fy)]

    mixv, bhv, nv = val, bh.values.to_numpy(), n5.values.to_numpy()
    parts = {k: pm[k].to_numpy() / pm[k].iloc[0] for k in PARTS}
    chapters = chapter_stats(dates, mixv, bhv, nv, parts)

    def dd(s):
        return (s / np.maximum.accumulate(s) - 1)
    payload = {
        "dates": [d.strftime("%Y-%m") for d in dates],
        "mix": mixv.round(0).tolist(), "bh": bhv.round(0).tolist(), "n500": nv.round(0).tolist(),
        "w": w.round(4).tolist(), "bhw": bh.weights[PARTS].to_numpy().round(4).tolist(),
        "dd": dd(mixv).round(4).tolist(), "ddN": dd(nv).round(4).tolist(), "ddB": dd(bhv).round(4).tolist(),
        "parts": {k: v.round(4).tolist() for k, v in parts.items()},
        "trades": trades, "tax": tax, "chapters": chapters,
        "end": {"mix": float(r.final_after_tax), "bh": float(bh.final_after_tax), "n500": float(n5.final_after_tax),
                "mix_x": r.xirr, "bh_x": bh.xirr, "n500_x": n5.xirr,
                "mix_dd": r.max_drawdown, "bh_dd": bh.max_drawdown, "n500_dd": n5.max_drawdown,
                "tax_along": float(sum(x["amt"] for x in tax)), "tax_end_mix": float(r.final_tax),
                "tax_end_bh": float(bh.final_tax), "tax_end_n500": float(n5.final_tax)},
    }
    for c in chapters:
        print(f"{c['name']:32s} mix {c['mix']:+.0%} bh {c['bh']:+.0%} n500 {c['n500']:+.0%} gap/yr {c['gap']:+.1%} "
              f"dd {c['dd_mix']:.0%}/{c['dd_n500']:.0%} {c['verdict']}  " +
              " ".join(f"{k} {v:+.0%}" for k, v in c['parts'].items()))
    print({k: (round(v, 3) if abs(v) < 5 else round(v)) for k, v in payload["end"].items()})
    render(TEMPLATE, payload, OUT)


if __name__ == "__main__":
    main()
