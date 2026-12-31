"""Compare the lead mix with actively managed Indian mutual funds.

Fund side: every live Direct-plan Growth scheme in diversified equity and
multi-asset-like hybrid categories (see portfolio_sim/mf.py), NAVs from
mfapi.in. Direct plans start in January 2013, so everything here starts at the
end of that month.

Strategy side: the lead mix (Nifty 100 / Midcap 150 / Gold / S&P 500, 25%
each, ±5-point band checked each December) and two single index funds, run on
the cash-flow engine (portfolio_sim/flows.py) over exactly the same month-end
dates, with each index reduced by a realistic index-fund/ETF expense ratio
(study.COSTS) so both sides are net of fund costs.

Both sides are after tax if sold, at a flat 12.5% on gains (no ₹1.25 lakh
exemption). Funds rebalance internally without tax; the lead mix pays tax when
it rebalances (paid from the investor's pocket each March; its return is the XIRR of every cash flow). Everything is measured at month-ends (returns and worst falls).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/funds_compare.py [--nav-dir data/mf]
Writes reports/funds/report.html and reports/analysis/funds_*.csv.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import study as st
from portfolio_sim.mf import clean_navs, load_navs

START = "2013-01-31"   # first month-end with Direct-plan NAVs
EQ_TAX = 0.125
TRAILING = [("1 year", 1), ("3 years", 3), ("5 years", 5), ("7 years", 7), ("10 years", 10), ("Since Jan 2013", None)]
ROLLING = [3, 5, 7]
STRATS = [  # key, label, weights
    ("lead", "Lead mix: Nifty 100 / Midcap 150 / Gold / S&P 500, 25% each", dict(L=25, M=25, G=25, U=25)),
    ("n500", "Nifty 500 index fund", dict(N=100)),
    ("mid150", "Midcap 150 index fund", dict(M=100)),
]
# well-known funds shown side by side (matched by the start of the scheme name)
POPULAR = ["Parag Parikh Flexi Cap", "HDFC Flexi Cap", "HDFC Mid Cap", "Nippon India Small Cap", "SBI Small Cap",
           "Quant Small Cap", "Mirae Asset Large & Midcap", "Kotak Flexi Cap", "SBI Contra", "ICICI Prudential Large Cap",
           "Axis Large Cap", "HDFC Balanced Advantage", "ICICI Prudential Balanced Advantage",
           "ICICI Prudential Multi Asset", "HDFC Multi Asset"]


def after_tax_cagr(ratio, years):
    ratio = np.asarray(ratio, dtype=float)
    gain = np.clip(ratio - 1, 0, None)
    return (ratio - EQ_TAX * gain) ** (1 / years) - 1


def share_beaten(x: float, others: np.ndarray) -> float:
    """Share of the funds that existed (non-NaN) which ``x`` beat."""
    o = others[~np.isnan(others)]
    return float((x > o).mean()) if len(o) else np.nan


def max_dd(s: pd.Series) -> float:
    s = s.dropna()
    return float((s / s.cummax() - 1).min()) if len(s) > 1 else np.nan


def run(pm, w, s, e=None):
    return st.run_mix(pm, w, s, e, flat=True)


def main(nav_dir: Path, out_html: Path, out_csv: Path):
    pm = st.monthly_prices(["L", "M", "G", "U", "N"]).loc[START:]
    days = pm.index
    E = days[-1]

    meta, navs = load_navs(nav_dir)
    navs, quality = clean_navs(navs, st.daily_prices(["N"])["N"])
    navs = navs.drop(columns=list(quality["excluded"]))
    print(f"data cleaning: fixed one-day spikes in {len(quality['spikes_fixed'])} funds; "
          f"excluded {len(quality['excluded'])} funds with unexplained jumps")
    first = meta.set_index("code")["first_date"].dropna()
    navs = navs[[c for c in navs.columns if c in first.index]]
    # month-end NAVs on the same dates as the indices (last NAV within 10 days)
    navs = navs.reindex(navs.index.union(days)).ffill(limit=10).reindex(days)
    for c in navs.columns:                          # no values before a fund existed
        navs.loc[navs.index < first[c], c] = np.nan
    info0 = meta.set_index("code")
    meta = meta[meta.code.isin(navs.columns)].copy()
    info = meta.set_index("code")
    cost = {k: st.COSTS[k] for k in ("L", "M", "G", "U", "N")}

    def existed(c, s):
        return first[c] <= s and pd.notna(navs.at[s, c])

    # ---------- trailing periods ----------
    trailing, fund_cagr, fund_dd = [], {}, {}
    for label, n in TRAILING:
        s = days[0] if n is None else days[days <= E - pd.DateOffset(years=n) + pd.Timedelta(days=3)][-1]
        yrs = (E - s).days / 365.25
        elig = [c for c in navs.columns if existed(c, s) and pd.notna(navs.at[E, c])]
        fc = pd.Series(after_tax_cagr(navs.loc[E, elig] / navs.loc[s, elig], yrs), index=elig)
        fdd = navs.loc[s:E, elig].apply(max_dd)
        fund_cagr[label], fund_dd[label] = fc, fdd
        rows = [{"kind": "fund", "code": int(c), "name": info.at[c, "name"], "category": info.at[c, "category"],
                 "cagr": fc[c], "dd": fdd[c]} for c in elig]
        for key, lab, w in STRATS:
            r = run(pm, w, s)
            sc = r.xirr
            rows.append({"kind": "strategy", "code": key, "name": lab, "category": "Strategy",
                         "cagr": sc, "dd": max_dd(r.values), "beats": float((sc > fc).mean())})
        T = pd.DataFrame(rows)
        T["rank"] = T.cagr.rank(ascending=False, method="min").astype(int)
        trailing.append({"label": label, "start": str(s.date()), "end": str(E.date()), "years": round(yrs, 2),
                         "funds": len(elig), "rows": T})
        lead = T[T.code == "lead"].iloc[0]
        print(f"{label:15s} {s.date()}→{E.date()}  {len(elig)} funds; median {fc.median():.2%}, best {fc.max():.2%}; "
              f"lead {lead.cagr:.2%} beats {lead.beats:.0%}, worst fall {lead.dd:.1%} vs median fund {fdd.median():.1%}")

    # ---------- well-known funds ----------
    popular = []
    for p in POPULAR:
        codes = [c for c in navs.columns if str(info.at[c, "name"]).lower().startswith(p.lower())]
        if not codes:
            print("popular fund not found:", p)
            continue
        c = codes[0]
        popular.append({"name": info.at[c, "name"], "category": info.at[c, "category"],
                        "periods": {lab: ({"cagr": float(fund_cagr[lab][c]), "dd": float(fund_dd[lab][c])}
                                          if c in fund_cagr[lab].index else None) for lab, _ in TRAILING}})

    # ---------- rolling windows ----------
    rolling = []
    V = navs.to_numpy()
    for n in ROLLING:
        wins = list(st.windows(days, n))
        S = np.array([days.get_loc(s) for s, _ in wins])
        Ei = np.array([days.get_loc(e) for _, e in wins])
        yrs = np.array([(e - s).days / 365.25 for s, e in wins])
        R = V[Ei] / V[S]                                         # windows x funds, NaN if fund absent at start
        F = after_tax_cagr(np.where(np.isnan(R), 1, R), yrs[:, None])
        F[np.isnan(R)] = np.nan
        fund_count = (~np.isnan(F)).sum(axis=0)
        p50, p75, p90 = (np.nanpercentile(F, q, axis=1) for q in (50, 75, 90))
        srows = []
        for key, lab, w in STRATS:
            v = np.array([run(pm, w, s, e).xirr for s, e in wins])
            pct = np.array([share_beaten(v[i], F[i]) for i in range(len(wins))])
            srows.append({"key": key, "name": lab, "median": float(np.median(v)), "worst": float(v.min()),
                          "median_pct": float(np.median(pct)), "beat_median_fund": float(np.mean(v > p50)),
                          "beat_top_quartile": float(np.mean(v > p75)), "beat_top_decile": float(np.mean(v > p90))})
        full = fund_count == len(wins)
        frows = []
        for j, c in enumerate(navs.columns):
            if not full[j]:
                continue
            col = F[:, j]
            pct = np.array([share_beaten(col[i], F[i]) for i in range(len(wins))])
            frows.append({"code": int(c), "name": info.at[c, "name"], "category": info.at[c, "category"],
                          "median": float(np.median(col)), "worst": float(col.min()),
                          "median_pct": float(np.median(pct))})
        rolling.append({"years": n, "windows": len(wins), "first": str(wins[0][0].date()), "last": str(wins[-1][0].date()),
                        "funds_full": int(full.sum()), "strategies": srows,
                        "funds": sorted(frows, key=lambda r: -r["median"])})
        print(f"rolling {n}y: {len(wins)} windows, {int(full.sum())} funds with every window; lead beat the median "
              f"fund in {srows[0]['beat_median_fund']:.0%}, median percentile {srows[0]['median_pct']:.0%}")

    # ---------- persistence: were 2013–2019 winners still winners in 2020–2026? ----------
    A0, A1, E2 = days[0], days[days <= pd.Timestamp("2019-12-31")][-1], E
    elig = [c for c in navs.columns if existed(c, A0) and navs.loc[[A0, A1, E2], c].notna().all()]
    ya, yb = (A1 - A0).days / 365.25, (E2 - A1).days / 365.25
    ca = pd.Series(after_tax_cagr(navs.loc[A1, elig] / navs.loc[A0, elig], ya), index=elig)
    cb = pd.Series(after_tax_cagr(navs.loc[E2, elig] / navs.loc[A1, elig], yb), index=elig)
    pb = cb.rank(pct=True)
    top = ca.sort_values(ascending=False).head(10).index
    persist_rows = [{"name": info.at[c, "name"], "category": info.at[c, "category"],
                     "cagr_a": float(ca[c]), "rank_a": int(ca.rank(ascending=False)[c]),
                     "cagr_b": float(cb[c]), "rank_b": int(cb.rank(ascending=False)[c])} for c in top]
    q = pd.qcut(ca, 4, labels=["Bottom quarter", "3rd quarter", "2nd quarter", "Top quarter"])
    by_q = (pd.DataFrame({"q": q, "b": cb}).groupby("q", observed=True).b.median()).to_dict()
    strat_persist = []
    for key, lab, w in STRATS:
        sa, sb = run(pm, w, A0, A1).xirr, run(pm, w, A1, E2).xirr
        strat_persist.append({"name": lab, "cagr_a": sa, "pct_a": float((sa > ca).mean()),
                              "cagr_b": sb, "pct_b": float((sb > cb).mean())})
    persistence = {"a": f"{A0.date()} → {A1.date()}", "b": f"{A1.date()} → {E2.date()}", "funds": len(elig),
                   "top10": persist_rows, "quartiles": {str(k): float(v) for k, v in by_q.items()},
                   "strategies": strat_persist,
                   "top_decile_median_pct_b": float(pb[ca.rank(pct=True) > 0.9].median())}
    print(f"persistence: {len(elig)} funds; median later percentile of 2013–19 top decile = "
          f"{persistence['top_decile_median_pct_b']:.0%}")

    # ---------- growth since 2013: fund percentile band vs strategies (pre-tax) ----------
    s0 = days[0]
    elig0 = [c for c in navs.columns if existed(c, s0) and pd.notna(navs.at[E, c])]
    G = navs[elig0] / navs.loc[s0, elig0]
    band = {q: np.nanpercentile(G.to_numpy(), q, axis=1) for q in (10, 25, 50, 75, 90)}
    sv = {key: (run(pm, w, s0).values / st.LUMP).to_numpy() for key, _, w in STRATS}
    top3 = G.iloc[-1].sort_values(ascending=False).head(3).index
    growth = {"dates": [str(d.date()) for d in days], "funds": len(elig0),
              "band": {str(q): [round(float(x), 4) for x in v] for q, v in band.items()},
              "strategies": {k: [round(float(x), 4) for x in v] for k, v in sv.items()},
              "top": [{"name": info.at[c, "name"], "values": [round(float(x), 4) for x in G[c]]} for c in top3]}

    # ---------- outputs ----------
    out_csv.mkdir(parents=True, exist_ok=True)
    pd.concat([t["rows"].assign(period=t["label"]) for t in trailing]).to_csv(out_csv / "funds_trailing.csv", index=False)
    pd.DataFrame([{**r, "window_years": x["years"]} for x in rolling for r in x["strategies"]]).to_csv(
        out_csv / "funds_rolling_strategies.csv", index=False)
    pd.DataFrame([{**r, "window_years": x["years"]} for x in rolling for r in x["funds"]]).to_csv(
        out_csv / "funds_rolling_funds.csv", index=False)
    payload = {
        "end": str(E.date()), "universe": int(len(meta)), "ter": cost,
        "strategies": [{"key": k, "name": l} for k, l, _ in STRATS],
        "trailing": [{**{k: v for k, v in t.items() if k != "rows"},
                      "rows": json.loads(t["rows"].to_json(orient="records"))} for t in trailing],
        "rolling": rolling, "persistence": persistence, "growth": growth, "popular": popular,
        "categories": meta.category.value_counts().to_dict(),
        "quality": {
            "fixed": [{"name": info0.at[c, "name"], "dates": d} for c, d in quality["spikes_fixed"].items() if c in info0.index],
            "excluded": [{"name": info0.at[c, "name"], "dates": d} for c, d in quality["excluded"].items() if c in info0.index],
        },
    }
    tpl = (Path(__file__).parent / "funds_template.html").read_text(encoding="utf-8")
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":"))
                                    .replace("</", "<\\/"), 1), encoding="utf-8")
    print(f"Wrote {out_html} ({out_html.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--nav-dir", default="data/mf")
    ap.add_argument("--out", default="reports/funds/report.html")
    a = ap.parse_args()
    main(Path(a.nav_dir), Path(a.out), Path("reports/analysis"))
