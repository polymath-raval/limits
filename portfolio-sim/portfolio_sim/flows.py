"""Cash-flow simulation with FIFO tax lots and current Indian capital-gains rules.

Designed for monthly data (one row per month-end): contributions happen on each row, the drift check and the
financial-year tax settlement use the December and March rows.

Contributions
  initial  lump sum on the first row
  sip      amount added on every row except the last (the last row is the sale)
  sip_months  if set, the SIP runs only on the first `sip_months` rows (row 0 included, alongside the lump sum):
           a lump sum now plus the rest staggered over a period
  contrib  "prorata"     buy every asset at its target weight
           "underweight" send new money to assets below target first (rebalancing without selling)

Rebalancing (selling)
  band + check   sell/buy back to target when any asset is more than `band` off target on a check row
                 (check: "yearly" = December rows, "quarterly", "monthly")
  calendar       "annual": always rebalance on December rows
  neither        never sell

Tax (current rules, applied to the whole period; the 2024 Budget rates)
  asset class "eq"   (Indian equity fund)   held > 365 days: 12.5% above a shared ₹1.25 lakh/FY exemption;
                                             otherwise 20%
  asset class "gold" (gold ETF)              held > 365 days: 12.5%; otherwise the slab rate
  asset class "intl" (international FoF)     held > 730 days: 12.5%; otherwise the slab rate
  Losses: short-term losses offset any gains (short-term first), long-term losses only long-term gains, within
  the financial year (April–March). With carry_forward=True, losses left over carry forward up to 8 financial
  years (short-term ones against any later gains, long-term ones against long-term gains only); otherwise they lapse.
  cess: health & education cess on the tax (0.04 under current rules; off by default). Units are sold
  first-in-first-out.
  Tax is paid from the investor's pocket at each financial-year end (not from the portfolio) and appears as a
  cash outflow in the XIRR.

Harvesting
  harvest=True   on each March row, sell and immediately rebuy Indian-equity lots held > 365 days until the
                 year's long-term gains reach the exemption, so future tax is lower (basis steps up).

The final row sells everything; that sale's tax is added to the final financial year.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd

ST_EQ, LT, LT_EXEMPT = 0.20, 0.125, 125_000.0
HOLD_DAYS = {"eq": 365, "gold": 365, "intl": 730, "debt": 10**9}   # debt funds (since Apr 2023): slab rate at any holding period


@dataclass(frozen=True)
class FlowConfig:
    weights: tuple[float, ...]
    classes: tuple[str, ...]                 # "eq" | "gold" | "intl" per asset
    initial: float = 0.0
    sip: float = 25_000.0
    contrib: str = "prorata"                 # "prorata" | "underweight"
    band: float | None = None
    check: str = "yearly"                    # "yearly" | "quarterly" | "monthly"
    calendar: str | None = None              # "annual" or None
    harvest: bool = False
    slab: float = 0.30
    exemption: float = LT_EXEMPT
    st_eq: float = ST_EQ                     # short-term rate on Indian equity
    lt: float = LT                           # long-term rate (all classes)
    sip_months: int | None = None            # SIP only on the first N rows (None: every row but the last)
    cess: float = 0.0                        # e.g. 0.04: health & education cess on top of the tax
    carry_forward: bool = False              # carry unused capital losses forward (8 financial years)
    flat: bool = False                       # True: ignore holding periods, every gain taxed at `lt`, no exemption
    on_target_change: bool = False           # with a schedule: also rebalance (any month) whenever the target changes
    withdraw: float = 0.0                    # yearly withdrawal as a share of the portfolio's value (0.01 = 1%)
    withdraw_fixed: float = 0.0              # or a fixed yearly amount in rupees (grown by withdraw_growth each year)
    withdraw_growth: float = 0.0             # yearly increase of the fixed amount (e.g. 0.06 for inflation)
    withdraw_month: int = 4                  # month of the yearly withdrawal (April: start of the financial year)
    label: str = ""

    def __post_init__(self):
        w = np.asarray(self.weights, float)
        if len(self.weights) != len(self.classes) or (w < 0).any() or not np.isclose(w.sum(), 1.0, atol=1e-6):
            raise ValueError("weights must be non-negative, sum to 1 and match classes")
        if any(c not in HOLD_DAYS for c in self.classes):
            raise ValueError(f"classes must be among {list(HOLD_DAYS)}")
        if self.contrib not in ("prorata", "underweight"):
            raise ValueError("contrib must be 'prorata' or 'underweight'")


@dataclass
class FlowResult:
    config: FlowConfig
    dates: pd.DatetimeIndex
    values: pd.Series               # portfolio value after each row's trades
    nav: pd.Series                  # value per unit (time-weighted, ignores the size of contributions)
    flows: list                     # (date, amount): negative = investor pays (SIP, tax), positive = receives
    invested: float
    tax_by_fy: dict = field(default_factory=dict)
    trades: int = 0                 # rebalancing events (not SIP purchases)
    harvested: float = 0.0          # gains realised by harvesting
    final_value: float = 0.0        # before final sale
    final_after_tax: float = 0.0
    final_tax: float = 0.0
    gains: dict = field(default_factory=dict)       # lifetime realised gains by bucket (eq_st, eq_lt, slab_st, oth_lt)
    weights: pd.DataFrame | None = None   # each asset's share after the row's trades
    withdrawn: float = 0.0          # total taken out by yearly withdrawals

    @property
    def total_tax(self) -> float:
        return float(sum(self.tax_by_fy.values()))

    @property
    def xirr(self) -> float:
        return xirr(self.flows)

    @property
    def max_drawdown(self) -> float:
        n = self.nav
        return float((n / n.cummax() - 1).min())


def xirr(flows: list) -> float:
    """Annualised internal rate of return of dated cash flows (bisection on NPV)."""
    if not flows:
        return float("nan")
    t0 = flows[0][0]
    t = np.array([(d - t0).days / 365.25 for d, _ in flows])
    a = np.array([x for _, x in flows], float)

    def npv(r):
        return float((a / (1 + r) ** t).sum())

    lo, hi = -0.99, 10.0
    if npv(lo) * npv(hi) > 0:
        return float("nan")
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def fy_of(d: pd.Timestamp) -> int:
    """Indian financial year label: FY ending March 2026 -> 2026."""
    return d.year + 1 if d.month >= 4 else d.year


class _Book:
    """FIFO lots per asset and the current financial year's realised gains."""

    def __init__(self, classes):
        self.classes = classes
        self.lots = [[] for _ in classes]          # each lot: [buy_date, units, cost_per_unit]
        self.realised = self._empty()
        self.lifetime = self._empty()             # gains booked per bucket over the whole run (before set-off)
        self.carry = []                           # [fy, short-term loss, long-term loss] brought forward

    @staticmethod
    def _empty():
        return {"eq_st": 0.0, "eq_lt": 0.0, "slab_st": 0.0, "oth_lt": 0.0}

    def buy(self, i, d, amount, price):
        if amount > 1e-9:
            self.lots[i].append([d, amount / price, price])

    def units(self, i):
        return sum(l[1] for l in self.lots[i])

    def sell(self, i, d, amount, price):
        """Sell `amount` rupees of asset i FIFO; book the gains; return realised long-term eq gain."""
        need = amount / price
        cls = self.classes[i]
        while need > 1e-12 and self.lots[i]:
            lot = self.lots[i][0]
            take = min(need, lot[1])
            gain = take * (price - lot[2])
            long = (d - lot[0]).days > HOLD_DAYS[cls]
            if cls == "eq":
                self.realised["eq_lt" if long else "eq_st"] += gain
            else:
                self.realised["oth_lt" if long else "slab_st"] += gain
            lot[1] -= take
            need -= take
            if lot[1] <= 1e-12:
                self.lots[i].pop(0)

    def eq_lt_unrealised_lots(self, i, d, price):
        """(lot index, gain per unit) for eq lots held long enough with a gain, FIFO order."""
        return [(k, price - l[2]) for k, l in enumerate(self.lots[i])
                if (d - l[0]).days > HOLD_DAYS["eq"] and price > l[2]]

    def settle(self, cfg: FlowConfig, fy: int = 0) -> float:
        """Tax for the financial year just ended, with loss set-off; resets the year."""
        r = self.realised
        for k, v in r.items():
            self.lifetime[k] += v
        if cfg.flat:
            tax = cfg.lt * max(0.0, sum(r.values())) * (1 + cfg.cess)
            self.realised = self._empty()
            return tax
        st = {"eq_st": (r["eq_st"], cfg.st_eq), "slab_st": (r["slab_st"], cfg.slab)}
        lt = {"eq_lt": r["eq_lt"], "oth_lt": r["oth_lt"]}
        # short-term losses offset short-term gains (higher rate first), then long-term gains
        st_loss = -sum(min(0.0, g) for g, _ in st.values())
        st_pos = {k: max(0.0, g) for k, (g, _) in st.items()}
        for k in sorted(st_pos, key=lambda k: -st[k][1]):
            use = min(st_pos[k], st_loss); st_pos[k] -= use; st_loss -= use
        # long-term losses offset long-term gains only
        lt_loss = -sum(min(0.0, g) for g in lt.values())
        lt_pos = {k: max(0.0, g) for k, g in lt.items()}
        for k in ("oth_lt", "eq_lt"):                      # use losses against the non-exempt bucket first
            use = min(lt_pos[k], lt_loss); lt_pos[k] -= use; lt_loss -= use
        for k in ("oth_lt", "eq_lt"):                      # leftover short-term losses against long-term gains
            use = min(lt_pos[k], st_loss); lt_pos[k] -= use; st_loss -= use
        if cfg.carry_forward:
            self.carry = [c for c in self.carry if fy - c[0] <= 8]
            for c in self.carry:                           # oldest first
                for k in ("oth_lt", "eq_lt"):              # brought-forward long-term losses: long-term gains only
                    use = min(lt_pos[k], c[2]); lt_pos[k] -= use; c[2] -= use
                for k in sorted(st_pos, key=lambda k: -st[k][1]):   # short-term ones: any gains
                    use = min(st_pos[k], c[1]); st_pos[k] -= use; c[1] -= use
                for k in ("oth_lt", "eq_lt"):
                    use = min(lt_pos[k], c[1]); lt_pos[k] -= use; c[1] -= use
            self.carry = [c for c in self.carry if c[1] > 1e-9 or c[2] > 1e-9]
            if st_loss > 1e-9 or lt_loss > 1e-9:
                self.carry.append([fy, st_loss, lt_loss])
        tax = (st_pos["eq_st"] * cfg.st_eq + st_pos["slab_st"] * cfg.slab
               + max(0.0, lt_pos["eq_lt"] - cfg.exemption) * cfg.lt + lt_pos["oth_lt"] * cfg.lt) * (1 + cfg.cess)
        self.realised = self._empty()
        return tax


def _is_check(d: pd.Timestamp, cfg: FlowConfig) -> bool:
    if cfg.check == "monthly":
        return True
    if cfg.check == "quarterly":
        return d.month in (3, 6, 9, 12)
    return d.month == 12


def _allocate(values, target, amount, mode):
    if mode == "prorata" or amount <= 0:
        return target * amount
    total = values.sum() + amount
    gap = np.clip(target * total - values, 0, None)
    if gap.sum() >= amount:
        return gap / gap.sum() * amount
    return gap + target * (amount - gap.sum())


def simulate_flows(prices: pd.DataFrame, cfg: FlowConfig, schedule: pd.DataFrame | None = None) -> FlowResult:
    """Run a contribution plan over monthly prices (rows = dates, columns = assets in cfg order).

    schedule: optional target weights that change over time (rows = dates, same columns). From each listed date on,
    that row replaces the target; new money and rebalancing follow it. cfg.weights is the target before the first row.
    """
    px = prices.to_numpy(float)
    idx = prices.index
    n = px.shape[1]
    if n != len(cfg.weights):
        raise ValueError("price columns must match weights")
    target = np.asarray(cfg.weights, float)
    sched = {} if schedule is None else {d: np.asarray(r, float) for d, r in zip(schedule.index, schedule[prices.columns].to_numpy())}
    book = _Book(cfg.classes)
    flows, values, navs, wts = [], [], [], []
    tax_by_fy = {}
    invested = trades = 0
    harvested = 0.0
    nav, units_total = 1.0, 0.0
    withdrawn, n_withdrawals = 0.0, 0

    for t, d in enumerate(idx):
        p = px[t]
        changed = False
        if d in sched:
            new_target = sched[d] / sched[d].sum()
            changed = not np.allclose(new_target, target)
            target = new_target
        held = np.array([book.units(i) * p[i] for i in range(n)])
        total = held.sum()
        if units_total > 0:
            nav = total / units_total
        # contributions
        last = t == len(idx) - 1
        sip = cfg.sip if cfg.sip_months is None or t < cfg.sip_months else 0.0
        amount = 0.0 if last else sip + (cfg.initial if t == 0 else 0.0)   # final row only sells
        if amount > 0:
            alloc = _allocate(held, target, amount, cfg.contrib)
            for i in range(n):
                book.buy(i, d, alloc[i], p[i])
            flows.append((d, -amount))
            invested += amount
            units_total += amount / nav
            held = held + alloc
        # yearly withdrawal: sell every holding in proportion (weights unchanged); gains taxed at the next March
        if (cfg.withdraw > 0 or cfg.withdraw_fixed > 0) and 0 < t < len(idx) - 1 and d.month == cfg.withdraw_month \
                and held.sum() > 0:
            want = cfg.withdraw * held.sum() + cfg.withdraw_fixed * (1 + cfg.withdraw_growth) ** n_withdrawals
            take = min(want, held.sum())
            frac = take / held.sum()
            for i in range(n):
                if held[i] > 0:
                    book.sell(i, d, held[i] * frac, p[i])
            held = held * (1 - frac)
            units_total -= take / nav
            withdrawn += take
            n_withdrawals += 1
            flows.append((d, take))
        # rebalancing by selling
        if t > 0 and t < len(idx) - 1 and held.sum() > 0:
            w = held / held.sum()
            trigger = (cfg.on_target_change and changed) or (cfg.calendar == "annual" and d.month == 12) or (
                cfg.band is not None and _is_check(d, cfg) and np.abs(w - target).max() > cfg.band + 1e-12)
            if trigger:
                want = target * held.sum()
                for i in range(n):
                    if held[i] > want[i]:
                        book.sell(i, d, held[i] - want[i], p[i])
                for i in range(n):
                    if held[i] < want[i]:
                        book.buy(i, d, want[i] - held[i], p[i])
                held = want
                trades += 1
        # financial-year end: harvest, then settle tax
        if d.month == 3 and t < len(idx) - 1:
            if cfg.harvest:
                room = cfg.exemption - max(0.0, book.realised["eq_lt"])
                for i in range(n):
                    if cfg.classes[i] != "eq" or room <= 0:
                        continue
                    for k, gpu in book.eq_lt_unrealised_lots(i, d, p[i]):
                        if room <= 0:
                            break
                        lot = book.lots[i][k]
                        sell_units = min(lot[1], room / gpu)
                        lot[1] -= sell_units
                        book.realised["eq_lt"] += sell_units * gpu
                        harvested += sell_units * gpu
                        room -= sell_units * gpu
                        book.buy(i, d, sell_units * p[i], p[i])        # rebuy at today's price
                    book.lots[i] = [l for l in book.lots[i] if l[1] > 1e-12]
            tax = book.settle(cfg, fy_of(d))
            if tax > 0:
                tax_by_fy[fy_of(d)] = tax_by_fy.get(fy_of(d), 0.0) + tax
                flows.append((d, -tax))
        values.append(held.sum())
        wts.append(held / held.sum() if held.sum() > 0 else target)
        navs.append(nav if units_total <= 1e-12 else held.sum() / units_total)

    # final sale of everything
    d, p = idx[-1], px[-1]
    final_value = values[-1]
    for i in range(n):
        u = book.units(i)
        if u > 0:
            book.sell(i, d, u * p[i], p[i])
    final_tax = book.settle(cfg, fy_of(d))
    if final_tax > 0:
        tax_by_fy[fy_of(d)] = tax_by_fy.get(fy_of(d), 0.0) + final_tax
    flows.append((d, final_value - final_tax))
    return FlowResult(config=cfg, dates=idx, values=pd.Series(values, index=idx), nav=pd.Series(navs, index=idx),
                      weights=pd.DataFrame(wts, index=idx, columns=prices.columns),
                      flows=flows, invested=invested, tax_by_fy=tax_by_fy, trades=trades, harvested=harvested,
                      final_value=final_value, final_after_tax=final_value - final_tax, final_tax=final_tax,
                      gains=dict(book.lifetime), withdrawn=withdrawn)


def month_end_prices(daily: pd.DataFrame) -> pd.DataFrame:
    """Last trading day of each month."""
    return daily.groupby(daily.index.to_period("M")).tail(1)
