"""Experiment: the calmest mixes that still earn 12% or 14% a year after tax.

Holdings: Nifty 100, Midcap 150, gold, S&P 500 (the lead mix's four), plus three debt-like funds: liquid fund,
arbitrage fund and the 10-year G-Sec. ₹10 lakh lump sum, ±5-point band checked each December, full Indian tax
(FIFO lots, liquid and G-Sec at the 30% slab, arbitrage as equity), Jul 2006 – Nov 2026.

A mix "reaches" a target if its after-tax return (XIRR) reaches it in at least 3 of every 4 seven-year windows (every
month-end start). Among the mixes that reach it, the pick is the one with the smallest worst fall (Jul 2006 – Nov 2026,
month-end values), with volatility as the tie-break.

Search:
  1. every mix of the 7 holdings in 10-point steps (8,008 mixes), all through the exact engine;
  2. from the best 10-point mixes for each target, a local search in 5-point steps (move 5 points from one holding to
     another while it helps);
  3. a hold-out check: pick using only windows that end by Dec 2016 and the worst fall up to Dec 2016, then see what
     the pick did from Jan 2017 to Nov 2026.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/target.py   (about 10 minutes on 4 cores)
Writes reports/experiments/target/report.html and reports/analysis/experiment_target_grid.csv.
"""
from __future__ import annotations

import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from experiments import CRASHES  # noqa: E402

from portfolio_sim.study import NAMES, monthly_prices, records, render, run_mix, windows  # noqa: E402

ASSETS = ["L", "M", "G", "U", "AR", "GS", "LQ"]
LEAD = {"L": 25, "M": 25, "G": 25, "U": 25}
TARGETS = (0.12, 0.14)
FRONTIER = [round(x, 3) for x in np.arange(0.09, 0.1651, 0.005)]
HIT = 0.75                                   # share of 7-year windows that must reach the target
HITS = (0.5, 0.75, 0.9)                      # shown as a sensitivity check
YEARS = 7
SPLIT = "2016-12-31"                         # hold-out: choose on data up to here, test after
START = "2006-07-01"
OUT = Path("reports/experiments/target/report.html")
GRID_CSV = Path("reports/analysis/experiment_target_grid.csv")
TEMPLATE = Path(__file__).parent / "target_template.html"
CACHE = Path("reports/analysis/experiment_target.json")
SHORT = {"L": "Nifty 100", "M": "Midcap 150", "G": "Gold", "U": "S&P 500", "AR": "Arbitrage", "GS": "G-Sec 10y",
         "LQ": "Liquid", "N": "Nifty 500"}

PM: pd.DataFrame | None = None
WIN: list | None = None


def _init(k: float = 0.0):
    """Prices for the search; k > 0 takes that part of the rupee's fall out of the S&P 500 and gold."""
    global PM, WIN
    PM = monthly_prices(tuple(ASSETS) + ("N", "FX")).loc[START:]
    adj = (PM["FX"] / PM["FX"].iloc[0]) ** -k
    for c in ("U", "G"):
        PM[c] = PM[c] * adj
    PM = PM.drop(columns="FX")
    WIN = list(windows(PM.index, YEARS))


def _grid(step: int) -> list[tuple]:
    n = 100 // step
    out = []
    for c in itertools.combinations(range(n + len(ASSETS) - 1), len(ASSETS) - 1):   # stars and bars
        parts, prev = [], -1
        for x in c + (n + len(ASSETS) - 1,):
            parts.append((x - prev - 1) * step); prev = x
        out.append(tuple(parts))
    return out


def _mix(w: tuple) -> dict:
    return {a: v for a, v in zip(ASSETS, w) if v > 0}


def evaluate(w: tuple) -> dict:
    """Full-period risk and every 7-year window's after-tax return for one mix (weights in ASSETS order)."""
    m = _mix(w)
    r = run_mix(PM, m)
    nav = r.nav
    split = PM.index <= SPLIT
    dd = nav / nav.cummax() - 1
    roll = np.array([run_mix(PM, m, s, e).xirr for s, e in WIN])
    return {"w": w, "xirr": r.xirr, "dd": float(dd.min()), "dd_in": float(dd[split].min()),
            "vol": float(nav.pct_change().std() * np.sqrt(12)), "worst12": float(nav.pct_change(12).min()),
            "roll": roll}


def _pool_eval(ws: list, k: float = 0.0) -> list[dict]:
    with Pool(4, initializer=_init, initargs=(k,)) as p:
        return p.map(evaluate, ws, chunksize=32)


def hit_share(roll: np.ndarray, t: float, mask=None) -> float:
    v = roll if mask is None else roll[mask]
    return float((v >= t - 1e-9).mean())


def pick(res: list[dict], t: float, hit=HIT, dd_key="dd", mask=None) -> dict | None:
    ok = [r for r in res if hit_share(r["roll"], t, mask) >= hit]
    return min(ok, key=lambda r: (-round(r[dd_key], 3), r["vol"])) if ok else None


def neighbours(w: tuple, step=5) -> list[tuple]:
    out = []
    for i, j in itertools.permutations(range(len(w)), 2):
        if w[i] >= step:
            v = list(w); v[i] -= step; v[j] += step
            out.append(tuple(v))
    return out


def refine(start: list[dict], t: float, cache: dict, mask=None, dd_key="dd") -> dict:
    """Greedy local search in 5-point steps from several starting mixes; returns the best mix found."""
    best = pick(start, t, mask=mask, dd_key=dd_key)
    frontier = [r["w"] for r in sorted([r for r in start if hit_share(r["roll"], t, mask) >= HIT],
                                         key=lambda r: (-r[dd_key], r["vol"]))[:8]]
    seen = set()
    while frontier:
        todo = list({n for w in frontier for n in neighbours(w)} - set(cache))
        for r in _pool_eval(todo):
            cache[r["w"]] = r
        cand = [cache[n] for w in frontier for n in neighbours(w)]
        new = pick(cand + [best], t, mask=mask, dd_key=dd_key)
        seen.update(frontier)
        if new is best or new["w"] in seen:
            break
        best = new
        # keep exploring from the few best improving mixes
        ok = sorted([c for c in cand if hit_share(c["roll"], t, mask) >= HIT and c["w"] not in seen],
                    key=lambda r: (-r[dd_key], r["vol"]))
        frontier = [c["w"] for c in ok[:4]]
    return best


# ---------------------------------------------------------------- details for the chosen mixes
def detail(pm: pd.DataFrame, m: dict, key: str, name: str) -> dict:
    r = run_mix(pm, m, band=0.05 if len(m) > 1 else None)
    nav = r.nav
    dd = nav / nav.cummax() - 1
    yrs = {}
    for y in range(pm.index[0].year, pm.index[-1].year + 1):
        s = nav[nav.index.year < y]
        e = nav[nav.index.year == y]
        if len(s) and len(e):
            yrs[str(y)] = float(e.iloc[-1] / s.iloc[-1] - 1)
    rolls = {}
    for y in (3, 5, 7, 10):
        rolls[str(y)] = [round(run_mix(pm, m, s, e).xirr, 5) for s, e in windows(pm.index, y)]
    # recovery: longest stretch below a previous high, in months
    peak, start, under = nav.iloc[0], 0, 0
    for i, v in enumerate(nav.to_numpy()):
        if v >= peak:
            under = max(under, i - start); peak, start = v, i
    under = max(under, len(nav) - 1 - start)
    crash = []
    for cname, a, b in CRASHES:
        ia = np.where(pm.index.strftime("%Y-%m") == a)[0]; ib = np.where(pm.index.strftime("%Y-%m") == b)[0]
        if len(ia) and len(ib):
            crash.append(float(nav.iloc[ib[0]] / nav.iloc[max(0, ia[0] - 1)] - 1))
    debt = sum(v for k, v in m.items() if k in ("AR", "GS", "LQ"))
    return {"key": key, "name": name, "mix": m, "debt": debt, "xirr": r.xirr, "final": r.final_after_tax,
            "tax": r.total_tax, "dd": float(dd.min()), "vol": float(nav.pct_change().std() * np.sqrt(12)),
            "worst12": float(nav.pct_change(12).min()), "underwater": under, "trades": r.trades,
            "neg_years": sum(1 for v in yrs.values() if v < 0), "years": yrs, "crash": crash,
            "values": [round(float(x)) for x in r.values], "ddpath": [round(float(x), 4) for x in dd], "roll": rolls}


def label(m: dict) -> str:
    return " / ".join(f"{SHORT[k]} {v}" for k, v in sorted(m.items(), key=lambda kv: -kv[1]))


STRESS = [("actual", "As it happened", 0.0, 0.0), ("half", "Rupee falling half as fast", 0.5, 0.0),
          ("flat", "Rupee flat against the dollar", 1.0, 0.0), ("lower", "S&P 500 and gold 2% a year lower", 0.0, 0.02)]


def stress(p: dict) -> list[dict]:
    """The picks and references with the history changed: part (k) of the rupee's fall taken out of the S&P 500 and
    gold, or both growing `cut` a year slower."""
    base = monthly_prices(tuple(ASSETS) + ("N", "FX")).loc[START:]
    out = []
    for key, name, k, cut in STRESS:
        pm = base.copy()
        t = (pm.index - pm.index[0]).days.to_numpy() / 365.25
        adj = (pm["FX"] / pm["FX"].iloc[0]) ** -k * np.exp(-cut * t)
        for c in ("U", "G"):
            pm[c] = pm[c] * adj
        row = {"key": key, "name": name, "res": {}}
        for d in p["detail"]:
            m = d["mix"]
            r = run_mix(pm, m, band=0.05 if len(m) > 1 else None)
            r7 = np.array([run_mix(pm, m, a, b).xirr for a, b in windows(pm.index, YEARS)])
            row["res"][d["key"]] = {"xirr": r.xirr, "dd": float((r.nav / r.nav.cummax() - 1).min()),
                                    "median": float(np.median(r7)), **{f"hit{int(x * 100)}": hit_share(r7, x) for x in TARGETS}}
        out.append(row)
        print("stress", key, {k2: (round(v["median"], 4), round(v["dd"], 3)) for k2, v in row["res"].items()})
    fx = base["FX"]
    p["fx_cagr"] = float((fx.iloc[-1] / fx.iloc[0]) ** (1 / ((fx.index[-1] - fx.index[0]).days / 365.25)) - 1)
    return out


ROBUST_K = 0.5


def robust(p: dict):
    """Sturdier picks: on the 10-point grid, mixes that reach the target in 3 of 4 windows both as it happened and with
    the rupee falling half as fast; the pick has the smallest worst fall of the two histories."""
    g = pd.read_csv(GRID_CSV)
    g["w"] = [tuple(int(round(x)) for x in r) for r in g[ASSETS].to_numpy()]
    act = g.set_index("w")
    res = _pool_eval(_grid(10), ROBUST_K)
    out, det = [], []
    for t in TARGETS:
        ok = []
        for r in res:
            a = act.loc[[r["w"]]].iloc[0]
            if a[f"hit_{int(t * 100)}"] >= HIT and hit_share(r["roll"], t) >= HIT:
                ok.append((min(a["max_dd"], r["dd"]), a, r))
        ok.sort(key=lambda x: (-round(x[0], 3), x[1]["vol"]))
        best = ok[0] if ok else None
        print("robust", t, label(_mix(best[2]["w"])) if best else None, best and round(best[0], 3), len(ok))
        if best:
            m = _mix(best[2]["w"])
            out.append({"target": t, "mix": m, "n_ok": len(ok), "dd_actual": float(best[1]["max_dd"]),
                        "dd_stress": best[2]["dd"], "median_stress": float(np.median(best[2]["roll"])),
                        "hit_stress": hit_share(best[2]["roll"], t)})
    return out


def finish(p: dict):
    """Add the words (verdict, method) and the grid weights for the chart, then write the report."""
    if "robust" not in p:
        p["robust"] = robust(p)
        _init()
        for o in p["robust"]:
            k = f"r{int(o['target'] * 100)}"
            d = detail(PM, o["mix"], k, f"{int(o['target'] * 100)}% sturdy")
            d["label"] = label(d["mix"])
            r7 = np.array(d["roll"]["7"])
            d["hit"] = {str(t): hit_share(r7, t) for t in TARGETS}
            d["r7_median"], d["r7_worst"], d["r7_p10"] = float(np.median(r7)), float(r7.min()), float(np.percentile(r7, 10))
            p["detail"].insert(len([x for x in p["detail"] if x["key"][0] in "tr"]), d)
        p.pop("stress", None)
    if "stress" not in p:
        p["stress"] = stress(p)
        CACHE.write_text(json.dumps(p, default=float))
    p["grid_assets"] = ASSETS
    p["cloud_w"] = [[v // 10 * 10 for v in w] for w in _grid(10)]
    p["verdict"] = verdict(p)
    p["method"] = METHOD
    render(TEMPLATE, p, OUT)


def verdict(p: dict) -> list[str]:
    D = {d["key"]: d for d in p["detail"]}
    S = {r["key"]: r["res"] for r in p["stress"]}
    H = {h["target"]: h for h in p["hold"]}
    pc = lambda x, n=1: f"{x * 100:.{n}f}%".replace("-", "−")
    t12, t14, r12, r14, lead = D["t12"], D["t14"], D["r12"], D["r14"], D["lead"]
    return [
        f"<b>12%, calmest:</b> {t12['label']}. Worst fall {pc(t12['dd'], 0)} against {pc(lead['dd'], 0)} for the lead "
        f"mix; it reached 12% in {pc(t12['hit']['0.12'], 0)} of 7-year windows (median {pc(t12['r7_median'])}, worst "
        f"{pc(t12['r7_worst'])}), volatility {pc(t12['vol'])}. Only {t12['mix'].get('M', 0)}% is in Indian shares.",
        f"<b>14%, calmest:</b> {t14['label']}. Worst fall {pc(t14['dd'], 0)}, about the same as the lead mix, but it "
        f"reached 14% in {pc(t14['hit']['0.14'], 0)} of 7-year windows against {pc(lead['hit']['0.14'], 0)} for the "
        f"lead mix. Above 14% the worst fall jumps: no mix found reaches 14% in 9 of 10 windows.",
        "<b>Why these shapes:</b> in rupees the S&amp;P 500 and gold did well and tended to rise when Indian shares "
        f"fell, helped by the rupee losing about {pc(p['fx_cagr'])} a year, most of it in the crashes. Debt-like funds "
        "hardly appear: after 30% slab tax a liquid or G-Sec fund kept about 4–5% a year, too little for 12%+. "
        "They take 10% or more only in the calmest mixes for targets of 11.5% or less; the 12% pick holds just 5%.",
        f"<b>The catch: both calm picks lean on the rupee and the US.</b> With the rupee falling half as fast, the 12% "
        f"pick's median 7-year return drops to {pc(S['half']['t12']['median'])} and it reaches 12% in only "
        f"{pc(S['half']['t12']['hit12'], 0)} of windows; with a flat rupee {pc(S['flat']['t12']['median'])}, and its "
        f"worst fall grows to {pc(S['flat']['t12']['dd'], 0)}. The lead mix also slips (to "
        f"{pc(S['half']['lead']['median'])} median), but less.",
        f"<b>Sturdier picks</b> (must also reach the target with the rupee falling half as fast): for 12%, "
        f"{r12['label']}: worst fall {pc(r12['dd'], 0)}, reached 12% in {pc(r12['hit']['0.12'], 0)} of windows, "
        f"{pc(r12['xirr'], 1)} a year over 2006–2026. It beats the lead mix on return, worst fall and consistency. "
        f"For 14%, {r14['label']}: only 4 grid mixes pass, and the calmest still fell {pc(r14['dd'], 0)}.",
        f"<b>Hold-out:</b> picked using only data to Dec 2016, the 12% choice ({_words(H[0.12]['mix'])}) earned "
        f"{pc(H[0.12]['out_xirr'])} a year in 2017–2026 with a worst fall of {pc(H[0.12]['out_dd'], 0)}; the 14% choice "
        f"({_words(H[0.14]['mix'])}) earned {pc(H[0.14]['out_xirr'])} with {pc(H[0.14]['out_dd'], 0)}. The heavy "
        "gold and S&amp;P shape held up, but 2017–2026 was again a decade of a falling rupee and strong gold, so "
        "this is not a test of the main risk.",
        "<b>Bottom line:</b> 12% with a worst fall near −15% was possible only by betting most of the money on the "
        "S&amp;P 500 and gold, a bet that the rupee keeps falling ~3% a year. If you do not want to rely on that, "
        "12% costs a worst fall of about −30% (the sturdy 12% mix, a modest change to the lead mix), and a "
        "dependable 14% costs about −50%.",
    ]


def _words(m: dict) -> str:
    return label(m)


METHOD = [
    "Holdings: Nifty 100, Nifty Midcap 150, gold, S&amp;P 500 (total return, in rupees), an arbitrage fund, a liquid fund "
    "and the 10-year G-Sec. Month-end prices after typical index-fund costs (0.2% Indian index funds and the G-Sec, "
    "0.4% gold, 0.5% S&amp;P 500); arbitrage and liquid funds are real NAVs after their costs. Jul 2006 – Nov 2026, "
    "because the arbitrage-fund history starts in July 2006.",
    "₹10 lakh lump sum, ±5-point band checked each December (the lead mix's rule). Real Indian tax with FIFO lots: "
    "equity and arbitrage funds 20% within a year, 12.5% after with the ₹1.25 lakh exemption; gold and the S&amp;P 500 "
    "at the 30% slab within two years, 12.5% after; liquid and G-Sec funds at the 30% slab whatever the holding. "
    "Tax on rebalancing is paid each March; everything is sold at the end. Return = XIRR on every rupee.",
    "Target reached = after-tax XIRR at or above the target in at least 3 of every 4 seven-year windows (161 windows, "
    "every month-end start from Jul 2006 to Nov 2019). Worst fall = largest drop from a previous high in month-end "
    "values over the whole period, which includes 2008. Ties broken by volatility.",
    "Search: all 8,008 mixes in 10-point steps through the exact engine, then a local search in 5-point steps around "
    "the best ones for 12% and 14%. Sturdy picks use the 10-point grid run twice, as it happened and with half of the "
    "rupee's fall taken out of the S&amp;P 500 and gold, and take the worse of the two worst falls.",
    "Caveats: one 20-year history with only two big crashes (2008, 2020), so the picks are fitted to them. Weights "
    "like 50–60% in the S&amp;P 500 may be hard to buy through Indian funds when overseas limits close new money; the "
    "GIFT City route or US-listed ETFs under LRS are the alternatives. The stress cases change only prices; they "
    "keep the tax rules and the timing of crashes as they were.",
]


def main():
    if "--render" in sys.argv:                 # re-render from the last run's numbers (text or template changes only)
        finish(json.loads(CACHE.read_text()))
        return
    _init()
    pm = PM
    print(f"{pm.index[0].date()} – {pm.index[-1].date()}, {len(WIN)} seven-year windows")
    grid = _grid(10)
    res = _pool_eval(grid)
    cache = {r["w"]: r for r in res}
    print(f"grid: {len(res)} mixes")

    # 1. frontier on the 10-point grid
    frontier = []
    for t in FRONTIER:
        p = pick(res, t)
        if p:
            frontier.append({"target": t, "w": _mix(p["w"]), "dd": p["dd"], "vol": p["vol"], "xirr": p["xirr"],
                             "hit": hit_share(p["roll"], t), "median": float(np.median(p["roll"]))})
    # all grid mixes, for the cloud chart: median 7-year return vs worst fall
    cloud = [[round(float(np.median(r["roll"])), 4), round(r["dd"], 4)] for r in res]

    # 2. refine the two targets in 5-point steps
    picks = {}
    for t in TARGETS:
        b = refine(res, t, cache)
        picks[t] = b
        print(f"target {t:.0%}: {label(_mix(b['w']))}  dd {b['dd']:.3f} vol {b['vol']:.3f} hit {hit_share(b['roll'], t):.2f}")
    allres = list(cache.values())

    # sensitivity: other hit shares, on everything evaluated
    sens = []
    for t in TARGETS:
        for h in HITS:
            p = pick(allres, t, hit=h)
            sens.append({"target": t, "hit": h, "mix": _mix(p["w"]) if p else None, "dd": p["dd"] if p else None,
                         "vol": p["vol"] if p else None, "median": float(np.median(p["roll"])) if p else None})

    # near-ties: other mixes within 2 points of the pick's worst fall
    near = {}
    for t in TARGETS:
        ok = sorted([r for r in allres if hit_share(r["roll"], t) >= HIT], key=lambda r: (-r["dd"], r["vol"]))
        near[str(t)] = [{"mix": _mix(r["w"]), "dd": r["dd"], "vol": r["vol"], "median": float(np.median(r["roll"])),
                         "hit": hit_share(r["roll"], t)} for r in ok[:10]]

    # 3. hold-out: choose with windows ending by SPLIT and the worst fall up to SPLIT
    ends = np.array([e <= pd.Timestamp(SPLIT) for _, e in WIN])
    hold = []
    for t in TARGETS:
        p = pick(allres, t, dd_key="dd_in", mask=ends)
        m = _mix(p["w"])
        test = run_mix(pm, m, "2017-01-01", None)
        lead = run_mix(pm, LEAD, "2017-01-01", None)
        n5 = run_mix(pm, {"N": 100}, "2017-01-01", None)
        tdd = lambda r: float((r.nav / r.nav.cummax() - 1).min())
        hold.append({"target": t, "mix": m, "in_dd": p["dd_in"], "in_hit": hit_share(p["roll"], t, ends),
                     "out_xirr": test.xirr, "out_dd": tdd(test), "lead_xirr": lead.xirr, "lead_dd": tdd(lead),
                     "n5_xirr": n5.xirr, "n5_dd": tdd(n5), "same": m == _mix(picks[t]["w"])})
        print("hold-out", t, label(m), round(test.xirr, 4), round(tdd(test), 3))

    # details for the picks and references
    det = [detail(pm, _mix(picks[t]["w"]), f"t{int(t * 100)}", f"{int(t * 100)}% target") for t in TARGETS]
    det += [detail(pm, LEAD, "lead", "Lead mix"), detail(pm, {"N": 100}, "n500", "Nifty 500")]
    for d in det:
        d["label"] = label(d["mix"])
        r7 = np.array(d["roll"]["7"])
        d["hit"] = {str(t): hit_share(r7, t) for t in TARGETS}
        d["r7_median"], d["r7_worst"], d["r7_p10"] = float(np.median(r7)), float(r7.min()), float(np.percentile(r7, 10))

    GRID_CSV.parent.mkdir(parents=True, exist_ok=True)
    g = pd.DataFrame([{**dict(zip(ASSETS, r["w"])), "xirr": r["xirr"], "max_dd": r["dd"], "vol": r["vol"],
                       "worst_12m": r["worst12"], "r7_median": float(np.median(r["roll"])), "r7_min": float(r["roll"].min()),
                       **{f"hit_{int(t * 100)}": hit_share(r["roll"], t) for t in TARGETS}} for r in allres])
    g.sort_values("max_dd", ascending=False).to_csv(GRID_CSV, index=False, float_format="%.5f")

    payload = {"start": str(pm.index[0].date()), "end": str(pm.index[-1].date()), "dates": [str(d.date())[:7] for d in pm.index],
               "targets": list(TARGETS), "hit": HIT, "years": YEARS, "n_grid": len(res), "n_all": len(allres),
               "n_windows": len(WIN), "frontier": frontier, "cloud": cloud, "sens": sens, "near": near, "hold": hold,
               "split": SPLIT, "detail": det, "crashes": [c[0] for c in CRASHES],
               "roll_starts": {str(y): [str(s.date())[:7] for s, _ in windows(pm.index, y)] for y in (3, 5, 7, 10)},
               "names": {**NAMES, **{k: v for k, v in SHORT.items()}}, "short": SHORT}
    CACHE.write_text(json.dumps(payload, default=float))
    finish(payload)
    for d in det:
        print(f"{d['name']:12s} {d['label']:60s} xirr {d['xirr']:.4f} dd {d['dd']:.3f} vol {d['vol']:.3f} "
              f"w12 {d['worst12']:.3f} r7med {d['r7_median']:.4f} r7min {d['r7_worst']:.4f} hit {d['hit']} neg {d['neg_years']} uw {d['underwater']}")


if __name__ == "__main__":
    main()
