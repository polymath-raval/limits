"""
Gold / Silver momentum + ratio analysis.

Hypothesis under test (from the user):
  1. Gold and silver prices are correlated.
  2. When gold picks up momentum, buy a gold+silver basket.
  3. When silver "picks up a lot of steam" (silver strongly outperforms gold,
     i.e. the gold/silver ratio collapses), sell the basket.

No look-ahead rules used throughout:
  * Every signal on day t uses only closes on or before day t
    (rolling windows, never full-sample means/stds/percentiles).
  * A signal seen at the close of day t earns returns starting day t+1
    (positions are shifted by one bar before multiplying by returns).
  * Parameters are fixed a priori (conventional values), then a full grid
    is reported (not just the best), plus a walk-forward split where
    parameters are picked on 2000-2012 and judged only on 2013-2026.
  * Forward returns are used ONLY to evaluate signals, never to build them.

Run:  python3 gold_silver_analysis.py   (writes charts/ and results/)
"""
from __future__ import annotations

import itertools
import json
from dataclasses import dataclass, asdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, coint, grangercausalitytests

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
CHARTS = HERE / "charts"
RESULTS = HERE / "results"
CHARTS.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)

TRADING_DAYS = 252
COST_BPS = 10  # one-way cost per unit of turnover (futures/ETF-ish, conservative)
RNG = np.random.default_rng(20261211)

# Chart styling (validated reference palette; gold/silver get semantic-ish slots)
C_GOLD = "#d28e05"
C_SILVER = "#666666"
C_BLUE = "#257de0"
C_ORANGE = "#f47230"
C_GREEN = "#008a17"
C_RED = "#ec4647"
C_VIOLET = "#6a4ce2"
C_GRID = "#e6e6e6"
C_TEXT2 = "#666666"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#bbbbbb", "axes.grid": True, "grid.color": C_GRID,
    "grid.linewidth": 0.8, "axes.titleweight": "bold", "axes.titlesize": 11,
    "legend.frameon": False, "lines.linewidth": 1.4,
})


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def load() -> pd.DataFrame:
    px = pd.read_csv(DATA / "gold_silver_comex_front_month.csv", parse_dates=["date"], index_col="date")
    tb = pd.read_csv(DATA / "fred_dtb3.csv", parse_dates=["observation_date"], index_col="observation_date")
    tb = pd.to_numeric(tb["DTB3"], errors="coerce")
    df = px.copy()
    # T-bill yield known at t (forward-filled, never back-filled)
    df["tbill"] = tb.reindex(df.index, method="ffill").ffill() / 100.0
    df["cash_r"] = df["tbill"].shift(1).fillna(0) / TRADING_DAYS  # accrue yesterday's known rate
    df["rg"] = df["gold"].pct_change()
    df["rs"] = df["silver"].pct_change()
    df["gsr"] = df["gold"] / df["silver"]
    return df.dropna(subset=["rg", "rs"])


# ----------------------------------------------------------------------------
# Signals (strictly causal)
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    sma: int = 200          # gold trend filter length
    mom: int = 63           # gold momentum lookback (~3 months)
    zwin: int = 252         # ratio z-score window
    z_sell: float = 2.0     # sell when ratio z-score < -z_sell (silver ran hot)
    z_entry: float = 1.0    # don't buy while ratio z < -z_entry (already stretched)
    w_gold: float = 0.6     # basket weight in gold (rest silver)
    trend_stop: bool = True # also exit when gold falls below its SMA


def features(df: pd.DataFrame, p: Params) -> pd.DataFrame:
    f = pd.DataFrame(index=df.index)
    sma = df["gold"].rolling(p.sma, min_periods=p.sma).mean()
    mom = df["gold"].pct_change(p.mom)
    f["gold_mom"] = (df["gold"] > sma) & (mom > 0)
    f["gold_above_sma"] = df["gold"] > sma
    lr = np.log(df["gsr"])
    mu = lr.rolling(p.zwin, min_periods=p.zwin).mean()
    sd = lr.rolling(p.zwin, min_periods=p.zwin).std()
    f["z"] = (lr - mu) / sd
    f["ready"] = sma.notna() & mom.notna() & f["z"].notna()
    return f


def run_state_machine(f: pd.DataFrame, p: Params) -> tuple[pd.Series, list, list]:
    """Return target position (1 = in basket, 0 = cash) decided at each close."""
    pos = np.zeros(len(f))
    buys, sells = [], []
    inpos = False
    gm, ab, z, rd = (f["gold_mom"].values, f["gold_above_sma"].values,
                     f["z"].values, f["ready"].values)
    for i in range(len(f)):
        if not rd[i]:
            pos[i] = 0
            continue
        if not inpos:
            if gm[i] and z[i] > -p.z_entry:
                inpos = True
                buys.append(f.index[i])
        else:
            silver_steam = z[i] < -p.z_sell
            trend_broken = p.trend_stop and not ab[i]
            if silver_steam or trend_broken:
                inpos = False
                sells.append((f.index[i], "silver_steam" if silver_steam else "trend_stop"))
        pos[i] = 1.0 if inpos else 0.0
    return pd.Series(pos, index=f.index), buys, sells


def backtest(df: pd.DataFrame, target: pd.Series, w_gold: float) -> pd.Series:
    """Daily net returns. target decided at close t is held over t+1."""
    held = target.shift(1).fillna(0)
    basket = w_gold * df["rg"] + (1 - w_gold) * df["rs"]
    turnover = held.diff().abs().fillna(held.abs())
    return held * basket + (1 - held) * df["cash_r"] - turnover * COST_BPS / 1e4


def stats(r: pd.Series, cash: pd.Series, held: pd.Series | None = None) -> dict:
    r = r.dropna()
    cash = cash.reindex(r.index)
    eq = (1 + r).cumprod()
    yrs = len(r) / TRADING_DAYS
    ex = r - cash
    out = {
        "CAGR": eq.iloc[-1] ** (1 / yrs) - 1,
        "Vol": r.std() * np.sqrt(TRADING_DAYS),
        "Sharpe": ex.mean() / ex.std() * np.sqrt(TRADING_DAYS) if ex.std() > 0 else np.nan,
        "MaxDD": (eq / eq.cummax() - 1).min(),
        "Final x": eq.iloc[-1],
    }
    if held is not None:
        h = held.reindex(r.index)
        out["TimeInMkt"] = h.mean()
        out["Trades"] = int((h.diff() > 0).sum())
    return out


# ----------------------------------------------------------------------------
# Part A: is the premise right? (correlation, cointegration, lead-lag)
# ----------------------------------------------------------------------------
def premise_tests(df: pd.DataFrame) -> dict:
    res = {}
    lg, ls = np.log(df["gold"]), np.log(df["silver"])
    for freq, lab in [("D", "daily"), ("W-FRI", "weekly"), ("ME", "monthly")]:
        g = df["gold"].resample(freq).last() if freq != "D" else df["gold"]
        s = df["silver"].resample(freq).last() if freq != "D" else df["silver"]
        rg, rs = np.log(g).diff().dropna(), np.log(s).diff().dropna()
        beta = np.cov(rs, rg)[0, 1] / np.var(rg, ddof=1)
        res[f"corr_{lab}"] = float(rg.corr(rs))
        res[f"beta_silver_on_gold_{lab}"] = float(beta)
    res["vol_gold_ann"] = float(df["rg"].std() * np.sqrt(TRADING_DAYS))
    res["vol_silver_ann"] = float(df["rs"].std() * np.sqrt(TRADING_DAYS))

    # Cointegration of log prices and stationarity of log ratio, by sub-period
    periods = {"2000-2026": ("2000", "2026"), "2000-2007": ("2000", "2007"),
               "2008-2015": ("2008", "2015"), "2016-2026": ("2016", "2026")}
    coint_rows = []
    for name, (a, b) in periods.items():
        x, y = lg.loc[a:b], ls.loc[a:b]
        eg_p = coint(x, y, trend="c")[1]
        adf_p = adfuller(np.log(df["gsr"].loc[a:b]), autolag="AIC", result_object=False)[1]
        coint_rows.append({"period": name, "EngleGranger_p": eg_p, "ADF_logGSR_p": adf_p,
                           "GSR_min": df["gsr"].loc[a:b].min(), "GSR_max": df["gsr"].loc[a:b].max()})
    res["cointegration"] = coint_rows

    # Granger: does gold lead silver (and vice versa)? daily log returns, 5 lags
    rr = pd.DataFrame({"g": np.log(df["gold"]).diff(), "s": np.log(df["silver"]).diff()}).dropna()
    g2s = grangercausalitytests(rr[["s", "g"]], maxlag=5)
    s2g = grangercausalitytests(rr[["g", "s"]], maxlag=5)
    res["granger_gold_leads_silver_p"] = {str(k): float(v[0]["ssr_ftest"][1]) for k, v in g2s.items()}
    res["granger_silver_leads_gold_p"] = {str(k): float(v[0]["ssr_ftest"][1]) for k, v in s2g.items()}
    return res


def predictive_regressions(df: pd.DataFrame, f: pd.DataFrame, p: Params, h: int = 63) -> list:
    """Do the signals predict FUTURE returns? OLS with Newey-West (HAC, lag=h) s.e."""
    basket = np.log(p.w_gold * df["gold"] / df["gold"].iloc[0] + (1 - p.w_gold) * df["silver"] / df["silver"].iloc[0])
    fwd_basket = basket.shift(-h) - basket                # future, evaluation only
    fwd_dlgsr = np.log(df["gsr"]).shift(-h) - np.log(df["gsr"])
    fwd_silver_vs_gold = (np.log(df["silver"]).shift(-h) - np.log(df["silver"])) - \
                         (np.log(df["gold"]).shift(-h) - np.log(df["gold"]))
    rows = []
    tests = [
        ("fwd 3m basket return ~ gold_momentum(0/1)", fwd_basket, f["gold_mom"].astype(float)),
        ("fwd 3m basket return ~ ratio z", fwd_basket, f["z"]),
        ("fwd 3m silver-minus-gold ~ ratio z", fwd_silver_vs_gold, f["z"]),
        ("fwd 3m change log GSR ~ ratio z", fwd_dlgsr, f["z"]),
    ]
    for name, y, x in tests:
        d = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
        X = sm.add_constant(d["x"])
        m = sm.OLS(d["y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": h})
        rows.append({"test": name, "n_days": len(d), "intercept": m.params["const"], "slope": m.params["x"],
                     "t_stat_NW": m.tvalues["x"], "p_value": m.pvalues["x"], "R2": m.rsquared})
    return rows


def event_study(df: pd.DataFrame, events: list, w_gold: float, horizons=(21, 63, 126)) -> pd.DataFrame:
    basket = np.log(w_gold * df["gold"] / df["gold"].iloc[0] + (1 - w_gold) * df["silver"] / df["silver"].iloc[0])
    lg, ls = np.log(df["gold"]), np.log(df["silver"])
    rows = []
    for h in horizons:
        fb = (basket.shift(-h) - basket)
        fsg = (ls.shift(-h) - ls) - (lg.shift(-h) - lg)
        ev = [d for d in events if d in fb.index and not np.isnan(fb.loc[d])]
        rows.append({"horizon_days": h, "n_events": len(ev),
                     "basket_after_signal": fb.loc[ev].mean() if ev else np.nan,
                     "basket_hit_rate_down": (fb.loc[ev] < 0).mean() if ev else np.nan,
                     "basket_unconditional": fb.mean(),
                     "silver_minus_gold_after_signal": fsg.loc[ev].mean() if ev else np.nan,
                     "silver_minus_gold_unconditional": fsg.mean()})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Null model: random timing with the same in/out spell lengths
# ----------------------------------------------------------------------------
def random_timing_null(df: pd.DataFrame, held: pd.Series, w_gold: float, n=2000) -> np.ndarray:
    h = held.values
    # spell lengths
    spells, cur, run = [], h[0], 0
    for v in h:
        if v == cur:
            run += 1
        else:
            spells.append((cur, run)); cur, run = v, 1
    spells.append((cur, run))
    ins = [l for v, l in spells if v == 1]
    outs = [l for v, l in spells if v == 0]
    basket = (w_gold * df["rg"] + (1 - w_gold) * df["rs"]).values
    cash = df["cash_r"].values
    sharpes = np.empty(n)
    for k in range(n):
        a, b = RNG.permutation(ins), RNG.permutation(outs)
        seq = []
        start_in = RNG.random() < 0.5
        ia = ib = 0
        while len(seq) < len(h) and (ia < len(a) or ib < len(b)):
            if start_in and ia < len(a):
                seq += [1] * a[ia]; ia += 1
            elif ib < len(b):
                seq += [0] * b[ib]; ib += 1
            start_in = not start_in
        x = np.array((seq + [0] * len(h))[: len(h)], dtype=float)
        turn = np.abs(np.diff(np.r_[0, x]))
        r = x * basket + (1 - x) * cash - turn * COST_BPS / 1e4
        ex = r - cash
        sharpes[k] = ex.mean() / ex.std() * np.sqrt(TRADING_DAYS)
    return sharpes


# ----------------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------------
def fmt_dates(ax, major="YS", years=2):
    ax.xaxis.set_major_locator(mdates.YearLocator(years))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def chart_signals(df, f, buys, sells, p, path, start=None, end=None, title_suffix=""):
    d = df.loc[start:end]
    ff = f.loc[start:end]
    b = [x for x in buys if d.index[0] <= x <= d.index[-1]]
    s_steam = [x for x, why in sells if why == "silver_steam" and d.index[0] <= x <= d.index[-1]]
    s_stop = [x for x, why in sells if why == "trend_stop" and d.index[0] <= x <= d.index[-1]]
    fig, axes = plt.subplots(4, 1, figsize=(13, 12), sharex=True,
                             gridspec_kw={"height_ratios": [3, 3, 2.4, 1.6]})
    ax = axes[0]
    ax.plot(d.index, d["gold"], color=C_GOLD, label="Gold (USD/oz)")
    ax.plot(d.index, d["gold"].rolling(p.sma).mean().reindex(d.index) if start is None
            else df["gold"].rolling(p.sma).mean().loc[start:end], color=C_GOLD, lw=0.9, ls="--", alpha=0.7,
            label=f"Gold {p.sma}-day SMA")
    ax.set_yscale("log"); ax.set_title(f"Gold — log scale{title_suffix}")
    ax2 = axes[1]
    ax2.plot(d.index, d["silver"], color=C_SILVER, label="Silver (USD/oz)")
    ax2.set_yscale("log"); ax2.set_title("Silver — log scale")
    for a, col in [(ax, "gold"), (ax2, "silver")]:
        a.scatter(b, d.loc[b, col], marker="^", s=70, color=C_GREEN, edgecolor="white", lw=1, zorder=5, label="BUY (gold momentum)")
        a.scatter(s_steam, d.loc[s_steam, col], marker="v", s=70, color=C_RED, edgecolor="white", lw=1, zorder=5, label="SELL (silver ran hot)")
        a.scatter(s_stop, d.loc[s_stop, col], marker="X", s=55, color=C_VIOLET, edgecolor="white", lw=1, zorder=5, label="SELL (gold trend broke)")
        a.legend(loc="upper left", fontsize=8.5, ncol=2)
    ax3 = axes[2]
    ax3.plot(d.index, d["gsr"], color=C_BLUE, label="Gold/Silver ratio")
    lr = np.log(df["gsr"])
    mu, sd = lr.rolling(p.zwin).mean(), lr.rolling(p.zwin).std()
    lo = np.exp(mu - p.z_sell * sd).loc[d.index]
    m_ = np.exp(mu).loc[d.index]
    ax3.plot(d.index, m_, color=C_TEXT2, lw=0.9, ls="--", label=f"trailing {p.zwin}d mean")
    ax3.plot(d.index, lo, color=C_RED, lw=0.9, ls=":", label=f"sell line (mean − {p.z_sell}σ)")
    ax3.scatter(b, d.loc[b, "gsr"], marker="^", s=55, color=C_GREEN, edgecolor="white", zorder=5)
    ax3.scatter(s_steam, d.loc[s_steam, "gsr"], marker="v", s=55, color=C_RED, edgecolor="white", zorder=5)
    ax3.scatter(s_stop, d.loc[s_stop, "gsr"], marker="X", s=45, color=C_VIOLET, edgecolor="white", zorder=5)
    ax3.set_title("Gold/Silver ratio (oz of silver per oz of gold) — lower = silver outperforming")
    ax3.legend(loc="upper left", fontsize=8.5, ncol=3)
    ax4 = axes[3]
    pos = f["ready"].loc[d.index]
    held = (run_state_machine(f, p)[0]).loc[d.index]
    ax4.fill_between(d.index, 0, held, step="post", color=C_GREEN, alpha=0.25, lw=0)
    ax4.plot(d.index, ff["z"], color=C_BLUE, lw=1)
    ax4.axhline(-p.z_sell, color=C_RED, lw=0.9, ls=":")
    ax4.axhline(0, color="#999", lw=0.7)
    ax4.set_title(f"Ratio z-score ({p.zwin}d, causal); shaded = strategy holding the basket")
    ax4.set_ylim(-4.5, 4.5)
    fmt_dates(ax4, years=2 if start is None else 1)
    if start is not None:
        ax4.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
        ax4.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.tight_layout()
    fig.savefig(path); plt.close(fig)


def chart_corr(df, path):
    lg, ls = np.log(df["gold"]).diff(), np.log(df["silver"]).diff()
    wk_g = np.log(df["gold"].resample("W-FRI").last()).diff()
    wk_s = np.log(df["silver"].resample("W-FRI").last()).diff()
    corr = wk_g.rolling(52).corr(wk_s)
    beta = wk_s.rolling(52).cov(wk_g) / wk_g.rolling(52).var()
    fig, axes = plt.subplots(2, 1, figsize=(13, 6.5), sharex=True)
    axes[0].plot(corr.index, corr, color=C_BLUE)
    axes[0].axhline(corr.mean(), color=C_TEXT2, ls="--", lw=0.9)
    axes[0].text(corr.index[30], corr.mean() + 0.03, f"avg {corr.mean():.2f}", color=C_TEXT2, fontsize=9)
    axes[0].set_title("Rolling 52-week correlation of weekly returns: gold vs silver"); axes[0].set_ylim(0, 1)
    axes[1].plot(beta.index, beta, color=C_ORANGE)
    axes[1].axhline(1, color=C_TEXT2, ls=":", lw=0.9)
    axes[1].set_title("Rolling 52-week beta of silver to gold (silver % move per 1% gold move)")
    fmt_dates(axes[1])
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def chart_equity(curves: dict, path, title):
    fig, ax = plt.subplots(figsize=(13, 5.5))
    cmap = {"Strategy:": C_GREEN, "Strategy (pure)": C_BLUE, "Gold-trend": C_ORANGE,
            "Buy & hold gold": C_GOLD, "Buy & hold silver": C_SILVER, "Buy & hold 60/40": C_VIOLET}
    for name, r in curves.items():
        c = next(v for k, v in cmap.items() if name.startswith(k))
        eq = (1 + r).cumprod()
        lw = 2.2 if name.startswith("Strategy") else 1.3
        ax.plot(eq.index, eq, color=c, lw=lw, label=name)
        ax.text(eq.index[-1], eq.iloc[-1], f"  {eq.iloc[-1]:.1f}x", color=c, va="center", fontsize=8.5)
    ax.set_yscale("log"); ax.set_title(title); ax.legend(loc="upper left", fontsize=9)
    fmt_dates(ax)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def chart_grid(grid: pd.DataFrame, bench: dict, path):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    ax = axes[0]
    ax.hist(grid["Sharpe"], bins=30, color=C_BLUE, alpha=0.85, edgecolor="white")
    for name, val, c in [("Buy&hold basket", bench["bh"], C_GOLD), ("Gold-trend only", bench["trend"], C_ORANGE)]:
        ax.axvline(val, color=c, lw=2); ax.text(val, ax.get_ylim()[1] * 0.92, f" {name}\n {val:.2f}", color=c, fontsize=8.5)
    ax.set_title(f"Sharpe of all {len(grid)} rule variants (full period)"); ax.set_xlabel("Sharpe (excess of T-bills)")
    ax = axes[1]
    ax.hist(grid["MaxDD"] * 100, bins=30, color=C_VIOLET, alpha=0.85, edgecolor="white")
    ax.axvline(bench["bh_dd"] * 100, color=C_GOLD, lw=2); ax.text(bench["bh_dd"] * 100, ax.get_ylim()[1] * 0.92, " Buy&hold\n basket", color=C_GOLD, fontsize=8.5)
    ax.set_title("Max drawdown of all rule variants (%)"); ax.set_xlabel("Max drawdown %")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def chart_null(null, actual, trend, path):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.hist(null, bins=50, color="#bbbbbb", edgecolor="white")
    ax.axvline(actual, color=C_GREEN, lw=2.2)
    ax.text(actual, ax.get_ylim()[1] * 0.9, f" Strategy {actual:.2f}\n pctile {np.mean(null < actual)*100:.0f}%", color=C_GREEN, fontsize=9)
    ax.axvline(trend, color=C_ORANGE, lw=1.6, ls="--")
    ax.text(trend, ax.get_ylim()[1] * 0.6, f" Gold-trend only {trend:.2f}", color=C_ORANGE, fontsize=9)
    ax.set_title("Is the timing better than luck? Sharpe of 2,000 random-timing strategies\n(same number & lengths of holding periods, shuffled)")
    ax.set_xlabel("Sharpe (excess of T-bills)")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    df = load()
    out = {"data": {"start": str(df.index[0].date()), "end": str(df.index[-1].date()), "n_days": len(df)}}

    # --- A. premise
    out["premise"] = premise_tests(df)
    chart_corr(df, CHARTS / "02_correlation_beta.png")

    # --- B. base strategy (a-priori parameters)
    p = Params()
    f = features(df, p)
    target, buys, sells = run_state_machine(f, p)
    r_strat = backtest(df, target, p.w_gold)
    held = target.shift(1).fillna(0)

    start = f.index[f["ready"]][0]  # evaluate everything from the first date the signal could exist
    sl = slice(start, None)
    basket_r = p.w_gold * df["rg"] + (1 - p.w_gold) * df["rs"]
    # gold-trend-only: in basket when gold_mom, else cash (isolates the ratio's contribution)
    trend_target = (f["gold_mom"] & f["ready"]).astype(float)
    r_trend = backtest(df, trend_target, p.w_gold)
    # user rule WITHOUT trend stop (pure "sell only when silver runs hot")
    p_pure = Params(trend_stop=False)
    t_pure, b_pure, s_pure = run_state_machine(f, p_pure)
    r_pure = backtest(df, t_pure, p.w_gold)

    curves = {
        "Strategy: buy on gold momentum, sell on silver-steam OR trend break": r_strat.loc[sl],
        "Strategy (pure): sell ONLY on silver-steam": r_pure.loc[sl],
        "Gold-trend only (no ratio rule)": r_trend.loc[sl],
        "Buy & hold gold": df["rg"].loc[sl],
        "Buy & hold silver": df["rs"].loc[sl],
        "Buy & hold 60/40 gold/silver": basket_r.loc[sl],
    }
    helds = {"Strategy: buy on gold momentum, sell on silver-steam OR trend break": held,
             "Strategy (pure): sell ONLY on silver-steam": t_pure.shift(1).fillna(0),
             "Gold-trend only (no ratio rule)": trend_target.shift(1).fillna(0)}
    perf = pd.DataFrame({k: stats(v, df["cash_r"], helds.get(k)) for k, v in curves.items()}).T
    out["performance_full"] = perf.reset_index().rename(columns={"index": "strategy"}).to_dict("records")
    chart_equity(curves, CHARTS / "03_equity_curves.png",
                 f"Growth of $1 (log scale), {start.date()} → {df.index[-1].date()}, after {COST_BPS} bp costs; cash earns T-bills")

    # sub-period performance
    sub = []
    for a, b in [("2001", "2007"), ("2008", "2012"), ("2013", "2019"), ("2020", "2026")]:
        for k in ["Strategy: buy on gold momentum, sell on silver-steam OR trend break",
                  "Gold-trend only (no ratio rule)", "Buy & hold 60/40 gold/silver", "Buy & hold gold"]:
            s = stats(curves[k].loc[a:b], df["cash_r"])
            sub.append({"period": f"{a}-{b}", "strategy": k, **s})
    out["performance_subperiods"] = sub

    # signal charts
    chart_signals(df, f, buys, sells, p, CHARTS / "01_signals_full.png", title_suffix=" (full history)")
    chart_signals(df, f, buys, sells, p, CHARTS / "04_signals_2024_2026.png", start="2024-01-01", title_suffix=" (zoom 2024–2026)")
    chart_signals(df, f, buys, sells, p, CHARTS / "05_signals_2009_2012.png", start="2009-01-01", end="2012-12-31", title_suffix=" (zoom 2009–2012 silver bubble)")

    out["signals"] = {"buys": [str(x.date()) for x in buys],
                      "sells": [{"date": str(x.date()), "reason": why} for x, why in sells]}

    # --- C. do signals predict anything?
    out["predictive_regressions"] = predictive_regressions(df, f, p)
    # sell-signal event study: every first day z crosses below -z_sell (independent of position)
    cross = (f["z"] < -p.z_sell) & ~(f["z"].shift(1) < -p.z_sell)
    events = list(f.index[cross & f["ready"]])
    ev = event_study(df, events, p.w_gold)
    out["event_study_silver_steam"] = ev.to_dict("records")
    cross_b = f["gold_mom"] & ~f["gold_mom"].shift(1, fill_value=False) & f["ready"]
    ev_b = event_study(df, list(f.index[cross_b]), p.w_gold)
    out["event_study_gold_momentum_on"] = ev_b.to_dict("records")

    # --- D. random timing null
    null = random_timing_null(df.loc[sl], held.loc[sl], p.w_gold)
    actual = perf.loc["Strategy: buy on gold momentum, sell on silver-steam OR trend break", "Sharpe"]
    out["random_null"] = {"strategy_sharpe": actual, "null_mean": float(null.mean()),
                          "null_p95": float(np.percentile(null, 95)),
                          "pctile_of_strategy": float(np.mean(null < actual))}
    chart_null(null, actual, perf.loc["Gold-trend only (no ratio rule)", "Sharpe"], CHARTS / "07_random_timing_null.png")

    # --- E. robustness grid + walk-forward
    grid_rows = []
    combos = list(itertools.product([100, 150, 200, 250], [126, 252, 504], [1.5, 2.0, 2.5],
                                    [0.5, 0.6, 0.8], [True, False]))
    common_start = None
    feats = {}
    for sma, zwin, zs, wg, ts in combos:
        q = Params(sma=sma, zwin=zwin, z_sell=zs, w_gold=wg, trend_stop=ts)
        key = (sma, zwin)
        if key not in feats:
            feats[key] = features(df, q)
        ff = feats[key]
        tg, _, _ = run_state_machine(ff, q)
        r = backtest(df, tg, wg)
        grid_rows.append({**asdict(q), "r": r})
    # common evaluation window = latest warm-up across grid (504d z + 250d sma)
    common_start = max(feats[k].index[feats[k]["ready"]][0] for k in feats)
    for row in grid_rows:
        r = row["r"]
        row.update({k: v for k, v in stats(r.loc[common_start:], df["cash_r"]).items()})
        row["Sharpe_IS_2000_2012"] = stats(r.loc[common_start:"2012"], df["cash_r"])["Sharpe"]
        row["Sharpe_OOS_2013_2026"] = stats(r.loc["2013":], df["cash_r"])["Sharpe"]
    grid = pd.DataFrame([{k: v for k, v in rr.items() if k != "r"} for rr in grid_rows])
    bh_c = stats(basket_r.loc[common_start:], df["cash_r"])
    tr_c = stats(r_trend.loc[common_start:], df["cash_r"])
    bh_by_w = {w: stats((w * df["rg"] + (1 - w) * df["rs"]).loc[common_start:], df["cash_r"])["Sharpe"] for w in [0.5, 0.6, 0.8]}
    grid["Sharpe_minus_BH_same_weights"] = grid.apply(lambda x: x["Sharpe"] - bh_by_w[x["w_gold"]], axis=1)
    grid.to_csv(RESULTS / "grid_results.csv", index=False)
    chart_grid(grid, {"bh": bh_c["Sharpe"], "trend": tr_c["Sharpe"], "bh_dd": bh_c["MaxDD"]}, CHARTS / "06_parameter_robustness.png")

    # walk-forward: choose best IS variant, report its OOS rank
    best = grid.sort_values("Sharpe_IS_2000_2012", ascending=False).iloc[0]
    oos_rank = (grid["Sharpe_OOS_2013_2026"] > best["Sharpe_OOS_2013_2026"]).mean()
    oos_bh = stats(basket_r.loc["2013":], df["cash_r"])["Sharpe"]
    oos_trend = stats(r_trend.loc["2013":], df["cash_r"])["Sharpe"]
    out["grid_summary"] = {
        "n_variants": len(grid), "eval_start": str(common_start.date()),
        "sharpe_median": grid["Sharpe"].median(), "sharpe_min": grid["Sharpe"].min(), "sharpe_max": grid["Sharpe"].max(),
        "share_beating_BH_same_weights_sharpe": float((grid["Sharpe_minus_BH_same_weights"] > 0).mean()),
        "share_beating_gold_trend_only_sharpe": float((grid["Sharpe"] > tr_c["Sharpe"]).mean()),
        "share_with_smaller_maxDD_than_BH": float((grid["MaxDD"] > bh_c["MaxDD"]).mean()),
        "share_higher_CAGR_than_BH": float((grid["CAGR"] > bh_c["CAGR"]).mean()),
        "BH_gold": stats(df["rg"].loc[common_start:], df["cash_r"]),
        "share_beating_BH_gold_sharpe": float((grid["Sharpe"] > stats(df["rg"].loc[common_start:], df["cash_r"])["Sharpe"]).mean()),
        "BH_basket_60_40": bh_c, "gold_trend_only": tr_c,
        "trend_stop_true_median_sharpe": grid.loc[grid.trend_stop, "Sharpe"].median(),
        "trend_stop_false_median_sharpe": grid.loc[~grid.trend_stop, "Sharpe"].median(),
        "median_sharpe_by_z_sell": {str(k): v for k, v in grid.groupby("z_sell")["Sharpe"].median().items()},
        "walk_forward": {"best_IS_params": {k: best[k] for k in ["sma", "zwin", "z_sell", "w_gold", "trend_stop"]},
                         "best_IS_sharpe": best["Sharpe_IS_2000_2012"], "its_OOS_sharpe": best["Sharpe_OOS_2013_2026"],
                         "share_of_variants_beating_it_OOS": oos_rank,
                         "OOS_BH_basket_sharpe": oos_bh, "OOS_gold_trend_only_sharpe": oos_trend,
                         "OOS_median_variant_sharpe": grid["Sharpe_OOS_2013_2026"].median(),
                         "IS_OOS_rank_correlation": grid["Sharpe_IS_2000_2012"].corr(grid["Sharpe_OOS_2013_2026"], method="spearman")},
    }

    # trade log for base strategy
    trades = []
    for bdt in buys:
        sd = next(((d, w) for d, w in sells if d > bdt), (None, "open"))
        e = sd[0] or df.index[-1]
        rr = (1 + r_strat.loc[bdt:e].iloc[1:]).prod() - 1
        trades.append({"buy": str(bdt.date()), "sell": str(e.date()) if sd[0] else "open", "reason": sd[1],
                       "days": int((e - bdt).days), "gold_in": df.loc[bdt, "gold"], "silver_in": df.loc[bdt, "silver"],
                       "gold_out": df.loc[e, "gold"], "silver_out": df.loc[e, "silver"], "GSR_in": df.loc[bdt, "gsr"],
                       "GSR_out": df.loc[e, "gsr"], "net_return": rr})
    tl = pd.DataFrame(trades)
    tl.to_csv(RESULTS / "trade_log.csv", index=False, float_format="%.4f")
    out["trade_summary"] = {"n": len(tl), "win_rate": float((tl.net_return > 0).mean()),
                            "avg": float(tl.net_return.mean()), "median": float(tl.net_return.median()),
                            "by_reason": tl.groupby("reason")["net_return"].agg(["count", "mean", "median"]).to_dict("index")}

    with open(RESULTS / "summary.json", "w") as fh:
        json.dump(out, fh, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o))
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(perf.round(3))
    print(pd.DataFrame(sub).round(3).to_string())
    print(json.dumps({k: out[k] for k in ["premise", "predictive_regressions", "event_study_silver_steam",
                                          "event_study_gold_momentum_on", "random_null", "grid_summary", "trade_summary"]},
                     indent=1, default=float))
    print(tl.round(3).to_string())


if __name__ == "__main__":
    main()
