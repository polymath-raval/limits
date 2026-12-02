"""Core simulation: a lump-sum portfolio of indices, rebalanced only when drift
exceeds an absolute tolerance band, with a flat tax on realized gains.

Mechanics
---------
* The portfolio holds *units* of each index (bought at the index level), so it
  grows exactly with the index between trades. With TRI data, dividends are
  reinvested inside the index.
* Cost basis is tracked per asset with the *average cost* method. Selling X
  rupees of an asset realizes ``X * (1 - basis / market_value)`` of gain.
* On each check date, if any asset's weight differs from its target by more
  than ``band`` (absolute, e.g. 0.10 = 10 percentage points), the whole
  portfolio is reset to the target weights.
* Tax = ``max(0, sum of rate_i * realized gain_i)`` for that rebalance, where
  rate_i is ``tax_rate`` or, if given, the asset's entry in ``asset_tax``
  (e.g. debt funds taxed at the income-tax slab rate). Losses in one asset
  offset gains in another within the same rebalance; there is no carry-forward. Tax and trading costs are paid out of the portfolio, so the
  post-trade portfolio is smaller and sits exactly on target weights.
* At the end, a *liquidation value* is also reported: what you'd keep after
  selling everything and paying the same flat tax on all unrealized gains.
  This keeps the comparison with buy-and-hold fair (buy-and-hold defers tax,
  it doesn't avoid it).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd

CheckFreq = Literal["daily", "weekly", "monthly", "quarterly", "yearly"]


@dataclass(frozen=True)
class SimConfig:
    weights: tuple[float, ...]
    band: float | None = 0.10          # absolute drift tolerance; None = never rebalance
    tax_rate: float = 0.125            # flat tax on net realized gains per rebalance
    initial: float = 100_000.0
    cost_rate: float = 0.0             # trading cost as fraction of traded value (both sides)
    check: CheckFreq = "daily"         # how often drift is checked
    calendar: Literal["annual"] | None = None  # rebalance every year regardless of drift
    asset_tax: tuple[float, ...] | None = None  # per-asset tax rates; overrides tax_rate
    topup: float | None = None         # rebalance by adding new money instead of selling: the most new money per
                                       # rebalance as a fraction of the portfolio (math.inf = no limit); anything
                                       # still off target after that is sold back as usual. None = sell only.
    label: str = ""

    @property
    def rates(self) -> np.ndarray:
        if self.asset_tax is None:
            return np.full(len(self.weights), self.tax_rate)
        return np.asarray(self.asset_tax, dtype=float)

    def __post_init__(self):
        w = np.asarray(self.weights, dtype=float)
        if (w < 0).any() or not np.isclose(w.sum(), 1.0, atol=1e-6):
            raise ValueError(f"weights must be non-negative and sum to 1, got {self.weights}")
        if self.band is not None and self.band <= 0:
            raise ValueError("band must be positive or None")
        if not 0 <= self.tax_rate < 1:
            raise ValueError("tax_rate must be in [0, 1)")
        if self.topup is not None and self.topup <= 0:
            raise ValueError("topup must be positive (math.inf for no limit) or None")
        if self.asset_tax is not None and (len(self.asset_tax) != len(self.weights)
                                           or not all(0 <= r < 1 for r in self.asset_tax)):
            raise ValueError("asset_tax needs one rate in [0, 1) per asset")


@dataclass
class RebalanceEvent:
    date: pd.Timestamp
    value_before: float
    weights_before: np.ndarray
    trades: np.ndarray          # +buy / -sell, rupees
    realized_gain: float
    tax: float
    cost: float
    trigger: str
    cash: float = 0.0           # new money added at this rebalance (top-up mode)


@dataclass
class SimResult:
    config: SimConfig
    assets: list[str]
    values: pd.Series                   # portfolio value per date
    weights: pd.DataFrame               # weight of each asset per date (pre-trade)
    events: list[RebalanceEvent] = field(default_factory=list)
    final_basis: np.ndarray | None = None
    final_holdings: np.ndarray | None = None   # rupee value of each asset after the last day's trades
    flows: list = field(default_factory=list)  # (date, amount): money put in is negative
    nav: pd.Series | None = None               # value per unit: growth with new money taken out (for drawdowns)

    @property
    def invested(self) -> float:
        return float(-sum(a for _, a in self.flows))

    @property
    def new_money(self) -> float:
        return self.invested - self.config.initial

    @property
    def xirr(self) -> float:
        """Money-weighted return a year, after tax if sold at the end (equals the CAGR without new money)."""
        from .flows import xirr
        return xirr(self.flows + [(self.values.index[-1], self.liquidation_value)])

    @property
    def total_tax(self) -> float:
        return float(sum(e.tax for e in self.events))

    @property
    def total_cost(self) -> float:
        return float(sum(e.cost for e in self.events))

    @property
    def final_value(self) -> float:
        return float(self.values.iloc[-1])

    @property
    def liquidation_value(self) -> float:
        """Final value after selling everything and paying tax on unrealized gains."""
        unrealized = self.final_holdings - self.final_basis
        return self.final_value - max(0.0, float((self.config.rates * unrealized).sum()))


def _check_mask(index: pd.DatetimeIndex, freq: CheckFreq) -> np.ndarray:
    """True on the last trading day of each period (or every day)."""
    if freq == "daily":
        return np.ones(len(index), dtype=bool)
    key = index.to_period({"weekly": "W", "monthly": "M", "quarterly": "Q", "yearly": "Y"}[freq])
    s = pd.Series(key, index=index)
    return (s != s.shift(-1)).to_numpy()


def _rebalance(values: np.ndarray, basis: np.ndarray, target: np.ndarray,
               tax_rate, cost_rate: float):
    """Return (new_values, new_basis, trades, realized_gain, tax, cost).

    Solves the fixed point: post-trade total = pre-trade total - tax - cost,
    where tax and cost themselves depend on the trades.
    """
    total = values.sum()
    gain_frac = np.where(values > 0, 1.0 - basis / np.where(values > 0, values, 1.0), 0.0)
    leak = 0.0
    for _ in range(50):
        new_values = target * (total - leak)
        trades = new_values - values
        sells = np.clip(-trades, 0, None)
        gains = sells * gain_frac
        realized = float(gains.sum())
        tax = max(0.0, float((np.broadcast_to(tax_rate, gains.shape) * gains).sum()))
        cost = cost_rate * float(np.abs(trades).sum())
        new_leak = tax + cost
        if abs(new_leak - leak) < 1e-9:
            break
        leak = new_leak
    leak = tax + cost
    new_values = target * (total - leak)
    trades = new_values - values
    sells = np.clip(-trades, 0, None)
    buys = np.clip(trades, 0, None)
    # average-cost basis: selling a fraction f of a holding removes f of its basis
    sell_frac = np.where(values > 0, sells / np.where(values > 0, values, 1.0), 0.0)
    new_basis = basis * (1 - sell_frac) + buys
    return new_values, new_basis, trades, realized, tax, cost


def _topup(values: np.ndarray, basis: np.ndarray, target: np.ndarray, cap_cash: float, cost_rate: float):
    """Add new money to underweight assets so that, with no selling, every asset is back at target.

    Returns (new_values, new_basis, cash, trades, full). If that needs more than ``cap_cash``, only ``cap_cash`` is
    added (to the assets furthest below target) and ``full`` is False: the caller sells back the rest as usual.
    """
    total = values.sum()
    pos = target > 0
    need_total = float((values[pos] / target[pos]).max())
    need = max(0.0, need_total - total)
    if need <= cap_cash + 1e-9:
        new_values = target * need_total
        trades = new_values - values
        cost = cost_rate * float(trades.clip(min=0).sum())
        return new_values, basis + trades, need + cost, trades, True
    cash = cap_cash
    gap = np.clip(target * (total + cash) - values, 0, None)
    alloc = gap / gap.sum() * cash if gap.sum() >= cash else gap + target * (cash - gap.sum())
    cost = cost_rate * float(alloc.sum())
    return values + alloc, basis + alloc, cash + cost, alloc, False


def simulate(prices: pd.DataFrame, cfg: SimConfig, contributions: dict | None = None) -> SimResult:
    """Run one strategy over ``prices`` (DatetimeIndex x assets, index levels).

    contributions: optional {date: rupees} of extra money invested at target weights on those dates (used to give
    a comparison strategy the same new money as a top-up strategy).
    """
    if prices.shape[1] != len(cfg.weights):
        raise ValueError(f"{prices.shape[1]} price columns but {len(cfg.weights)} weights")
    px = prices.to_numpy(dtype=float)
    if np.isnan(px).any() or (px <= 0).any():
        raise ValueError("prices must be positive and contain no gaps")
    idx = prices.index
    target = np.asarray(cfg.weights, dtype=float)

    values = target * cfg.initial
    basis = values.copy()
    units = values / px[0]

    check = _check_mask(idx, cfg.check)
    years = idx.year.to_numpy()
    flows = [(idx[0], -float(cfg.initial))]
    contrib = {pd.Timestamp(d): float(a) for d, a in (contributions or {}).items()}
    nav_units = float(cfg.initial)                   # units of a fund priced at 1.0 on day one
    out_nav = np.empty(len(idx))

    out_val = np.empty(len(idx))
    out_w = np.empty((len(idx), len(target)))
    events: list[RebalanceEvent] = []

    for t in range(len(idx)):
        values = units * px[t]
        total = values.sum()
        add = contrib.get(idx[t], 0.0) if t > 0 else 0.0
        if add > 0:
            nav_units += add / (total / nav_units)
            values = values + target * add
            basis = basis + target * add
            units = values / px[t]
            total = values.sum()
            flows.append((idx[t], -add))
        w = values / total
        out_w[t] = w

        trigger = None
        if t > 0:
            if cfg.calendar == "annual" and years[t] != years[t - 1]:
                trigger = "annual"
            elif cfg.band is not None and check[t] and np.abs(w - target).max() > cfg.band + 1e-12:
                i = int(np.abs(w - target).argmax())
                trigger = f"{prices.columns[i]} at {w[i]:.1%} (target {target[i]:.0%})"

        if trigger:
            cash, trades0 = 0.0, np.zeros(len(target))
            full = False
            if cfg.topup is not None:
                nav_before = total / nav_units
                values, basis, cash, trades0, full = _topup(values, basis, target, cfg.topup * total, cfg.cost_rate)
                nav_units += cash / nav_before
                flows.append((idx[t], -cash))
            if full:
                new_values, trades, realized, tax, cost = values, trades0, 0.0, 0.0, cfg.cost_rate * float(trades0.sum())
            else:
                new_values, basis, trades, realized, tax, cost = _rebalance(
                    values, basis, target, cfg.rates, cfg.cost_rate)
                trades = trades + trades0
            events.append(RebalanceEvent(idx[t], float(total), w.copy(), trades,
                                         realized, tax, cost, trigger, cash))
            units = new_values / px[t]
            total = new_values.sum()
        out_val[t] = total
        out_nav[t] = total / nav_units

    return SimResult(
        config=cfg,
        assets=list(prices.columns),
        values=pd.Series(out_val, index=idx, name=cfg.label or "portfolio"),
        weights=pd.DataFrame(out_w, index=idx, columns=prices.columns),
        events=events,
        final_basis=basis,
        final_holdings=units * px[-1],
        flows=flows,
        nav=pd.Series(out_nav, index=idx),
    )
