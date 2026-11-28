"""Performance statistics for a value series."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .engine import SimConfig, SimResult, simulate


def years_between(index: pd.DatetimeIndex) -> float:
    return (index[-1] - index[0]).days / 365.25


def cagr(start: float, end: float, years: float) -> float:
    return (end / start) ** (1 / years) - 1 if years > 0 else float("nan")


def max_drawdown(values: pd.Series) -> tuple[float, pd.Timestamp, pd.Timestamp]:
    """Largest peak-to-trough fall, with peak and trough dates."""
    peak = values.cummax()
    dd = values / peak - 1
    trough = dd.idxmin()
    peak_date = values.loc[:trough].idxmax()
    return float(dd.min()), peak_date, trough


def annual_vol(values: pd.Series) -> float:
    r = values.pct_change().dropna()
    per_year = len(r) / max(years_between(values.index), 1e-9)
    return float(r.std() * np.sqrt(per_year))


def calendar_returns(values: pd.Series) -> pd.Series:
    yearly = values.groupby(values.index.year).last()
    first = values.iloc[0]
    prev = yearly.shift(1)
    prev.iloc[0] = first
    return yearly / prev - 1


def summarize(res: SimResult) -> dict:
    v = res.values
    yrs = years_between(v.index)
    mdd, peak, trough = max_drawdown(v)
    cal = calendar_returns(v)
    init = res.config.initial
    return {
        "strategy": res.config.label,
        "final_value": res.final_value,
        "after_tax_if_sold": res.liquidation_value,
        "cagr": cagr(init, res.final_value, yrs),
        "after_tax_cagr": cagr(init, res.liquidation_value, yrs),
        "max_drawdown": mdd,
        "drawdown_peak": peak.date(),
        "drawdown_trough": trough.date(),
        "volatility": annual_vol(v),
        "worst_year": float(cal.min()),
        "best_year": float(cal.max()),
        "rebalances": len(res.events),
        "tax_paid": res.total_tax,
        "costs_paid": res.total_cost,
    }


def rolling_cagr(prices: pd.DataFrame, cfg: SimConfig, years: int) -> pd.Series:
    """After-tax-if-sold CAGR of a fresh investment started on the first trading
    day of every month and held ``years`` years (rebalancing restarts per window)."""
    starts = prices.groupby(prices.index.to_period("M")).head(1).index
    out = {}
    for s in starts:
        end = s + pd.DateOffset(years=years)
        if end > prices.index[-1]:
            break
        win = prices.loc[s:end]
        r = simulate(win, cfg)
        out[s] = cagr(cfg.initial, r.liquidation_value, years_between(win.index))
    return pd.Series(out, name=cfg.label or "portfolio")
