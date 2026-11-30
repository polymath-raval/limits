"""One fund vs two for the India part: Nifty LargeMidcap 250 against Nifty 100 + Midcap 150.

Nifty LargeMidcap 250 holds Nifty 100 and Midcap 150 at 50/50 by design (reset each half-year). Mixes compared, all
with Gold and S&P 500, ±5 band checked each December, real Indian tax, index-fund costs:
  B two funds   Nifty 100 25 / Midcap 150 20 / Gold 25 / S&P 30
  B one fund    LargeMidcap 250 45 / Gold 25 / S&P 30
  50/50 two     Nifty 100 22.5 / Midcap 150 22.5 / Gold 25 / S&P 30  (same split as the index, to isolate the fund)
  A two funds   Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20 (reference), and Nifty 500 alone.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/largemid.py
Writes reports/largemid/report.html and reports/analysis/largemid_*.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.data import load_prices
from portfolio_sim.flows import FlowConfig, month_end_prices, simulate_flows

sys.path.insert(0, str(Path(__file__).parent))
from sip import CLASS as BASE_CLASS, COSTS as BASE_COSTS  # noqa: E402

COSTS = {**BASE_COSTS, "LM": 0.0030}
CLASS = {**BASE_CLASS, "LM": "eq"}
LUMP, SIP = 1_000_000.0, 25_000.0
MIXES = {
    "b_two": ("B, two funds: Nifty 100 25 / Midcap 150 20 / Gold 25 / S&P 30", {"L": 25, "M": 20, "G": 25, "U": 30}),
    "b_one": ("B, one fund: LargeMidcap 250 45 / Gold 25 / S&P 30", {"LM": 45, "G": 25, "U": 30}),
    "b_5050": ("Two funds at 50/50: Nifty 100 22.5 / Midcap 150 22.5 / Gold 25 / S&P 30", {"L": 22.5, "M": 22.5, "G": 25, "U": 30}),
    "a_two": ("A, two funds: Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20", {"L": 25, "M": 35, "G": 20, "U": 20}),
    "n500": ("Nifty 500 index fund only", {"N": 100}),
}
WINDOWS = (3, 5, 7, 10)


def prices() -> pd.DataFrame:
    raw = load_prices({"L": "data/nifty100.csv", "M": "data/midcap150.csv", "LM": "data/niftylargemidcap250.csv",
                       "G": "data/gold_inr.csv", "U": "data/sp500tr_inr.csv", "N": "data/nifty500.csv"}, calendar="L")
    t = (raw.index - raw.index[0]).days.to_numpy() / 365.25
    return month_end_prices(raw * np.exp(-np.outer(t, [COSTS[c] for c in raw.columns])))


def cfg_for(mix, initial, sip):
    cols = list(mix)
    w = np.array([mix[c] for c in cols], float) / 100
    return cols, FlowConfig(weights=tuple(w), classes=tuple(CLASS[c] for c in cols), initial=initial, sip=sip,
                            band=0.05 if len(cols) > 1 else None, check="yearly")


def run(pm, mix, start, end, initial=LUMP, sip=0.0):
    cols, cfg = cfg_for(mix, initial, sip)
    return simulate_flows(pm.loc[start:end, cols], cfg)


FUNDS = {149343: "Edelweiss", 152156: "Zerodha CASE", 152482: "ICICI Prudential", 152889: "HDFC", 152976: "Mirae Asset"}


def fund_tracking(index: pd.Series, cache: Path) -> pd.DataFrame:
    """Direct-plan index funds on Nifty LargeMidcap 250 (mfapi.in): return vs the index since launch."""
    try:
        import requests
        rows = []
        for code, amc in FUNDS.items():
            j = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=30).json()
            nav = pd.Series({pd.to_datetime(d["date"], dayfirst=True): float(d["nav"]) for d in j["data"]}).sort_index()
            nav = nav[nav.index >= nav.index[0] + pd.Timedelta(days=30)]          # skip the launch month
            e = min(nav.index[-1], index.index[-1]); nav = nav[:e]
            i = index.reindex(nav.index, method="ffill")
            y = (nav.index[-1] - nav.index[0]).days / 365.25
            fc, ic = (nav.iloc[-1] / nav.iloc[0]) ** (1 / y) - 1, (i.iloc[-1] / i.iloc[0]) ** (1 / y) - 1
            rows.append({"fund": j["meta"]["scheme_name"], "amc": amc, "scheme_code": code, "since": str(nav.index[0].date()),
                         "fund_cagr": fc, "index_cagr": ic, "gap": fc - ic,
                         "tracking_error": float((nav.pct_change() - i.pct_change()).dropna().std() * np.sqrt(250))})
        F = pd.DataFrame(rows); F.to_csv(cache, index=False); return F
    except Exception as exc:                                          # offline: reuse the last download
        print("fund NAV download failed, using cached file:", exc)
        return pd.read_csv(cache) if cache.exists() else pd.DataFrame()


def main():
    pm = prices()
    start, end = pm.index[0], pm.index[-1]
    yrs = (end - start).days / 365.25
    rows, rolling = [], {}
    for k, (name, mix) in MIXES.items():
        r = run(pm, mix, start, end)
        s = run(pm, mix, start, end, initial=0.0, sip=SIP)
        row = {"mix": k, "name": name, "cagr": (r.final_after_tax / LUMP) ** (1 / yrs) - 1, "sip_xirr": s.xirr,
               "vol": float(r.nav.pct_change().std() * np.sqrt(12)), "max_dd": r.max_drawdown,
               "worst_12m": float(r.nav.pct_change(12).min()), "trades": r.trades, "tax": r.total_tax,
               "final": r.final_after_tax}
        rolling[k] = {}
        for y in WINDOWS:
            vals = []
            for s0 in pm.index:
                e = s0 + pd.DateOffset(years=y)
                if e > end + pd.Timedelta(days=3):
                    break
                e = pm.index[pm.index <= e + pd.Timedelta(days=3)][-1]
                rr = run(pm, mix, s0, e)
                vals.append((rr.final_after_tax / LUMP) ** (1 / ((e - s0).days / 365.25)) - 1)
            a = np.array(vals)
            rolling[k][str(y)] = a.round(5).tolist()
            row.update({f"r{y}_median": float(np.median(a)), f"r{y}_worst": float(a.min()), f"r{y}_best": float(a.max())})
        rows.append(row)
    T = pd.DataFrame(rows)
    for y in WINDOWS:
        base = np.array(rolling["b_two"][str(y)])
        T[f"r{y}_diff_vs_two_median"] = [float(np.median(np.array(rolling[k][str(y)]) - base)) for k in T.mix]
        T[f"r{y}_diff_vs_two_maxabs"] = [float(np.abs(np.array(rolling[k][str(y)]) - base).max()) for k in T.mix]

    # how closely the index follows a 50/50 blend of its two parents (index level, before fund costs)
    raw = load_prices({"L": "data/nifty100.csv", "M": "data/midcap150.csv", "LM": "data/niftylargemidcap250.csv"}, calendar="L")
    yr = raw.resample("YE").last().pct_change().dropna()
    blend = 0.5 * yr.L + 0.5 * yr.M
    Y = pd.DataFrame({"year": yr.index.year, "nifty100": yr.L, "midcap150": yr.M, "largemid250": yr.LM, "blend_5050": blend,
                      "gap": yr.LM - blend}).reset_index(drop=True)
    m = raw.pipe(month_end_prices).pct_change().dropna()
    corr = float(m.LM.corr(0.5 * m.L + 0.5 * m.M))
    idx_cagr = {c: float((raw[c].iloc[-1] / raw[c].iloc[0]) ** (1 / yrs) - 1) for c in raw.columns}

    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    funds = fund_tracking(raw.LM, out / "largemid_funds.csv")
    T.to_csv(out / "largemid.csv", index=False)
    Y.to_csv(out / "largemid_years.csv", index=False)
    pd.set_option("display.width", 250)
    print(T[["mix", "cagr", "sip_xirr", "vol", "max_dd", "worst_12m", "r5_median", "r5_worst", "r10_median", "r10_worst",
             "r5_diff_vs_two_median", "r5_diff_vs_two_maxabs", "trades"]].round(4).to_string(index=False))
    print(Y.round(3).to_string(index=False)); print("corr", round(corr, 4), {k: round(v, 4) for k, v in idx_cagr.items()})

    payload = {"start": str(start.date()), "end": str(end.date()), "mixes": {k: v[0] for k, v in MIXES.items()},
               "rows": json.loads(T.to_json(orient="records")), "years": json.loads(Y.to_json(orient="records")),
               "corr": corr, "idx_cagr": idx_cagr, "windows": list(WINDOWS), "rolling": rolling, "costs": COSTS,
               "funds": json.loads(funds.to_json(orient="records"))}
    tpl = (Path(__file__).parent / "largemid_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/largemid/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
