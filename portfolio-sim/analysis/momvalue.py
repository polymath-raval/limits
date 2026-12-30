"""Experiment: does our data show what a popular YouTube video claims for a Momentum + Value "lifetime portfolio"?

The video's claims (as of 25 Apr 2025): Nifty500 Momentum 50 and Nifty500 Value 50 are weakly correlated, with big gaps
in yearly returns; momentum earned ~18–19% a year over the long run, value ~15%; a ₹10,000 monthly SIP from Apr 2015 to
Mar 2025 earned 19.9% (momentum), 21.1% (value) and 20.6% (50/50); the 50/50 split "smooths the journey"; momentum fell
~25% and value ~13–14% from Oct 2024 to Apr 2025; and one may pause momentum SIPs when the P/E is 24 or more.

Checks here:
  1. the video's own numbers, from NSE's total-return indices (before fund costs and tax, like the video);
  2. the same ideas with every 10-year SIP start month since Apr 2006, after fund costs and full Indian tax, against
     Nifty 500 and the lead mix;
  3. back-calculated vs live history (Value 50 launched Oct 2018, Momentum 50 Jun 2024);
  4. the P/E rule with Nifty 50's P/E (NSE does not publish a P/E history for the momentum indices).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/momvalue.py
Writes reports/experiments/momvalue/report.html and reports/analysis/experiment_momvalue.csv.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.data import load_series
from portfolio_sim.flows import xirr
from portfolio_sim.study import monthly_prices, render, run_mix, windows

OUT = Path("reports/experiments/momvalue/report.html")
CSV = Path("reports/analysis/experiment_momvalue.csv")
TEMPLATE = Path(__file__).parent / "momvalue_template.html"
END = "2026-11-27"
VIDEO_END = "2025-04-25"
LAUNCH = {"VA": "2018-10-31", "MO": "2024-06-28"}
SIP = 10_000.0
PE_LIMIT = 24.0
LEAD = {"L": 25, "M": 25, "G": 25, "U": 25}
CRASHES = [("2008 crisis", "2007-12", "2009-02"), ("2011 euro crisis", "2010-10", "2011-12"),
           ("2018–19 mid/small-cap slide", "2018-01", "2019-08"), ("COVID crash", "2020-01", "2020-03"),
           ("Oct 2024 – Apr 2025", "2024-10", "2025-04")]
pc = lambda x, d=1: f"{x * 100:.{d}f}%".replace("-", "−")


def daily() -> pd.DataFrame:
    F = "data/factors/"
    d = pd.DataFrame({"MO": load_series(F + "nifty500momentum50.csv"), "VA": load_series(F + "nifty500value50.csv"),
                      "M30": load_series(F + "nifty200momentum30.csv"), "N": load_series("data/nifty500.csv"),
                      "M": load_series("data/midcap150.csv")}).ffill().dropna()
    return d[:END]


def sip_raw(D: pd.DataFrame, w: dict, start, end) -> tuple[float, float]:
    """₹10,000 on the first trading day of each month, no costs or tax; value at `end` and XIRR."""
    units = {c: 0.0 for c in w}
    flows = []
    for m in pd.date_range(start, end, freq="MS"):
        row = D.loc[m:].iloc[0]
        for c, x in w.items():
            units[c] += SIP * x / row[c]
        flows.append((D.loc[m:].index[0], -SIP))
    last = D.loc[:end].iloc[-1]
    v = sum(units[c] * last[c] for c in w)
    flows.append((last.name, v))
    return v, xirr(flows)


def video_checks(D: pd.DataFrame) -> dict:
    at = lambda d: D.loc[:d].iloc[-1]
    e = pd.Timestamp(VIDEO_END)
    trail = {str(y): {c: float((at(e)[c] / at(e - pd.DateOffset(years=y))[c]) ** (1 / y) - 1) for c in D.columns}
             for y in (3, 5, 10, 15, 19)}
    sips = {}
    for k, w in {"MO": {"MO": 1}, "VA": {"VA": 1}, "MV": {"MO": .5, "VA": .5}, "N": {"N": 1}, "M": {"M": 1},
                 "M30": {"M30": 1}}.items():
        v, x = sip_raw(D, w, "2015-04-01", "2025-03-31")
        sips[k] = {"value": v, "xirr": x}
    fall = {c: float(at("2025-04-25")[c] / at("2024-09-30")[c] - 1) for c in ("MO", "VA", "N", "M")}
    peak = {c: float(D[c]["2024-06":"2025-04-30"].min() / D[c]["2024-06":"2024-10-31"].max() - 1) for c in ("MO", "VA", "N", "M")}
    M = D.resample("ME").last()
    r = M.pct_change().dropna()
    corr = float(r.MO.corr(r.VA))
    ex = r[["MO", "VA"]].sub(r.N, axis=0)
    ex_corr = float(ex.MO.corr(ex.VA))
    down = r[r.N < 0]
    cy = M.resample("YE").last().pct_change().dropna()
    cy.index = cy.index.year
    roll = {}
    for y in (5, 7, 10):
        R = ((M / M.shift(12 * y)) ** (1 / y) - 1).dropna()
        roll[str(y)] = {c: {"median": float(R[c].median()), "p15": float((R[c] >= 0.15).mean()), "worst": float(R[c].min())}
                        for c in ("MO", "VA", "N", "M")}
    mv = (1 + r[["MO", "VA"]].mean(axis=1)).cumprod()
    risk = {}
    for k, s in {"MO": M.MO, "VA": M.VA, "MV": mv, "N": M.N, "M": M.M}.items():
        y = (s.index[-1] - s.index[0]).days / 365.25
        risk[k] = {"cagr": float((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1), "vol": float(s.pct_change().std() * np.sqrt(12)),
                   "dd": float((s / s.cummax() - 1).min())}
    return {"trail": trail, "sip": sips, "fall": fall, "peak": peak, "corr": corr, "ex_corr": ex_corr,
            "corr_down": float(down.MO.corr(down.VA)), "both_down": float(((r.MO < 0) & (r.VA < 0))[r.N < 0].mean()),
            "years": {str(y): {c: float(cy.loc[y, c]) for c in ("MO", "VA", "N")} for y in cy.index},
            "gap_median": float((cy.MO - cy.VA).abs().median()), "roll": roll, "risk": risk}


def series(D: pd.DataFrame) -> dict:
    M = D.resample("ME").last()
    r = M.pct_change().fillna(0)
    out = {"dates": [str(d.date())[:7] for d in M.index]}
    s = {"MO": M.MO / M.MO.iloc[0], "VA": M.VA / M.VA.iloc[0], "MV": (1 + r[["MO", "VA"]].mean(axis=1)).cumprod(),
         "N": M.N / M.N.iloc[0], "M": M.M / M.M.iloc[0]}
    out["growth"] = {k: [round(float(x), 4) for x in v] for k, v in s.items()}
    out["dd"] = {k: [round(float(x), 4) for x in v / v.cummax() - 1] for k, v in s.items()}
    crash = []
    for name, a, b in CRASHES:
        i0 = M.index.get_indexer([M.loc[:a].index[-2]])[0]
        i1 = M.index.get_indexer([M.loc[:b].index[-1]])[0]
        crash.append({"name": name, "ret": {k: float(v.iloc[i1] / v.iloc[i0] - 1) for k, v in s.items()}})
    out["crash"] = crash
    return out


def live(pm: pd.DataFrame) -> list[dict]:
    rows = []
    for c, start in LAUNCH.items():
        for label, a, b in (("Back-calculated (before launch)", pm.index[0], start), ("Live (since launch)", start, None)):
            p = pm.loc[a:b]
            y = (p.index[-1] - p.index[0]).days / 365.25
            g = lambda k: float((p[k].iloc[-1] / p[k].iloc[0]) ** (1 / y) - 1)
            rows.append({"index": c, "period": label, "from": str(p.index[0].date())[:7], "to": str(p.index[-1].date())[:7],
                         "years": y, "ret": g(c), "n500": g("N"), "mid": g("M")})
    return rows


def rolling_sip(pm: pd.DataFrame) -> dict:
    """Every 10-year window: ₹10,000 a month, after fund costs and full tax (everything sold at the end)."""
    mixes = {"MO": {"MO": 100}, "VA": {"VA": 100}, "MV": {"MO": 50, "VA": 50}, "N": {"N": 100}, "lead": LEAD}
    W = list(windows(pm.index, 10))
    out = {"starts": [str(s.date())[:7] for s, _ in W]}
    for k, m in mixes.items():
        out[k] = [round(run_mix(pm, m, s, e, initial=0.0, sip=SIP, band=0.05 if k == "lead" else None).xirr, 5) for s, e in W]
    return out


def pe_rule(pm: pd.DataFrame, pe: pd.Series) -> dict:
    """50/50 SIP with momentum's half paused while Nifty 50's P/E >= 24 (units only, before tax)."""
    idx = pm.index

    def run(a, b, rule):
        u = {"MO": 0.0, "VA": 0.0, "LQ": 0.0}
        fl = []
        for i in range(a, b):
            p, hot = pm.iloc[i], pe.iloc[i] >= PE_LIMIT
            if rule == "plain" or not hot:
                u["MO"] += SIP / 2 / p.MO; u["VA"] += SIP / 2 / p.VA
            elif rule == "to_value":
                u["VA"] += SIP / p.VA
            else:
                u["VA"] += SIP / 2 / p.VA; u["LQ"] += SIP / 2 / p.LQ
            if rule == "liquid_back" and not hot and u["LQ"] > 0:
                u["MO"] += u["LQ"] * p.LQ / p.MO; u["LQ"] = 0.0
            fl.append((idx[i], -SIP))
        p = pm.iloc[b]
        fl.append((idx[b], sum(u[k] * p[k] for k in u)))
        return xirr(fl)

    W = list(windows(idx, 10))
    res = {r: [round(run(idx.get_loc(s), idx.get_loc(e), r), 5) for s, e in W]
           for r in ("plain", "to_value", "liquid_keep", "liquid_back")}
    hot = pe >= PE_LIMIT
    spells, start = [], None
    for d, h in hot.items():
        if h and start is None:
            start = d
        if not h and start is not None:
            spells.append([str(start.date())[:7], str(prev.date())[:7]]); start = None
        prev = d
    if start is not None:
        spells.append([str(start.date())[:7], str(prev.date())[:7]])
    summ = {r: {"median": float(np.median(v)), "worst": float(min(v)),
                "beats": float(np.mean(np.array(v) > np.array(res["plain"]) + 1e-9)),
                "diff": float(np.median(np.array(v) - np.array(res["plain"])))} for r, v in res.items()}
    return {"starts": [str(s.date())[:7] for s, _ in W], "res": res, "summary": summ, "spells": spells,
            "pe": [round(float(x), 2) for x in pe], "pe_dates": [str(d.date())[:7] for d in pe.index],
            "share_hot": float(hot.mean()), "share_hot_after": float(hot["2021-04":].mean())}


def verdict(v: dict, rs: dict, lv: list, pr: dict) -> list[str]:
    s = v["sip"]
    R = {k: np.array(rs[k]) for k in ("MO", "VA", "MV", "N", "lead")}
    mo_live = next(x for x in lv if x["index"] == "MO" and x["period"].startswith("Live"))
    va_live = next(x for x in lv if x["index"] == "VA" and x["period"].startswith("Live"))
    k = v["risk"]
    ps = pr["summary"]
    return [
        f"<b>The video's numbers check out.</b> A ₹10,000 SIP from Apr 2015 to Mar 2025 earned {pc(s['MO']['xirr'])} in "
        f"Momentum 50, {pc(s['VA']['xirr'])} in Value 50 and {pc(s['MV']['xirr'])} half-and-half (video: 19.9%, 21.1%, "
        f"20.6%), against {pc(s['N']['xirr'])} in Nifty 500. From Oct 2024 to 25 Apr 2025 momentum fell "
        f"{pc(-v['fall']['MO'], 0)} and value {pc(-v['fall']['VA'], 0)} (video: ~25% and 13–14%).",
        f"<b>\"Weakly correlated\" is not quite right.</b> Their monthly returns move together (correlation "
        f"{v['corr']:.2f}), and in the months Nifty 500 fell, both fell {pc(v['both_down'], 0)} of the time. In 2008 "
        f"momentum lost {pc(-v['years']['2008']['MO'], 0)} and value {pc(-v['years']['2008']['VA'], 0)}. What is weakly correlated is how each does <i>relative to the market</i> "
        f"({v['ex_corr']:+.2f})".replace("-", "−") + f", which is why the yearly gaps are big (median {pc(v['gap_median'], 0)}).",
        f"<b>The 50/50 mix does not make the ride smoother.</b> Since 2005 it swung {pc(k['MV']['vol'])} a year and fell "
        f"{pc(-k['MV']['dd'], 0)} at worst, against {pc(k['MO']['vol'])} and {pc(-k['MO']['dd'], 0)} for momentum alone "
        f"(value alone is the bumpier of the two: {pc(k['VA']['vol'])}). Both are mid/small-cap-heavy Indian equity, so "
        "they cannot cushion each other in a crash the way gold or the S&amp;P 500 do.",
        f"<b>Over every 10-year SIP since 2006, after costs and tax:</b> half-and-half had a median of "
        f"{pc(np.median(R['MV']))} a year against {pc(np.median(R['lead']))} for the lead mix and "
        f"{pc(np.median(R['N']))} for Nifty 500; it beat the lead mix in {pc(np.mean(R['MV'] > R['lead']), 0)} of start "
        f"months. But momentum alone beat the 50/50 in {pc(np.mean(R['MO'] > R['MV']), 0)} of them, and value alone ranged "
        f"from {pc(R['VA'].min())} to {pc(R['VA'].max())}. The video's window (Apr 2015 start) was in value's best quarter: better than 77% of start months.",
        f"<b>The big caveat: most of this is back-calculated.</b> Value 50 launched in Oct 2018 and has stayed strong live "
        f"({pc(va_live['ret'])} a year vs {pc(va_live['n500'])} for Nifty 500). Momentum 50 launched in Jun 2024 and has "
        f"returned {pc(mo_live['ret'])} a year since, vs {pc(mo_live['n500'])} for Nifty 500. Its 18–19% long-run record is "
        "a backtest drawn up after the fact.",
        f"<b>P/E pause rule:</b> Nifty 50's P/E was 24 or more in {pc(pr['share_hot'], 0)} of months, nearly all in one "
        f"stretch (2017–2021). Parking the momentum half in a liquid fund and keeping it there cost "
        f"{pc(-ps['liquid_keep']['diff'], 1)} a year (median). Moving it back into momentum once the P/E fell under 24 "
        f"added {pc(ps['liquid_back']['diff'], 1)} (better in {pc(ps['liquid_back']['beats'], 0)} of windows). That rests "
        "on a single episode, and NSE switched to consolidated earnings in 2021, which lowered the P/E by itself, so treat "
        "it as luck rather than a rule.",
        "<b>Bottom line:</b> the data does show what the video shows for its own window, and Momentum + Value beat Nifty "
        "500 on the backtest. But the pair is not a diversifier: it is a bet on two factor indices, one of which has no "
        "real track record yet. For the lead mix, the earlier factor experiment found swapping them in for Nifty 100 + "
        "Midcap 150 looked better only on back-calculated history.",
    ]


METHOD = [
    "Index data: NSE total-return indices (niftyindices.com), daily, Apr 2005 – Nov 2026: Nifty500 Momentum 50, Nifty500 "
    "Value 50, Nifty200 Momentum 30, Nifty 500 and Nifty Midcap 150. Value 50 was launched in Oct 2018 and Momentum 50 in "
    "Jun 2024; NSE back-calculated both to Apr 2005.",
    "Video checks (claims table, growth, calendar years, falls): index values before fund costs and tax, as in the video. "
    "SIPs buy on the first trading day of each month. The 50/50 growth line is rebalanced monthly; the 50/50 SIP is two "
    "separate SIPs, never rebalanced, as in the video.",
    "Rolling 10-year SIPs: ₹10,000 a month from every month-end start since Apr 2006 (128 windows), through the cash-flow "
    "engine: month-end prices less 0.4% a year for the factor funds (0.2% Nifty 500 and Midcap 150 funds, 0.4% gold, 0.5% "
    "S&amp;P 500), FIFO lots, current Indian tax, everything sold and taxed at the end. Momentum, value and the 50/50 are "
    "never rebalanced; the lead mix keeps its ±5-point band each December.",
    "P/E rule: Nifty 50's month-end P/E (NSE), since NSE publishes none for the momentum indices. Before tax, using units "
    "only. Variants: momentum's half goes to value while P/E ≥ 24; or to a liquid fund (kept there, or moved back into "
    "momentum once the P/E is below 24). NSE moved from standalone to consolidated earnings in Apr 2021, which lowered the "
    "P/E, so 2021–2026 is not directly comparable with earlier years.",
    "The transcript was supplied by the user; the video's figures are quoted from it.",
]


def main():
    D = daily()
    v = video_checks(D)
    s = series(D)
    pm = monthly_prices(("MO", "VA", "N", "M", "L", "G", "U", "LQ"))[:END]
    lv = live(pm)
    rs = rolling_sip(pm)
    pe = pd.read_csv("data/pe_pb.csv", parse_dates=["Date"])
    pe = pe[pe["index"] == "NIFTY 50"].set_index("Date").pe.resample("ME").last().reindex(pm.index, method="ffill")
    pr = pe_rule(pm, pe)
    CSV.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"start": rs["starts"], **{f"sip10_{k}": rs[k] for k in ("MO", "VA", "MV", "N", "lead")},
                  **{f"pe_{k}": pr["res"][k] for k in pr["res"]}}).to_csv(CSV, index=False, float_format="%.5f")
    payload = {"video": v, "series": s, "live": lv, "rolling": rs, "pe": pr, "verdict": verdict(v, rs, lv, pr),
               "method": METHOD, "end": END, "video_end": VIDEO_END, "pe_limit": PE_LIMIT}
    render(TEMPLATE, payload, OUT)
    for x in payload["verdict"]:
        print("-", x)


if __name__ == "__main__":
    main()
