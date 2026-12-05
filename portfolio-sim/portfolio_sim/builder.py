"""The portfolio builder (reports/global/report.html): pick any holdings from a large menu and any weights.

Every holding's daily history is embedded once, on the Nifty 100 (Indian) trading calendar, after a typical yearly fund
cost; each keeps its own start date, and the page runs a portfolio from the latest start among the holdings chosen. The
simulation in the page is the same as the other interactive reports (portfolio_sim/engine.py): flat tax on realised
gains at each rebalance, paid from the portfolio, and the bond/cash rate for debt holdings.

Run from portfolio-sim/:  python -m portfolio_sim.builder [--out reports/global]
"""
from __future__ import annotations

import argparse
import json
from importlib.resources import files
from pathlib import Path

import numpy as np
import pandas as pd

from .data import load_series

ROOT = Path(__file__).resolve().parents[1]
F = "data/factors/"
# name (matches data/instruments.json), short name, CSV, kind (equity | debt), group, yearly cost
UNIVERSE = [
    ("Nifty 100", "Nifty 100", "data/nifty100.csv", "equity", "India: broad market", 0.0020),
    ("Nifty Midcap 150", "Midcap 150", "data/midcap150.csv", "equity", "India: broad market", 0.0020),
    ("Nifty Smallcap 250", "Smallcap 250", "data/smallcap250.csv", "equity", "India: broad market", 0.0025),
    ("Nifty LargeMidcap 250", "LargeMid 250", "data/niftylargemidcap250.csv", "equity", "India: broad market", 0.0030),
    ("Nifty 500", "Nifty 500", "data/nifty500.csv", "equity", "India: broad market", 0.0020),
    ("Nifty Microcap 250", "Microcap 250", "data/niftymicrocap250.csv", "equity", "India: broad market", 0.0150),
    ("Nifty100 Equal Weight", "N100 Eq Wt", F + "nifty100equalweight.csv", "equity", "India: broad market", 0.0035),
    ("Nifty500 Momentum 50", "Mom 50", F + "nifty500momentum50.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty500 Value 50", "Value 50", F + "nifty500value50.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty200 Momentum 30", "Mom 30", F + "nifty200momentum30.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty200 Value 30", "Value 30", F + "nifty200value30.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty200 Quality 30", "Quality 30", F + "nifty200quality30.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty100 Low Volatility 30", "Low Vol 30", F + "nifty100lowvolatility30.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty Midcap150 Momentum 50", "Mid Mom 50", F + "niftymidcap150momentum50.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty Midcap150 Quality 50", "Mid Qual 50", F + "niftymidcap150quality50.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty Alpha 50", "Alpha 50", F + "niftyalpha50.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("Nifty Alpha Low-Volatility 30", "Alpha LowVol", F + "niftyalphalow-volatility30.csv", "equity", "India: factor (smart beta)", 0.0040),
    ("S&P 500", "S&P 500", "data/sp500tr_inr.csv", "equity", "Global (in ₹)", 0.0050),
    ("MSCI World", "MSCI World", "data/msciworld_tr_inr.csv", "equity", "Global (in ₹)", 0.0050),
    ("Gold", "Gold", "data/gold_inr.csv", "equity", "Gold", 0.0040),
    ("Cash (liquid fund)", "Cash", "data/liquid_fund.csv", "debt", "Cash and debt", 0.0),
    ("Arbitrage fund", "Arbitrage", "data/arbitrage_fund.csv", "equity", "Cash and debt", 0.0),
    ("10y G-Sec", "G-Sec 10y", "data/gsec10y_tr.csv", "debt", "Cash and debt", 0.0020),
]
LEAD = {"Nifty 100": 25, "Nifty Midcap 150": 25, "Gold": 25, "S&P 500": 25}
PRESETS = [
    ("Lead mix: 25 each", LEAD),
    ("Lead + 5% cash", {**{k: 23.75 for k in LEAD}, "Cash (liquid fund)": 5}),
    ("B: 25 / 20 / 25 / 30", {"Nifty 100": 25, "Nifty Midcap 150": 20, "Gold": 25, "S&P 500": 30}),
    ("Value tilt", {"Nifty 100": 25, "Nifty500 Value 50": 25, "Gold": 25, "S&P 500": 25}),
    ("Factor India", {"Nifty500 Momentum 50": 25, "Nifty500 Value 50": 25, "Gold": 25, "S&P 500": 25}),
    ("Lead + 10% arbitrage", {**{k: 22.5 for k in LEAD}, "Arbitrage fund": 10}),
    ("Nifty 500 only", {"Nifty 500": 100}),
]
NOTES = ("Every holding is a total-return index (dividends reinvested) less a typical yearly fund cost (plain Indian index "
         "funds 0.2–0.3%, factor funds 0.4%, Microcap 250 1.5% (what its only fund has actually trailed by), gold 0.4%, "
         "S&P 500 and MSCI World 0.5%). Cash is the HDFC Liquid Fund's NAV and the arbitrage fund is UTI Arbitrage "
         "Fund's NAV (regular plans, after their costs); cash and the 10-year G-Sec are taxed at the bond rate, the "
         "arbitrage fund like equity. Gold, the S&P 500 and MSCI World are in rupees (dollar price × USD/INR); MSCI World "
         "is the iShares MSCI World ETF from 2012 and the price index plus a 2.4% yearly dividend before that. Factor "
         "indices are back-calculated by NSE before their launch dates, so their early history is a hindsight backtest. "
         "The 10-year G-Sec before 2011 is rebuilt from yields.")


def load_universe() -> tuple[pd.DataFrame, list]:
    raw = {name: load_series(ROOT / csv) for name, _, csv, *_ in UNIVERSE}
    cal = raw["Nifty 100"].index
    frame = pd.DataFrame(raw).sort_index()
    frame = frame.loc[frame.index >= cal[0]]
    out = {}
    for name, *_, cost in UNIVERSE:
        s = frame[name]
        first = s.first_valid_index()
        s = s.loc[first:].ffill()
        t = (s.index - first).days.to_numpy() / 365.25
        out[name] = s * np.exp(-cost * t)
    px = pd.DataFrame(out).reindex(frame.index)
    px = px.loc[px.index.isin(cal)]
    return px, [px[n].first_valid_index() for n in px.columns]


def build(out: Path) -> Path:
    px, firsts = load_universe()
    idx = px.index
    starts = [int(idx.get_loc(f)) for f in firsts]
    prices = [[None if np.isnan(x) else round(float(x), 3) for x in row] for row in px.to_numpy()]
    inst_path = ROOT / "data" / "instruments.json"
    instruments = json.loads(inst_path.read_text(encoding="utf-8")) if inst_path.exists() else None
    names = [u[0] for u in UNIVERSE]
    payload = {
        "builder": True,
        "assets": names, "short": [u[1] for u in UNIVERSE], "kinds": [u[3] for u in UNIVERSE],
        "groups": [u[4] for u in UNIVERSE], "costs": [u[5] for u in UNIVERSE],
        "starts": starts, "dates": [d.strftime("%Y-%m-%d") for d in idx], "prices": prices,
        "bench": {"name": "Nifty 500", "index": names.index("Nifty 500")},
        "source": "niftyindices.com total return indices; gold, S&P 500 and MSCI World from Yahoo Finance in ₹; liquid and arbitrage fund NAVs from mfapi.in",
        "kind": "total return index levels after a typical fund cost",
        "warning": None, "notes": NOTES, "hub": "../index.html",
        "instruments": instruments,
        "presets": [{"name": n, "weights": w} for n, w in PRESETS],
        "defaults": {"weights": LEAD, "band": 0.05, "tax_rate": 0.125, "debt_tax_rate": 0.30, "initial": 1_000_000,
                     "check": "yearly", "cost_rate": 0.0},
    }
    template = files("portfolio_sim").joinpath("builder_template.html").read_text(encoding="utf-8")
    blob = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    html = template.replace("/*__DATA__*/null", blob, 1)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "report.html"
    path.write_text(html, encoding="utf-8")
    print(f"Wrote {path}: {len(names)} holdings, {len(idx)} days, {path.stat().st_size / 1e6:.1f} MB")
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="reports/global")
    a = p.parse_args(argv)
    build(Path(a.out))


if __name__ == "__main__":
    main()
