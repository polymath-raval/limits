"""Experiment: lump sum vs spreading the same money over up to 3 years, across as many market eras as the data allow.

The same total (₹36 lakh) goes in at once, or evenly over 12, 24 or 36 months, or half now and half over 36 months.
Money waiting to go in sits in a liquid fund and is moved across each month (an STP); its interest is taxed at the slab
rate. Everything is sold after 5, 7 or 10 years from the start, so each plan is compared on the same dates with the
same money. Three sets of observations:

  recent     every start month from July 2006 with the real indices (lead mix, Nifty 500, Midcap 150)
  long       every start month from January 1995 (needs `python -m portfolio_sim.fetch --long`): Nifty 500 TRI from
             1995, gold and the S&P 500 TR in rupees (monthly-average USD/INR before 2005), the call-money rate + 0.45%
             as the liquid fund before April 2006; Nifty 500 alone and a lead-like mix (Nifty 500 50 / gold 25 /
             S&P 500 25), with eras and non-overlapping windows
  simulated  1,000 seven-year histories per scenario, stitched from random 24-month blocks of 1995–2026 (all assets
             together), from all years, only 1995–2005, only 2006–2026, or all years with equity 3% a year lower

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

from portfolio_sim.data import load_series  # noqa: E402
from portfolio_sim.study import COSTS, daily_prices, month_end_prices, render, run_mix  # noqa: E402

TOTAL = 3_600_000.0
SLAB = 0.30
HORIZONS = (5, 7, 10)
PORTFOLIOS = {"lead": ("Lead mix: Nifty 100 / Midcap 150 / Gold / S&P 500, 25 each", BASE),
              "n500": ("Nifty 500 index fund only", {"N": 100}),
              "mid": ("Nifty Midcap 150 index fund only", {"M": 100})}
LONG_PORTFOLIOS = {"n500": ("Nifty 500 index fund only", {"N": 100}),
                   "proxy": ("Lead-like mix: Nifty 500 50 / Gold 25 / S&P 500 25", {"N": 50, "G": 25, "U": 25})}
LIQUID_PREMIUM = 0.0045            # liquid fund vs call-money rate, 2007–2026 (7.0% vs 6.5% a year)
ERAS = [("1995–99", 1995, 1999), ("2000–04", 2000, 2004), ("2005–09", 2005, 2009), ("2010–14", 2010, 2014),
        ("2015–19", 2015, 2019), ("2020–21", 2020, 2021)]
BOOT = {"all": ("Blocks from all of 1995–2026", 1995, 2026, 0.0), "lost": ("Only 1995–2005 (a flat decade for India)", 1995, 2005, 0.0),
        "recent": ("Only 2006–2026", 2006, 2026, 0.0), "haircut": ("All years, equity and gold 3% a year lower", 1995, 2026, 0.03)}
PATHS, BLOCK, BOOT_YEARS = 1000, 24, 7
# key, name, share invested at once, months to spread the rest over
PLANS = [("lump", "All at once", 1.0, 0), ("s12", "Spread over 12 months", 0.0, 12), ("s24", "Spread over 24 months", 0.0, 24),
         ("s36", "Spread over 36 months", 0.0, 36), ("h36", "Half now, half over 36 months", 0.5, 36)]
OUT = Path("reports/experiments/stagger/report.html")
CSV = Path("reports/analysis/experiment_stagger.csv")
BOOT_CSV = Path("reports/analysis/experiment_stagger_simulated.csv")
ROOT_DATA = Path(__file__).resolve().parents[1] / "data"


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


def _monthly(s: pd.Series) -> pd.Series:
    return s.resample("ME").last().dropna()


def _splice(pre: pd.Series, post: pd.Series) -> pd.Series:
    """Monthly series: `pre` rescaled to meet `post` at post's first month, then `post`."""
    m0 = post.index[0]
    return pd.concat([pre[pre.index < m0] * post[m0] / pre[m0], post]).sort_index()


def long_prices() -> pd.DataFrame:
    """Month-end prices from Jan 1995 after fund costs: N, G, U (in rupees) and LQ (see the module docstring)."""
    L = ROOT_DATA / "long"
    fx = pd.read_csv(L / "usdinr_monthly.csv", parse_dates=["Date"]).set_index("Date").Value
    fx.index = fx.index + pd.offsets.MonthEnd(0)
    n = _splice(_monthly(load_series(L / "nifty500_tri_1995.csv")), _monthly(load_series(ROOT_DATA / "nifty500.csv")))
    sp = _monthly(load_series(L / "sp500tr_usd_1988.csv")) * fx
    u = _splice(sp.dropna(), _monthly(load_series(ROOT_DATA / "sp500tr_inr.csv")))
    g = pd.read_csv(L / "gold_usd_monthly.csv")
    g = pd.Series(g.Price.to_numpy(), index=pd.to_datetime(g.Date) + pd.offsets.MonthEnd(0)) * fx
    g = _splice(g.dropna(), _monthly(load_series(ROOT_DATA / "gold_inr.csv")))
    cm = pd.read_csv(L / "callmoney_in.csv", parse_dates=["Date"]).set_index("Date").Value / 100
    cm.index = cm.index + pd.offsets.MonthEnd(0)
    lq = ((1 + cm + LIQUID_PREMIUM) ** (1 / 12)).cumprod()
    lq = _splice(lq, _monthly(load_series(ROOT_DATA / "liquid_fund.csv")))
    px = pd.DataFrame({"N": n, "G": g, "U": u, "LQ": lq}).loc["1995-01-31":n.index[-1]].ffill().dropna()
    t = (px.index - px.index[0]).days.to_numpy() / 365.25
    for c in ("N", "G", "U"):
        px[c] = px[c] * np.exp(-COSTS[c] * t)
    return px


def rolling(pm: pd.DataFrame, portfolios: dict, state: pd.DataFrame, src: str) -> list:
    """Every start month and horizon: each plan's result."""
    idx, rows = pm.index, []
    st = state.reindex(idx, method="ffill")
    for pk, (_, mix) in portfolios.items():
        for h in HORIZONS:
            for a in range(0, len(idx) - 12 * h):
                b = a + 12 * h
                res = {k: run_plan(pm, mix, a, b, s, m) for k, _, s, m in PLANS}
                for k, *_ in PLANS:
                    rows.append({"source": src, "portfolio": pk, "horizon": h, "start": idx[a].date(), "plan": k, **res[k],
                                 "vs_lump": res[k]["end"] / res["lump"]["end"] - 1,
                                 "dd": st["dd"].iloc[a], "r12": st["r12"].iloc[a]})
        print("done", src, pk, flush=True)
    return rows


def bootstrap(lp: pd.DataFrame, seed: int = 11) -> list:
    """Simulated histories: random 24-month blocks of real monthly returns (all assets on the same months)."""
    R = lp.pct_change().dropna()
    T = 12 * BOOT_YEARS + 1
    dates = pd.date_range("2001-01-31", periods=T, freq="ME")
    plans = [p for p in PLANS if p[0] in ("lump", "s12", "s36")]
    rows = []
    for sk, (_, y0, y1, cut) in BOOT.items():
        rng = np.random.default_rng(seed)
        r = R[(R.index.year >= y0) & (R.index.year <= y1)].to_numpy().copy()
        for j, c in enumerate(R.columns):
            if c in ("N", "U", "G"):
                r[:, j] = (1 + r[:, j]) * (1 - cut) ** (1 / 12) - 1
        n = len(r)
        for path in range(PATHS):
            starts = rng.integers(0, n - BLOCK + 1, size=(T - 1) // BLOCK + 1)
            rr = np.concatenate([r[s0:s0 + BLOCK] for s0 in starts])[:T - 1]
            px = pd.DataFrame(100 * np.vstack([np.ones(len(R.columns)), np.cumprod(1 + rr, axis=0)]), index=dates, columns=R.columns)
            for pk, (_, mix) in LONG_PORTFOLIOS.items():
                res = {k: run_plan(px, mix, 0, T - 1, s, m) for k, _, s, m in plans}
                for k, *_ in plans:
                    rows.append({"scenario": sk, "portfolio": pk, "path": path, "plan": k, **res[k],
                                 "vs_lump": res[k]["end"] / res["lump"]["end"] - 1})
        print("done bootstrap", sk, flush=True)
    return rows


def main():
    pm, _ = prices()
    state = market_state()
    rows = rolling(pm, PORTFOLIOS, state, "recent")
    lp = long_prices()
    lstate = pd.DataFrame({"dd": lp.N / lp.N.cummax() - 1, "r12": lp.N / lp.N.shift(12) - 1})
    rows += rolling(lp, LONG_PORTFOLIOS, lstate, "long")
    df = pd.DataFrame(rows)
    boot = pd.DataFrame(bootstrap(lp))
    CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CSV, index=False)
    boot.to_csv(BOOT_CSV, index=False)
    return df, boot, lp


pct = lambda x, d=0: f"{x * 100:.{d}f}%".replace("-", "−")
lakh = lambda x: f"₹{x / 1e5:.1f} L"
sgnp = lambda x: ("+" if x >= 0 else "") + pct(x, 1)
BUCKETS = [("near", "Nifty 500 within 5% of its high", lambda s: s.dd >= -0.05),
           ("mid", "Nifty 500 5–20% below its high", lambda s: (s.dd < -0.05) & (s.dd > -0.20)),
           ("fall", "Nifty 500 20% or more below its high", lambda s: s.dd <= -0.20),
           ("rally", "After a 30%+ rise in Nifty 500 over 12 months", lambda s: s.r12 >= 0.30)]


def summarise(df: pd.DataFrame) -> dict:
    out = {}
    for (src, pk, h), g in df.groupby(["source", "portfolio", "horizon"]):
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
        yrs = np.array([int(str(d)[:4]) for d in vs.index])
        years = sorted(set(yrs.tolist()))
        by_year = {k: [float((vs[k].to_numpy()[yrs == y] > 0).mean()) for y in years] for k, *_ in PLANS if k != "lump"}
        eras = []
        for name, y0, y1 in ERAS:
            m = (yrs >= y0) & (yrs <= y1)
            if m.sum():
                eras.append({"name": name, "n": int(m.sum()),
                             "plans": {k: {"win": float((vs[k].to_numpy()[m] > 0).mean()), "med": float(np.median(vs[k].to_numpy()[m]))}
                                       for k, *_ in PLANS if k != "lump"}})
        # only windows that don't overlap: starts H months apart, for every possible first month
        H = 12 * h
        nonover = {}
        for k, *_ in PLANS:
            if k == "lump":
                continue
            v = vs[k].to_numpy()
            ph = [float((v[o::H] > 0).mean()) for o in range(min(H, len(v)))]
            nonover[k] = {"win": float(np.mean(ph)), "windows": int(np.mean([len(v[o::H]) for o in range(min(H, len(v)))]))}
        rally = st.r12 >= 0.30
        out[f"{src}|{pk}|{h}"] = {"n": len(vs), "rallyYears": sorted({str(d)[:4] for d in st.index[rally]}),
                                  "winYears": [str(y) for y, x in zip(years, by_year["s36"]) if x >= 0.5],
                                  "plans": plans, "buckets": buckets, "years": [str(y) for y in years], "byYear": by_year,
                                  "eras": eras, "nonover": nonover,
                                  "series": {"starts": [str(d) for d in vs.index], "dd": [round(float(x), 4) for x in st.dd],
                                             **{k: [round(float(x), 4) for x in vs[k]] for k, *_ in PLANS if k != "lump"}}}
    return out


def summarise_boot(B: pd.DataFrame) -> dict:
    out = {}
    for (sk, pk), g in B.groupby(["scenario", "portfolio"]):
        end = g.pivot(index="path", columns="plan", values="end")
        vs = g.pivot(index="path", columns="plan", values="vs_lump")
        worst = g.pivot(index="path", columns="plan", values="worst")
        out[f"{sk}|{pk}"] = {k: {"win": float((vs[k] > 0).mean()) if k != "lump" else None,
                                 "med": float(vs[k].median()) if k != "lump" else None,
                                 "end_med": float(end[k].median()), "end_p10": float(end[k].quantile(0.1)),
                                 "loss": float((end[k] < TOTAL).mean()), "worst_med": float(worst[k].median())}
                             for k in ("lump", "s12", "s36")}
    return out


def verdict(S: dict, BS: dict) -> list[str]:
    L, N = S["recent|lead|7"], S["recent|n500|7"]
    PL, NL = S["long|proxy|7"], S["long|n500|7"]
    l36, n36 = L["plans"]["s36"], N["plans"]["s36"]
    era = lambda X, nm: next(e for e in X["eras"] if e["name"] == nm)["plans"]["s36"]
    b = lambda sk, pk, k="s36": BS[f"{sk}|{pk}"][k]
    nr = next(x for x in NL["buckets"] if x["key"] == "rally")["plans"]["s36"]
    pr = next(x for x in PL["buckets"] if x["key"] == "rally")["plans"]["s36"]
    return [
        f"<b>Across every era the data reach, spreading over 3 years usually ended with less.</b> Sold 7 years after the start: from every start month since 1995 ({NL['n']} of them), Nifty 500 spread over 36 months beat investing at once {pct(NL['plans']['s36']['win'])} of the time (median {pct(NL['plans']['s36']['med'])}), a lead-like mix of Nifty 500, gold and the S&amp;P 500 {pct(PL['plans']['s36']['win'])} (median {pct(PL['plans']['s36']['med'])}). The real lead mix since 2006: {pct(l36['win'])} (median {pct(l36['med'])}).",
        f"<b>It is not one lucky era.</b> By start period (Nifty 500 / lead-like mix): 1995–99 {pct(era(NL, '1995–99')['win'])} / {pct(era(PL, '1995–99')['win'])}, 2000–04 {pct(era(NL, '2000–04')['win'])} / {pct(era(PL, '2000–04')['win'])}, 2005–09 {pct(era(NL, '2005–09')['win'])} / {pct(era(PL, '2005–09')['win'])}, 2010–14 {pct(era(NL, '2010–14')['win'])} / {pct(era(PL, '2010–14')['win'])}, 2015–19 {pct(era(NL, '2015–19')['win'])} / {pct(era(PL, '2015–19')['win'])}. The best era for spreading, 1995–99 (into the 1996–98 slump and the 2000–01 crash), was close to a coin flip, not a win. Counting only windows that don't overlap: {pct(NL['nonover']['s36']['win'])} for Nifty 500, {pct(PL['nonover']['s36']['win'])} for the mix.",
        f"<b>Simulated histories agree</b> ({PATHS:,} seven-year histories per case, stitched from random 2-year stretches of 1995–2026, so crashes land at random times). Spreading over 36 months won: all years {pct(b('all', 'n500')['win'])} for Nifty 500 / {pct(b('all', 'proxy')['win'])} for the mix; only the flat 1995–2005 decade {pct(b('lost', 'n500')['win'])} / {pct(b('lost', 'proxy')['win'])}; with equity 3% a year lower {pct(b('haircut', 'n500')['win'])} / {pct(b('haircut', 'proxy')['win'])}; only 2006–2026 {pct(b('recent', 'n500')['win'])} / {pct(b('recent', 'proxy')['win'])}. Even in the worst-case worlds it is about a coin flip for a single equity fund and below that for the mix.",
        f"<b>Why:</b> over 36 months the money is on average only half invested, earning a liquid fund's rate instead of equity's. Unless equity returns less than cash over those years, which a crash during the spreading years does, waiting means buying higher. Spreading 12 months costs less and wins more often (since 1995: {pct(NL['plans']['s12']['win'])} for Nifty 500, {pct(PL['plans']['s12']['win'])} for the mix).",
        f"<b>What spreading does buy: protection in the bad cases.</b> In the flat-decade simulations Nifty 500 ended below the money put in {pct(b('lost', 'n500')['loss'])} of the time when spread vs {pct(b('lost', 'n500', 'lump')['loss'])} at once, and the worst 10% of outcomes ended at {lakh(b('lost', 'n500')['end_p10'])} or less vs {lakh(b('lost', 'n500', 'lump')['end_p10'])}. The deepest loss on money put in, since 2006: lead mix {pct(l36['worst_min'])} spread vs {pct(L['plans']['lump']['worst_min'])} at once; Nifty 500 {pct(n36['worst_min'])} vs {pct(N['plans']['lump']['worst_min'])}. For the mix the bad cases are already mild (it ended below the money put in {pct(b('lost', 'proxy', 'lump')['loss'])} of the time even in the flat decade, at once).",
        f"<b>After a big rally</b> (Nifty 500 up 30%+ in 12 months), since 1995: spreading Nifty 500 won {pct(nr['win'])} (median {sgnp(nr['med'])}), the mix {pct(pr['win'])} (median {sgnp(pr['med'])}). Overlapping starts from a few rallies, so weak evidence.",
        "<b>So:</b> with a diversified mix, invest at once (or spread over a few months if a fall right after would make you sell). With a single Indian equity fund the odds are still against spreading, but it buys real protection; half now and half over 12–36 months is a reasonable middle.",
    ]


METHOD = [
    f"₹{TOTAL / 1e5:.0f} lakh each time; everything sold after 5, 7 or 10 years from the start. Start months overlap, so neighbouring months share most of their history; the era table and the non-overlapping count show how much independent evidence there is.",
    "Recent views (from July 2006): the real indices, the lead mix, and the HDFC Liquid Fund's NAV for waiting money.",
    "Long views (from January 1995): Nifty 500 total return index from niftyindices.com (back to its 1995 start); gold (monthly average price in dollars, datahub.io) and the S&amp;P 500 total return (Yahoo) converted at the monthly-average USD/INR (FRED) before April 2005, then the same series as the rest of the site; waiting money earns India's call-money rate (FRED/OECD) plus 0.45% a year before April 2006 (the liquid fund earned 7.0% vs 6.5% for the call rate in 2007–2026). There is no Midcap 150 or Nifty 100 data before 2005, so the lead-like mix uses Nifty 500 for its Indian half.",
    f"Simulated histories: monthly returns of all four assets for the same months, in random {BLOCK}-month blocks (so a crash and its rebound stay together and the assets move together as they did), {PATHS:,} paths of {BOOT_YEARS} years per scenario, the same plans and tax. The flat-decade scenario draws only from 1995–2005, when Nifty 500 went nowhere for long stretches; the lower-return one takes 3% a year off equity and gold.",
    "Spread plans buy the same amount at each month-end (the first instalment in the start month). Waiting money sits in a liquid fund (HDFC Liquid Fund NAV) and is moved across each month; its gain is taxed at the 30% slab rate.",
    "Each plan uses the portfolio engine (portfolio_sim/flows.py): month-end prices after fund costs, FIFO tax lots, current Indian tax rules, the mix rebalanced to target when a holding is 5+ points off in December. Money at the end = value after selling and paying tax, plus the liquid fund's interest after tax, minus any tax bills paid along the way.",
    "\"Worst point vs money put in\" = the lowest the portfolio's value was against the total invested by that month (a paper loss on your own money).",
    "Market state at the start uses Nifty 500's month-end level against its highest level so far in the data, and its return over the previous 12 months.",
]


VIEWS = [("recent|lead", "Lead mix (2006–)"), ("recent|n500", "Nifty 500 (2006–)"), ("recent|mid", "Midcap 150 (2006–)"),
         ("long|proxy", "Lead-like mix (1995–)"), ("long|n500", "Nifty 500 (1995–)")]


if __name__ == "__main__":
    df, boot, lp = main()
    S, BS = summarise(df), summarise_boot(boot)
    names = {f"recent|{k}": v[0] for k, v in PORTFOLIOS.items()} | {f"long|{k}": v[0] for k, v in LONG_PORTFOLIOS.items()}
    payload = {"title": "Lump sum vs spreading over 3 years", "total": TOTAL, "horizons": list(HORIZONS),
               "views": VIEWS, "names": names, "plans": [[k, n] for k, n, *_ in PLANS],
               "summary": S, "boot": BS, "bootScenarios": {k: v[0] for k, v in BOOT.items()},
               "bootPortfolios": {k: v[0] for k, v in LONG_PORTFOLIOS.items()}, "paths": PATHS, "block": BLOCK,
               "bootYears": BOOT_YEARS, "verdict": verdict(S, BS), "method": METHOD}
    render(Path(__file__).parent / "stagger_template.html", payload, OUT)
    for v in payload["verdict"]:
        print("-", v)
