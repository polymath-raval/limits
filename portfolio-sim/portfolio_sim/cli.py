"""Command line entry point.

    python -m portfolio_sim --demo
    python -m portfolio_sim --large "data/nifty100_*.csv" --mid "data/midcap150_*.csv" \
        --small "data/smallcap250_*.csv" --weights 33.3,33.3,33.4 --band 10 --tax 12.5
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .data import load_prices
from .engine import SimConfig, simulate
from .metrics import rolling_cagr, summarize
from .data import load_series
from .report import build_report
from .synthetic import synthetic_prices

DEFAULT_NAMES = ["Nifty 100", "Nifty Midcap 150", "Nifty Smallcap 250"]
BANDS = [None, 0.05, 0.10, 0.15, 0.20, 0.25]


def parse_weights(s: str) -> tuple[float, ...]:
    w = [float(x) for x in s.split(",")]
    tot = sum(w)
    return tuple(x / tot for x in w)


def comparison(prices: pd.DataFrame, base: SimConfig) -> pd.DataFrame:
    rows = []
    for b in BANDS:
        label = "Buy & hold" if b is None else f"Band ±{b * 100:.0f} pts"
        rows.append(summarize(simulate(prices, SimConfig(**{**base.__dict__, "band": b, "label": label}))))
    rows.append(summarize(simulate(prices, SimConfig(**{**base.__dict__, "band": None,
                                                         "calendar": "annual", "label": "Every year"}))))
    for i, name in enumerate(prices.columns):
        w = tuple(1.0 if j == i else 0.0 for j in range(prices.shape[1]))
        rows.append(summarize(simulate(prices, SimConfig(**{**base.__dict__, "weights": w, "band": None,
                                                             "label": f"100% {name}"}))))
    return pd.DataFrame(rows).set_index("strategy")


def main(argv=None):
    p = argparse.ArgumentParser(prog="portfolio_sim", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--large", help="CSV path/glob for the large-cap index")
    p.add_argument("--mid", help="CSV path/glob for the mid-cap index")
    p.add_argument("--small", help="CSV path/glob for the small-cap index")
    p.add_argument("--names", default=",".join(DEFAULT_NAMES), help="display names, comma separated")
    p.add_argument("--asset", action="append", default=[], metavar="NAME=CSV",
                   help="extra asset, repeatable, e.g. --asset \"Gold=data/gold_inr.csv\"")
    p.add_argument("--debt", action="append", default=[], metavar="NAME",
                   help="mark an asset as debt, taxed at --debt-tax (repeatable)")
    p.add_argument("--debt-tax", type=float, default=30.0, help="tax %% on debt gains (slab rate), default 30")
    p.add_argument("--short", help="short names for tables, comma separated (default Large,Mid,Small,<asset names>)")
    p.add_argument("--demo", action="store_true", help="use synthetic data (pipeline check only)")
    p.add_argument("--weights", help="target weights in asset order, e.g. 33,33,34 or 25,20,15,20,20 (default: equal)")
    p.add_argument("--band", type=float, default=10, help="drift tolerance in percentage points; 0 = never")
    p.add_argument("--tax", type=float, default=12.5, help="flat tax %% on net realized gains")
    p.add_argument("--cost", type=float, default=0.0, help="trading cost in basis points of traded value")
    p.add_argument("--initial", type=float, default=100_000)
    p.add_argument("--check", choices=["daily", "weekly", "monthly", "quarterly", "yearly"], default="daily")
    p.add_argument("--benchmark", help="CSV for a single benchmark index held as buy & hold, e.g. data/nifty500.csv")
    p.add_argument("--benchmark-name", default="Nifty 500")
    p.add_argument("--rolling", type=int, default=7, help="rolling window in years for rolling_<N>y.csv; 0 = skip")
    p.add_argument("--instruments", default=str(Path(__file__).resolve().parents[1] / "data" / "instruments.json"),
                   help="JSON list of Indian funds per asset, shown in the report ('' to omit)")
    p.add_argument("--hub", help="relative link back to an index page, shown at the top of the report")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--out", default="reports", help="output directory")
    a = p.parse_args(argv)

    names = [n.strip() for n in a.names.split(",")]
    warning = None
    if a.demo:
        prices = synthetic_prices()
        source = "synthetic random-walk data"
        warning = ("Demo mode: these are randomly generated index paths, not real market data. "
                   "Results say nothing about how Nifty indices actually performed.")
    else:
        if not (a.large and a.mid and a.small):
            p.error("pass --large, --mid and --small CSVs (see data/README.md), or --demo")
        sources = dict(zip(names, [a.large, a.mid, a.small]))
        for spec in a.asset:
            name, _, path = spec.partition("=")
            if not path:
                p.error(f"--asset expects NAME=CSV, got {spec!r}")
            sources[name.strip()] = path.strip()
        prices = load_prices(sources, a.start, a.end, calendar=names[0])
        source = "niftyindices.com Total Return Index history"
        if a.asset:
            source += "; global assets from Yahoo Finance, converted to INR"
    if a.demo and (a.start or a.end):
        prices = prices.loc[a.start:a.end]

    weights = parse_weights(a.weights) if a.weights else tuple([1 / prices.shape[1]] * prices.shape[1])
    if len(weights) != prices.shape[1]:
        p.error(f"{len(weights)} weights for {prices.shape[1]} assets ({', '.join(prices.columns)})")
    unknown = [d for d in a.debt if d not in prices.columns]
    if unknown:
        p.error(f"--debt names not among the assets: {unknown}")
    kinds = ["debt" if c in a.debt else "equity" for c in prices.columns]
    asset_tax = (tuple(a.debt_tax / 100 if k == "debt" else a.tax / 100 for k in kinds)
                 if a.debt else None)
    cfg = SimConfig(weights=weights, asset_tax=asset_tax, band=a.band / 100 if a.band > 0 else None,
                    tax_rate=a.tax / 100, initial=a.initial, cost_rate=a.cost / 10_000,
                    check=a.check, label="selected")

    bench = None
    if a.benchmark and not a.demo:
        bench = load_series(a.benchmark).rename(a.benchmark_name)
        bench = bench.reindex(prices.index.union(bench.index)).ffill().reindex(prices.index)
        if bench.isna().any():
            p.error("benchmark history does not cover the whole period")

    table = comparison(prices, cfg)
    if bench is not None:
        bcfg = SimConfig(**{**cfg.__dict__, "weights": (1.0,), "band": None, "asset_tax": None, "label": f"{a.benchmark_name} buy & hold"})
        table.loc[bcfg.label] = pd.Series(summarize(simulate(bench.to_frame(), bcfg))).drop("strategy")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "comparison.csv")

    res = simulate(prices, cfg)
    events = pd.DataFrame([{
        "date": e.date.date(), "trigger": e.trigger, "value_before": e.value_before,
        **{f"w_{c}": w for c, w in zip(prices.columns, e.weights_before)},
        **{f"trade_{c}": x for c, x in zip(prices.columns, e.trades)},
        "realized_gain": e.realized_gain, "tax": e.tax, "cost": e.cost} for e in res.events])
    events.to_csv(out / "rebalances.csv", index=False)
    if a.rolling:
        roll = {"Your rule": rolling_cagr(prices, cfg, a.rolling),
                "Buy & hold (same mix)": rolling_cagr(prices, SimConfig(**{**cfg.__dict__, "band": None}), a.rolling)}
        if bench is not None:
            roll[f"{a.benchmark_name} buy & hold"] = rolling_cagr(
                bench.to_frame(), SimConfig(**{**cfg.__dict__, "weights": (1.0,), "band": None, "asset_tax": None}), a.rolling)
        pd.DataFrame(roll).to_csv(out / f"rolling_{a.rolling}y.csv", index_label="start")

    instruments = None
    if a.instruments and Path(a.instruments).exists() and not a.demo:
        instruments = json.loads(Path(a.instruments).read_text(encoding="utf-8"))
    report = build_report(prices, cfg, out / "report.html", source=source, warning=warning, benchmark=bench,
                          instruments=instruments, hub=a.hub, kinds=kinds,
                          short_names=[x.strip() for x in a.short.split(",")] if a.short
                          else (["Large", "Mid", "Small"] + list(prices.columns[3:])),
                          notes=None if not a.asset else (
                              "Global assets are in rupees: the S&P 500 Total Return index (dividends reinvested) "
                              "and COMEX gold futures, each multiplied by the daily USD/INR rate and aligned to "
                              "Indian trading days. Indian gold prices also include import duty, which has changed "
                              "over time (2% to 15%), so domestic gold returns differ somewhat. Gold and "
                              "international funds have had different Indian tax rules over the years; the "
                              "flat rate applies to all."
                              + (" 10-year G-Sec: NIFTY 10 yr Benchmark G-Sec total-return index from Jan 2011; "
                                 "Apr 2005–Dec 2010 is rebuilt from monthly 10-year yields (IMF data) and "
                                 "corrected to match the real index where both exist, so bond figures before "
                                 "2011 are approximate. Bond gains are taxed at the bond tax rate (Indian debt "
                                 "funds bought since April 2023 are taxed at your income-tax slab rate)."
                                 if a.debt else "")),
                          kind="synthetic levels" if a.demo else "Total Return Index levels")

    pd.set_option("display.width", 200)
    fmt = table[["final_value", "after_tax_if_sold", "cagr", "after_tax_cagr", "max_drawdown",
                 "rebalances", "tax_paid"]].copy()
    for c in ["final_value", "after_tax_if_sold", "tax_paid"]:
        fmt[c] = fmt[c].map(lambda x: f"₹{x:,.0f}")
    for c in ["cagr", "after_tax_cagr", "max_drawdown"]:
        fmt[c] = fmt[c].map(lambda x: f"{x:.2%}")
    if warning:
        print("!!", warning)
    print(f"{prices.index[0].date()} → {prices.index[-1].date()} | weights "
          + ", ".join(f"{n} {w:.0%}" for n, w in zip(prices.columns, cfg.weights))
          + f" | tax {a.tax}% | check {a.check}\n")
    print(fmt.to_string())
    print(f"\nWrote {out / 'comparison.csv'}, {out / 'rebalances.csv'}, {report}")


if __name__ == "__main__":
    main()
