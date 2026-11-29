"""Compare the backtested strategies with actively managed Indian mutual funds.

Fund side: every live Direct-plan Growth scheme in diversified equity and
multi-asset-like hybrid categories (see portfolio_sim/mf.py), NAVs from
mfapi.in. Direct plans start in January 2013, so everything here starts there.

Strategy side: the same strategies as FINDINGS.md, re-run over exactly the
same dates, with each index's price reduced by a realistic index-fund/ETF
expense ratio so both sides are net of fund costs.

Both sides are after tax if sold (12.5% on gains; bonds inside the 6-asset mix
at 30%). Funds rebalance internally without tax; the strategies pay tax when
they rebalance, as in the main backtest.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/funds_compare.py [--nav-dir data/mf]
Writes reports/funds/report.html and reports/analysis/funds_*.csv.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import SimConfig, load_prices, simulate
from portfolio_sim.metrics import rolling_cagr, summarize
from portfolio_sim.mf import clean_navs, load_navs

START = "2013-01-08"   # most Direct plans have NAVs from 1–8 Jan 2013
EQ_TAX, BOND_TAX = 0.125, 0.30
# yearly expense ratio of a typical index fund / ETF for each index (Nov 2026, see data/instruments.json)
TER = {"L": 0.0020, "M": 0.0020, "S": 0.0025, "G": 0.0040, "U": 0.0050, "B": 0.0015, "N": 0.0020}
TRAILING = [("1 year", 1), ("3 years", 3), ("5 years", 5), ("7 years", 7), ("10 years", 10), ("Since Jan 2013", None)]
ROLLING = [3, 5, 7]


def strategies():
    w5 = np.array([25, 20, 15, 20, 20.]) / 100
    w6 = np.append(w5 * 0.8, 0.2)
    return [
        # key, label, assets, weights, band, calendar, per-asset tax
        ("n500", "Nifty 500 index fund", ["N"], (1.0,), None, None, None),
        ("mid150", "Midcap 150 index fund", ["M"], (1.0,), None, None, None),
        ("india10", "India 33/33/33 ±10", ["L", "M", "S"], (1 / 3,) * 3, .10, None, None),
        ("five10", "5-asset 25/20/15/20/20 ±10", ["L", "M", "S", "G", "U"], tuple(w5), .10, None, None),
        ("fiveyr", "5-asset 25/20/15/20/20 every year", ["L", "M", "S", "G", "U"], tuple(w5), None, "annual", None),
        ("sixyr", "6-asset with 20% bonds, every year", ["L", "M", "S", "G", "U", "B"], tuple(w6), None, "annual",
         (EQ_TAX,) * 5 + (BOND_TAX,)),
    ]


def with_costs(px: pd.DataFrame) -> pd.DataFrame:
    t = (px.index - px.index[0]).days.to_numpy() / 365.25
    return px * np.exp(-np.outer(t, [TER[c] for c in px.columns]))


def after_tax_cagr(ratio, years):
    ratio = np.asarray(ratio, dtype=float)
    gain = np.clip(ratio - 1, 0, None)
    mult = ratio - EQ_TAX * gain
    return mult ** (1 / years) - 1


def share_beaten(x: float, others: np.ndarray) -> float:
    """Share of the funds that existed (non-NaN) which ``x`` beat."""
    o = others[~np.isnan(others)]
    return float((x > o).mean()) if len(o) else np.nan


def max_dd(s: pd.Series) -> float:
    s = s.dropna()
    return float((s / s.cummax() - 1).min()) if len(s) > 1 else np.nan


def main(nav_dir: Path, out_html: Path, out_csv: Path):
    raw = load_prices({
        "L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
        "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "B": "data/gsec10y_tr.csv",
        "N": "data/nifty500.csv"}, calendar="L")
    px = with_costs(raw.loc[START:])
    days = px.index
    E = days[-1]

    meta, navs = load_navs(nav_dir)
    navs, quality = clean_navs(navs, raw["N"])
    navs = navs.drop(columns=list(quality["excluded"]))
    print(f"data cleaning: fixed one-day spikes in {len(quality['spikes_fixed'])} funds; "
          f"excluded {len(quality['excluded'])} funds with unexplained jumps")
    navs = navs.reindex(navs.index.union(days)).ffill(limit=10).reindex(days)
    first = meta.set_index("code")["first_date"].dropna()
    navs = navs[[c for c in navs.columns if c in first.index]]
    for c in navs.columns:                          # no values before a fund existed
        navs.loc[navs.index < first[c], c] = np.nan
    info0 = meta.set_index("code")
    meta = meta[meta.code.isin(navs.columns)].copy()
    info = meta.set_index("code")
    strats = strategies()

    def run(key_assets, w, band, cal, atax, s, e=E):
        p = px.loc[s:e, key_assets]
        cfg = SimConfig(weights=w, band=band, calendar=cal, tax_rate=EQ_TAX, asset_tax=atax)
        return simulate(p, cfg)

    # ---------- trailing periods ----------
    trailing = []
    for label, n in TRAILING:
        s = pd.Timestamp(START) if n is None else E - pd.DateOffset(years=n)
        s = days[days >= s][0]
        yrs = (E - s).days / 365.25
        elig = [c for c in navs.columns if first[c] <= s + pd.Timedelta(days=5)
                and pd.notna(navs.at[s, c]) and pd.notna(navs.at[E, c])]
        r = navs.loc[E, elig] / navs.loc[s, elig]
        fc = pd.Series(after_tax_cagr(r, yrs), index=elig)
        fdd = navs.loc[s:E, elig].apply(max_dd)
        rows = []
        for c in elig:
            rows.append({"kind": "fund", "code": int(c), "name": info.at[c, "name"], "category": info.at[c, "category"],
                         "cagr": fc[c], "dd": fdd[c]})
        for key, lab, assets, w, band, cal, atax in strats:
            res = run(assets, w, band, cal, atax, s)
            sm = summarize(res)
            beats = float((sm["after_tax_cagr"] > fc).mean())
            rows.append({"kind": "strategy", "code": key, "name": lab, "category": "Strategy",
                         "cagr": sm["after_tax_cagr"], "dd": sm["max_drawdown"], "beats": beats})
        T = pd.DataFrame(rows)
        T["rank"] = T.cagr.rank(ascending=False, method="min").astype(int)
        trailing.append({"label": label, "start": str(s.date()), "end": str(E.date()), "years": round(yrs, 2),
                         "funds": len(elig), "rows": T})
        print(f"{label:15s} {s.date()}→{E.date()}  {len(elig)} funds; best fund {fc.max():.2%}, median {fc.median():.2%}")

    # ---------- rolling windows ----------
    rolling = []
    starts = px.groupby(px.index.to_period("M")).head(1).index
    for n in ROLLING:
        wins = []
        for s in starts:
            end = s + pd.DateOffset(years=n)
            if end > E:
                break
            e = days[days <= end][-1]
            wins.append((s, e))
        S = np.array([navs.index.get_loc(s) for s, _ in wins])
        Ei = np.array([navs.index.get_loc(e) for _, e in wins])
        yrs = np.array([(e - s).days / 365.25 for s, e in wins])
        V = navs.to_numpy()
        R = V[Ei] / V[S]                                         # windows x funds, NaN if fund absent at start
        F = after_tax_cagr(np.where(np.isnan(R), 1, R), yrs[:, None])
        F[np.isnan(R)] = np.nan
        fund_count = (~np.isnan(F)).sum(axis=0)
        p50, p75, p90 = (np.nanpercentile(F, q, axis=1) for q in (50, 75, 90))
        srows = []
        for key, lab, assets, w, band, cal, atax in strats:
            cfg = SimConfig(weights=w, band=band, calendar=cal, tax_rate=EQ_TAX, asset_tax=atax)
            v = rolling_cagr(px[assets], cfg, n).to_numpy()[:len(wins)]
            pct = np.array([share_beaten(v[i], F[i]) for i in range(len(wins))])
            srows.append({"key": key, "name": lab, "median": float(np.median(v)), "worst": float(v.min()),
                          "median_pct": float(np.median(pct)), "beat_median_fund": float(np.mean(v > p50)),
                          "beat_top_quartile": float(np.mean(v > p75)), "beat_top_decile": float(np.mean(v > p90))})
        # funds with a full set of windows: their own median and worst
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
        print(f"rolling {n}y: {len(wins)} windows, {int(full.sum())} funds with every window")

    # ---------- persistence: were 2013–2019 winners still winners in 2020–2026? ----------
    A0, A1, B0 = days[days >= pd.Timestamp(START)][0], days[days <= pd.Timestamp("2019-12-31")][-1], days[days >= pd.Timestamp("2020-01-01")][0]
    elig = [c for c in navs.columns if first[c] <= A0 + pd.Timedelta(days=5)
            and navs.loc[[A0, A1, B0, E], c].notna().all()]
    ya, yb = (A1 - A0).days / 365.25, (E - B0).days / 365.25
    ca = pd.Series(after_tax_cagr(navs.loc[A1, elig] / navs.loc[A0, elig], ya), index=elig)
    cb = pd.Series(after_tax_cagr(navs.loc[E, elig] / navs.loc[B0, elig], yb), index=elig)
    pa, pb = ca.rank(pct=True), cb.rank(pct=True)
    top = ca.sort_values(ascending=False).head(10).index
    persist_rows = [{"name": info.at[c, "name"], "category": info.at[c, "category"],
                     "cagr_a": float(ca[c]), "rank_a": int(ca.rank(ascending=False)[c]),
                     "cagr_b": float(cb[c]), "rank_b": int(cb.rank(ascending=False)[c])} for c in top]
    q = pd.qcut(ca, 4, labels=["Bottom quarter", "3rd quarter", "2nd quarter", "Top quarter"])
    by_q = (pd.DataFrame({"q": q, "b": cb}).groupby("q", observed=True).b.median()).to_dict()
    strat_persist = []
    for key, lab, assets, w, band, cal, atax in strats:
        sa = summarize(run(assets, w, band, cal, atax, A0, A1))["after_tax_cagr"]
        sb = summarize(run(assets, w, band, cal, atax, B0, E))["after_tax_cagr"]
        strat_persist.append({"name": lab, "cagr_a": sa, "pct_a": float((sa > ca).mean()),
                              "cagr_b": sb, "pct_b": float((sb > cb).mean())})
    persistence = {"a": f"{A0.date()} → {A1.date()}", "b": f"{B0.date()} → {E.date()}", "funds": len(elig),
                   "top10": persist_rows, "quartiles": {str(k): float(v) for k, v in by_q.items()},
                   "strategies": strat_persist,
                   "top_decile_median_pct_b": float(pb[ca.rank(pct=True) > 0.9].median())}
    print(f"persistence: {len(elig)} funds; median later percentile of 2013–19 top decile = "
          f"{persistence['top_decile_median_pct_b']:.0%}")

    # ---------- growth since 2013: fund percentile band vs strategies (pre-tax) ----------
    s0 = days[0]
    elig0 = [c for c in navs.columns if first[c] <= s0 + pd.Timedelta(days=5) and navs.loc[[s0, E], c].notna().all()]
    G = navs[elig0] / navs.loc[s0, elig0]
    week = G.resample("W-FRI").last().index
    sample = [days[days <= d][-1] for d in week if d >= s0] + [E]
    sample = sorted(set(sample))
    Gs = G.loc[sample]
    band = {q: np.nanpercentile(Gs.to_numpy(), q, axis=1) for q in (10, 25, 50, 75, 90)}
    sv = {}
    for key, lab, assets, w, b_, cal, atax in strats:
        sv[key] = (run(assets, w, b_, cal, atax, s0).values / 100_000).loc[sample].to_numpy()
    top3 = (navs.loc[E, elig0] / navs.loc[s0, elig0]).sort_values(ascending=False).head(3).index
    growth = {"dates": [str(d.date()) for d in sample], "funds": len(elig0),
              "band": {str(q): [round(float(x), 4) for x in v] for q, v in band.items()},
              "strategies": {k: [round(float(x), 4) for x in v] for k, v in sv.items()},
              "top": [{"name": info.at[c, "name"], "values": [round(float(x), 4) for x in Gs[c]]} for c in top3]}

    # ---------- outputs ----------
    out_csv.mkdir(parents=True, exist_ok=True)
    pd.concat([t["rows"].assign(period=t["label"]) for t in trailing]).to_csv(out_csv / "funds_trailing.csv", index=False)
    pd.DataFrame([{**r, "window_years": x["years"]} for x in rolling for r in x["strategies"]]).to_csv(
        out_csv / "funds_rolling_strategies.csv", index=False)
    pd.DataFrame([{**r, "window_years": x["years"]} for x in rolling for r in x["funds"]]).to_csv(
        out_csv / "funds_rolling_funds.csv", index=False)
    payload = {
        "end": str(E.date()), "universe": int(len(meta)), "ter": TER,
        "strategies": [{"key": k, "name": l} for k, l, *_ in strats],
        "trailing": [{**{k: v for k, v in t.items() if k != "rows"},
                      "rows": json.loads(t["rows"].to_json(orient="records"))} for t in trailing],
        "rolling": rolling, "persistence": persistence, "growth": growth,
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
