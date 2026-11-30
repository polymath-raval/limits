"""Nifty Microcap 250: alone, and as a 5–10% slice of the chosen mix B.

Microcap 250 = the 250 companies ranked 501–750 by size. The index launched recently; its history back to 2005 is
calculated by NSE, so treat pre-launch figures with care. The only index fund (Motilal Oswal) started in 2023.

Mixes (±5 band checked each December, real Indian tax, index-fund costs):
  B            LargeMidcap 250 45 / Gold 25 / S&P 30
  B + micro 5  LargeMidcap 250 40 / Microcap 250 5 / Gold 25 / S&P 30
  B + micro 10 LargeMidcap 250 35 / Microcap 250 10 / Gold 25 / S&P 30
Single indices: Microcap 250, Smallcap 250, Midcap 150, LargeMidcap 250, Nifty 500.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/microcap.py
Writes reports/microcap/report.html and reports/analysis/microcap_*.csv.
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

COSTS = {**BASE_COSTS, "MC": 0.0150}      # the only fund trailed the index by ~1.5%/yr since 2023
CLASS = {**BASE_CLASS, "MC": "eq"}
NAMES = {"MC": "Microcap 250", "S": "Smallcap 250", "M": "Midcap 150", "LM": "LargeMidcap 250", "N": "Nifty 500",
         "L": "Nifty 100", "G": "Gold", "U": "S&P 500"}
MIXES = {
    "b": ("Chosen B: LargeMidcap 250 45 / Gold 25 / S&P 30", {"LM": 45, "G": 25, "U": 30}),
    "b_mc5": ("B + micro 5: LargeMidcap 40 / Microcap 5 / Gold 25 / S&P 30", {"LM": 40, "MC": 5, "G": 25, "U": 30}),
    "b_mc10": ("B + micro 10: LargeMidcap 35 / Microcap 10 / Gold 25 / S&P 30", {"LM": 35, "MC": 10, "G": 25, "U": 30}),
    "mc": ("Microcap 250 alone", {"MC": 100}),
    "s": ("Smallcap 250 alone", {"S": 100}),
    "m": ("Midcap 150 alone", {"M": 100}),
    "lm": ("LargeMidcap 250 alone", {"LM": 100}),
    "n500": ("Nifty 500 alone", {"N": 100}),
}
WINDOWS = (3, 5, 7, 10)
LUMP, SIP = 1_000_000.0, 25_000.0
FUND_CODE = 151814          # Motilal Oswal Nifty Microcap 250 Index Fund, Direct Growth (mfapi.in)


def prices():
    raw = load_prices({"L": "data/nifty100.csv", "M": "data/midcap150.csv", "S": "data/smallcap250.csv",
                       "MC": "data/niftymicrocap250.csv", "LM": "data/niftylargemidcap250.csv", "G": "data/gold_inr.csv",
                       "U": "data/sp500tr_inr.csv", "N": "data/nifty500.csv"}, calendar="L")
    t = (raw.index - raw.index[0]).days.to_numpy() / 365.25
    return raw, month_end_prices(raw * np.exp(-np.outer(t, [COSTS[c] for c in raw.columns])))


def run(pm, mix, start, end, initial=LUMP, sip=0.0):
    cols = list(mix)
    w = np.array([mix[c] for c in cols], float) / 100
    cfg = FlowConfig(weights=tuple(w), classes=tuple(CLASS[c] for c in cols), initial=initial, sip=sip,
                     band=0.05 if len(cols) > 1 else None, check="yearly")
    return simulate_flows(pm.loc[start:end, cols], cfg)


def cagr_of(r, s, e):
    return (r.final_after_tax / r.invested) ** (1 / ((e - s).days / 365.25)) - 1


def fund_tracking(index: pd.Series, cache: Path) -> dict:
    try:
        import requests
        j = requests.get(f"https://api.mfapi.in/mf/{FUND_CODE}", timeout=30).json()
        nav = pd.Series({pd.to_datetime(d["date"], dayfirst=True): float(d["nav"]) for d in j["data"]}).sort_index()
        nav = nav[nav.index >= nav.index[0] + pd.Timedelta(days=30)]
        nav = nav[:index.index[-1]]
        i = index.reindex(nav.index, method="ffill")
        y = (nav.index[-1] - nav.index[0]).days / 365.25
        d = {"fund": j["meta"]["scheme_name"], "since": str(nav.index[0].date()), "to": str(nav.index[-1].date()),
             "fund_cagr": (nav.iloc[-1] / nav.iloc[0]) ** (1 / y) - 1, "index_cagr": (i.iloc[-1] / i.iloc[0]) ** (1 / y) - 1,
             "tracking_error": float((nav.pct_change() - i.pct_change()).dropna().std() * np.sqrt(250))}
        d["gap"] = d["fund_cagr"] - d["index_cagr"]
        cache.write_text(json.dumps(d, indent=1))
        return d
    except Exception as exc:
        print("fund NAV download failed, using cache:", exc)
        return json.loads(cache.read_text()) if cache.exists() else {}


def main():
    raw, pm = prices()
    start, end = pm.index[0], pm.index[-1]
    e24 = pm.index[pm.index <= "2024-12-31"][-1]
    out = Path("reports/analysis"); out.mkdir(parents=True, exist_ok=True)
    fund = fund_tracking(raw.MC, out / "microcap_fund.json")
    live = pd.Timestamp(fund.get("since", "2023-08-01"))
    live = pm.index[pm.index >= live][0]

    rows, rolling = [], {}
    for k, (name, mix) in MIXES.items():
        r = run(pm, mix, start, end)
        nav = r.nav
        row = {"mix": k, "name": name, "cagr": cagr_of(r, start, end), "cagr_to_2024": cagr_of(run(pm, mix, start, e24), start, e24),
               "cagr_live": cagr_of(run(pm, mix, live, end), live, end),
               "sip_xirr": run(pm, mix, start, end, initial=0.0, sip=SIP).xirr,
               "vol": float(nav.pct_change().std() * np.sqrt(12)), "max_dd": r.max_drawdown,
               "worst_12m": float(nav.pct_change(12).min())}
        rolling[k] = {}
        for y in WINDOWS:
            vals = []
            for s0 in pm.index:
                e = s0 + pd.DateOffset(years=y)
                if e > end + pd.Timedelta(days=3):
                    break
                e = pm.index[pm.index <= e + pd.Timedelta(days=3)][-1]
                vals.append(cagr_of(run(pm, mix, s0, e), s0, e))
            a = np.array(vals)
            rolling[k][str(y)] = a.round(5).tolist()
            row.update({f"r{y}_median": float(np.median(a)), f"r{y}_worst": float(a.min()), f"r{y}_neg": float((a < 0).mean())})
        rows.append(row)
    T = pd.DataFrame(rows)
    for y in WINDOWS:
        base = np.array(rolling["b"][str(y)])
        T[f"r{y}_beats_b"] = [float((np.array(rolling[k][str(y)]) > base + 1e-9).mean()) for k in T.mix]
        ms = np.array(rolling["s"][str(y)])
        T[f"r{y}_beats_small"] = [float((np.array(rolling[k][str(y)]) > ms + 1e-9).mean()) for k in T.mix]

    m = month_end_prices(raw).pct_change().dropna()
    corr = m[["MC", "S", "M", "LM", "N", "G", "U"]].corr().round(3)
    yr = raw[["MC", "S", "M", "LM"]].resample("YE").last().pct_change().dropna()
    Y = yr.reset_index(drop=True).assign(year=yr.index.year)
    T.to_csv(out / "microcap.csv", index=False)
    Y.to_csv(out / "microcap_years.csv", index=False)
    pd.set_option("display.width", 250)
    print(T[["mix", "cagr", "cagr_to_2024", "cagr_live", "sip_xirr", "vol", "max_dd", "worst_12m", "r5_median", "r5_worst",
             "r10_median", "r10_worst", "r5_beats_b", "r5_beats_small"]].round(3).to_string(index=False))
    print(corr); print(fund)

    payload = {"start": str(start.date()), "end": str(end.date()), "live": str(live.date()), "mixes": {k: v[0] for k, v in MIXES.items()},
               "rows": json.loads(T.to_json(orient="records")), "corr": json.loads(corr.to_json()), "names": NAMES,
               "years": json.loads(Y.to_json(orient="records")), "fund": fund, "rolling": rolling, "windows": list(WINDOWS)}
    tpl = (Path(__file__).parent / "microcap_template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")).replace("</", "<\\/"), 1)
    dest = Path("reports/microcap/report.html"); dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
