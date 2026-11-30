"""Return probabilities for a lump sum: the chance of earning at least X% a year after tax, by mix and horizon.

₹10 lakh invested once, ±5 band checked each December (Nifty 500 alone: never sold), real Indian tax (FIFO lots,
20% / 12.5%, ₹1.25 lakh exemption, slab rate for short-term gold and S&P 500), index-fund costs, sold at the end.

Two views:
  simulated  3,000 futures per mix and horizon, block bootstrap of 12-month stretches of Apr 2005 – Nov 2026 monthly
             returns (all assets from the same months); "conservative" cuts every return by 3% a year
  history    every actual monthly start date in 2005–2026 (overlapping windows; fewer for long horizons)

Run from portfolio-sim/:  PYTHONPATH=. python analysis/lumpsum_odds.py [--paths 3000]
Writes reports/lumpsum/report.html and reports/analysis/lumpsum_*.csv.
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.flows import FlowConfig, simulate_flows

sys.path.insert(0, str(Path(__file__).parent))
from goal import BLOCK, HAIRCUT, MIXES, SCENARIOS, block_rows  # noqa: E402
from sip import CLASS, monthly_prices  # noqa: E402

LUMP = 1_000_000.0
HORIZONS = (3, 5, 7, 10, 15)
THRESHOLDS = (0.0, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20)
PCTS = (5, 10, 25, 50, 75, 90, 95)


def cfg_for(mix: dict) -> tuple[list, FlowConfig]:
    cols = list(mix)
    w = tuple(np.array([mix[c] for c in cols], float) / 100)
    return cols, FlowConfig(weights=w, classes=tuple(CLASS[c] for c in cols), initial=LUMP, sip=0.0,
                            band=0.05 if len(cols) > 1 else None, check="yearly")


def cagr(r, years):
    return (r.final_after_tax / LUMP) ** (1 / years) - 1


def sim_job(args):
    R, mk, years, paths, haircut, seed = args
    cols, cfg = cfg_for(MIXES[mk][1])
    months = years * 12
    idx = pd.date_range("2027-01-31", periods=months + 1, freq="ME")
    gross = (1 + R[cols].to_numpy()) * np.exp(-haircut / 12)
    rng = np.random.default_rng(seed)                     # same seed per horizon -> same futures for every mix
    out, dds = [], []
    for _ in range(paths):
        rows = block_rows(rng, len(gross), months)
        path = np.vstack([np.full(len(cols), 100.0), 100 * np.cumprod(gross[rows], axis=0)])
        r = simulate_flows(pd.DataFrame(path, index=idx, columns=cols), cfg)
        out.append(cagr(r, years)); dds.append(r.max_drawdown)
    return np.array(out), np.array(dds)


def hist_job(args):
    pm, mk, years = args
    cols, cfg = cfg_for(MIXES[mk][1])
    res = []
    for s0 in pm.index:
        e = s0 + pd.DateOffset(years=years)
        if e > pm.index[-1] + pd.Timedelta(days=3):
            break
        sub = pm.loc[s0:e, cols]
        r = simulate_flows(sub, cfg)
        yrs = (sub.index[-1] - sub.index[0]).days / 365.25
        res.append(cagr(r, yrs))
    return np.array(res)


def summarise(c, dds=None):
    d = {"n": int(len(c)), **{f"p_ge_{int(round(t * 100))}": float((c >= t).mean()) for t in THRESHOLDS},
         **{f"cagr_p{q}": float(np.percentile(c, q)) for q in PCTS},
         "cagr_min": float(c.min()), "cagr_max": float(c.max())}
    if dds is not None:
        d["dd_median"] = float(np.median(dds)); d["dd_p10"] = float(np.percentile(dds, 10))
    return d


def main(paths: int):
    pm = monthly_prices()
    R = pm.pct_change().dropna()
    sim_keys = [(sk, mk, y) for sk in SCENARIOS for mk in MIXES for y in HORIZONS]
    hist_keys = [(mk, y) for mk in MIXES for y in HORIZONS]
    with Pool(4) as pool:
        sims = pool.map(sim_job, [(R, mk, y, paths, SCENARIOS[sk][1], 100 + y) for sk, mk, y in sim_keys])
        hists = pool.map(hist_job, [(pm, mk, y) for mk, y in hist_keys])
    rows, dist = [], {}
    bins = np.arange(-0.10, 0.40001, 0.01)
    for (sk, mk, y), (c, dd) in zip(sim_keys, sims):
        rows.append({"view": sk, "mix": mk, "years": y, **summarise(c, dd)})
        h, _ = np.histogram(np.clip(c, bins[0], bins[-1] - 1e-9), bins=bins)
        dist[f"{sk}:{mk}:{y}"] = (h / len(c)).round(4).tolist()
    for (mk, y), c in zip(hist_keys, hists):
        rows.append({"view": "actual", "mix": mk, "years": y, **summarise(c)})
    T = pd.DataFrame(rows)
    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "lumpsum_odds.csv", index=False)
    pd.set_option("display.width", 250)
    show = ["view", "mix", "years", "n"] + [f"p_ge_{int(round(t * 100))}" for t in THRESHOLDS] + ["cagr_p10", "cagr_p50", "cagr_p90"]
    print(T[T.mix.isin(["main", "n500"])][show].round(3).to_string(index=False))

    payload = {"lump": LUMP, "paths": paths, "block": BLOCK, "haircut": HAIRCUT,
               "data_start": str(pm.index[0].date()), "data_end": str(pm.index[-1].date()),
               "mixes": {k: v[0] for k, v in MIXES.items()},
               "views": {"history": "Simulated: returns as in 2005–2026", "conservative": "Simulated: 3% a year lower",
                         "actual": "Actual 2005–2026 windows"},
               "horizons": list(HORIZONS), "thresholds": list(THRESHOLDS),
               "rows": json.loads(T.to_json(orient="records")), "bins": [round(b, 2) for b in bins[:-1]], "dist": dist}
    tpl = (Path(__file__).parent / "lumpsum_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/lumpsum/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=3000)
    main(ap.parse_args().paths)
