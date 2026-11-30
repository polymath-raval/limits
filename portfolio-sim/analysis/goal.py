"""Analysis 3: chance of reaching a goal, from resampled history (block bootstrap).

Each simulated future stitches together random 12-month stretches of real Apr 2005 – Nov 2026 monthly returns
(all assets taken from the same months, so correlations and crashes stay realistic; stretches wrap around the end
of the data). Every path is run through portfolio_sim/flows.py: ₹25,000 at the end of each month, ±5 band checked
each December, real Indian tax rules, after index-fund costs, sold at the end.

Scenarios:
  history       returns as they were in 2005–2026
  conservative  every asset's return cut by 3% a year (weaker markets, slower rupee fall, smaller mid-cap edge)

Outputs: chance of reaching the target, the range of after-tax outcomes, and the monthly SIP needed for an 80%
chance (final value scales almost in proportion to the SIP, so the needed SIP is estimated by scaling).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/goal.py [--paths 3000]
Writes reports/goal/report.html and reports/analysis/goal_*.csv.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.flows import FlowConfig, simulate_flows

sys.path.insert(0, str(Path(__file__).parent))
from sip import CLASS, monthly_prices  # noqa: E402

SIP, YEARS, TARGET, BLOCK = 25_000.0, 15, 15_000_000.0, 12
HAIRCUT = 0.03
MIXES = {
    "main": ("Chosen (B): LargeMidcap 250 45 / Gold 25 / S&P 30", {"LM": 45, "G": 25, "U": 30}),
    "growth": ("Growth (A): Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20", {"L": 25, "M": 35, "G": 20, "U": 20}),
    "balanced": ("Balanced: Nifty 100 25 / Mid 20 / Small 15 / Gold 20 / S&P 20", {"L": 25, "M": 20, "S": 15, "G": 20, "U": 20}),
    "preserve": ("Capital preserver: Nifty 100 35 / Mid 10 / Gold 35 / S&P 20", {"L": 35, "M": 10, "G": 35, "U": 20}),
    "aggressive": ("Aggressive: Nifty 100 15 / Mid 35 / Small 25 / Gold 10 / S&P 15", {"L": 15, "M": 35, "S": 25, "G": 10, "U": 15}),
    "n500": ("Nifty 500 index fund only", {"N": 100}),
}
SCENARIOS = {"history": ("Returns as in 2005–2026", 0.0), "conservative": ("3% a year lower returns", HAIRCUT)}
HORIZONS = (10, 15, 20)              # main mix only, for the horizon table
PCTS = (5, 10, 25, 50, 75, 90, 95)


def block_rows(rng, n_months, total):
    starts = rng.integers(0, n_months, size=total // BLOCK + 1)
    return np.concatenate([(s + np.arange(BLOCK)) % n_months for s in starts])[:total]


def run_paths(R: pd.DataFrame, mix: dict, years: int, paths: int, haircut: float, seed: int):
    cols = list(mix)
    w = tuple(np.array([mix[c] for c in cols], float) / 100)
    cfg = FlowConfig(weights=w, classes=tuple(CLASS[c] for c in cols), sip=SIP,
                     band=0.05 if len(cols) > 1 else None, check="yearly")
    months = years * 12
    idx = pd.date_range("2027-01-31", periods=months + 1, freq="ME")
    rets = R[cols].to_numpy() * 1.0
    gross = (1 + rets) * np.exp(-haircut / 12)
    rng = np.random.default_rng(seed)                     # same seed per scenario -> same draws across mixes
    finals, xirrs, dds, values = [], [], [], []
    for _ in range(paths):
        rows = block_rows(rng, len(rets), months)
        path = np.vstack([np.full(len(cols), 100.0), 100 * np.cumprod(gross[rows], axis=0)])
        r = simulate_flows(pd.DataFrame(path, index=idx, columns=cols), cfg)
        finals.append(r.final_after_tax); xirrs.append(r.xirr); dds.append(r.max_drawdown)
        values.append(r.values.to_numpy())
    return np.array(finals), np.array(xirrs), np.array(dds), np.array(values), months * SIP


def summarise(finals, xirrs, dds, invested):
    p20 = np.percentile(finals, 20)
    return {"invested": invested, "p_target": float((finals >= TARGET).mean()),
            "p_below_invested": float((finals < invested).mean()),
            "p_double": float((finals >= 2 * invested).mean()),
            **{f"final_p{q}": float(np.percentile(finals, q)) for q in PCTS},
            **{f"xirr_p{q}": float(np.nanpercentile(xirrs, q)) for q in PCTS},
            "dd_median": float(np.median(dds)), "dd_p10": float(np.percentile(dds, 10)),
            "sip_for_80": float(SIP * TARGET / p20) if p20 > 0 else None}


def main(paths: int):
    pm = monthly_prices()
    R = pm.pct_change().dropna()
    rows, fan, curves = [], {}, {}
    sip_grid = np.arange(10_000, 75_001, 2_500)
    for sk, (sname, hc) in SCENARIOS.items():
        for mk, (mname, mix) in MIXES.items():
            f, x, d, v, inv = run_paths(R, mix, YEARS, paths, hc, seed=7)
            s = summarise(f, x, d, inv)
            rows.append({"scenario": sk, "mix": mk, "years": YEARS, **s})
            curves[f"{sk}:{mk}"] = [float((f * (g / SIP) >= TARGET).mean()) for g in sip_grid]
            if mk in ("main", "n500"):
                fan[f"{sk}:{mk}"] = {str(q): [round(float(z), 0) for z in np.percentile(v, q, axis=0)] for q in (10, 25, 50, 75, 90)}
            print(f"{sk:12s} {mk:10s} P(≥₹1.5Cr) {s['p_target']:.0%}  median ₹{s['final_p50']/1e7:.2f}Cr  "
                  f"p10 ₹{s['final_p10']/1e7:.2f}Cr  XIRR median {s['xirr_p50']:.1%}  P(<invested) {s['p_below_invested']:.1%}  "
                  f"SIP for 80% ₹{s['sip_for_80']:,.0f}", flush=True)
    horizon = []
    for sk, (_, hc) in SCENARIOS.items():
        for yrs in HORIZONS:
            if yrs == YEARS:
                continue
            f, x, d, v, inv = run_paths(R, MIXES["main"][1], yrs, paths, hc, seed=11)
            horizon.append({"scenario": sk, "years": yrs, **summarise(f, x, d, inv)})
    horizon += [{"scenario": r["scenario"], **{k: v for k, v in r.items() if k not in ("scenario", "mix")}}
                for r in rows if r["mix"] == "main"]
    H = pd.DataFrame(horizon).sort_values(["scenario", "years"])
    T = pd.DataFrame(rows)
    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    T.to_csv(out / "goal_mixes.csv", index=False)
    H.to_csv(out / "goal_horizons.csv", index=False)
    pd.set_option("display.width", 220)
    print(H[["scenario", "years", "invested", "p_target", "final_p10", "final_p50", "final_p90", "xirr_p50", "p_below_invested"]].round(3).to_string(index=False))

    payload = {"sip": SIP, "years": YEARS, "target": TARGET, "paths": paths, "block": BLOCK, "haircut": HAIRCUT,
               "data_start": str(pm.index[0].date()), "data_end": str(pm.index[-1].date()),
               "mixes": {k: v[0] for k, v in MIXES.items()}, "scenarios": {k: v[0] for k, v in SCENARIOS.items()},
               "rows": json.loads(T.to_json(orient="records")), "horizons": json.loads(H.to_json(orient="records")),
               "sip_grid": sip_grid.tolist(), "curves": curves, "fan": fan,
               "fan_invested": [float(SIP * k) for k in range(YEARS * 12 + 1)]}
    tpl = (Path(__file__).parent / "goal_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/goal/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=3000)
    main(ap.parse_args().paths)
