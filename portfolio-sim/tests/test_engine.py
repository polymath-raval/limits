import numpy as np
import pandas as pd
import pytest

from portfolio_sim import SimConfig, simulate
from portfolio_sim.metrics import summarize
from portfolio_sim.synthetic import synthetic_prices


def frame(rows, start="2020-01-01"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, index=idx, columns=["A", "B"], dtype=float)


def test_buy_and_hold_tracks_weighted_index():
    px = frame([[100, 100], [200, 100], [300, 50]])
    r = simulate(px, SimConfig(weights=(0.5, 0.5), band=None, initial=1000))
    assert r.values.tolist() == pytest.approx([1000, 1500, 1750])
    assert r.events == []
    # liquidation: gain 750 taxed at 12.5%
    assert r.liquidation_value == pytest.approx(1750 - 0.125 * 750)


def test_band_triggers_only_beyond_tolerance():
    # A doubles: weights 66.7/33.3 -> drift 16.7 pts
    px = frame([[100, 100], [200, 100]])
    assert simulate(px, SimConfig(weights=(.5, .5), band=0.20)).events == []
    r = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0.0, initial=1000))
    assert len(r.events) == 1
    assert r.weights.iloc[-1].tolist() == pytest.approx([2 / 3, 1 / 3])


def test_tax_on_rebalance_matches_hand_calculation():
    px = frame([[100, 100], [200, 100], [200, 100]])
    r = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0.10, initial=1000))
    e = r.events[0]
    # Pre-trade A=1000 (basis 500), B=500. Post-trade total V = 1500 - tax.
    # Sell s = 1000 - V/2 of A, gain = s/2, tax = 0.1*s/2 = 0.05*s
    # => s = 1000 - (1500 - 0.05 s)/2  => s = 250/0.975
    s = 250 / 0.975
    assert e.tax == pytest.approx(0.05 * s)
    assert e.realized_gain == pytest.approx(s / 2)
    assert r.final_value == pytest.approx(1500 - 0.05 * s)
    post = np.array([1, 1]) * r.final_value / 2
    np.testing.assert_allclose(e.trades, post - np.array([1000, 500]))
    # basis: A keeps (1 - s/1000) of 500; B gets cost of purchase
    np.testing.assert_allclose(r.final_basis, [500 * (1 - s / 1000), 500 + post[1] - 500])


def test_losses_offset_gains_within_rebalance():
    px = frame([[100, 100, ], [100, 100], [130, 70]])
    r = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0.2, initial=1000))
    e = r.events[0]
    # only A is sold, and A has a gain; B is bought -> tax > 0
    assert e.tax > 0
    # Now a case where the sold asset is at a loss -> no tax
    px2 = frame([[100, 100], [50, 100]])
    r2 = simulate(px2, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0.2, initial=1000))
    assert r2.events[0].tax == 0  # B (no gain) is sold to buy A


def test_monthly_check_waits_for_month_end():
    idx = pd.to_datetime(["2020-01-02", "2020-01-15", "2020-01-31", "2020-02-03"])
    px = pd.DataFrame([[100, 100], [300, 100], [300, 100], [300, 100]], index=idx, columns=["A", "B"])
    r = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0, check="monthly"))
    assert [e.date for e in r.events] == [pd.Timestamp("2020-01-31")]


def test_annual_calendar_rebalance():
    px = synthetic_prices("2010-01-01", "2014-12-31")
    r = simulate(px, SimConfig(weights=(1/3, 1/3, 1/3), band=None, calendar="annual"))
    assert len(r.events) == 4


def test_tighter_band_trades_more_and_value_is_consistent():
    px = synthetic_prices()
    counts = [len(simulate(px, SimConfig(weights=(1/3, 1/3, 1/3), band=b)).events) for b in (0.05, 0.10, 0.20)]
    assert counts[0] >= counts[1] >= counts[2]
    s = summarize(simulate(px, SimConfig(weights=(1/3, 1/3, 1/3), band=0.10, label="x")))
    assert s["after_tax_if_sold"] <= s["final_value"]
    assert s["max_drawdown"] < 0


def test_zero_tax_rebalance_conserves_value():
    px = synthetic_prices("2008-01-01", "2012-12-31")
    r = simulate(px, SimConfig(weights=(.6, .3, .1), band=0.05, tax_rate=0))
    assert len(r.events) > 0
    for e in r.events:
        assert e.trades.sum() == pytest.approx(0, abs=1e-6)


def test_bad_weights_rejected():
    with pytest.raises(ValueError):
        SimConfig(weights=(0.5, 0.6))


def test_rolling_cagr_windows_and_values():
    from portfolio_sim.metrics import rolling_cagr
    idx = pd.bdate_range("2010-01-01", "2015-12-31")
    growth = 1.10 ** ((idx - idx[0]).days / 365.25)          # exactly 10%/yr
    px = pd.DataFrame({"A": 100 * growth, "B": 100 * growth}, index=idx)
    r = rolling_cagr(px, SimConfig(weights=(.5, .5), band=0.1, tax_rate=0.0), years=3)
    assert r.index[0] == idx[0] and r.index[-1] <= pd.Timestamp("2013-01-01")
    assert len(r) == 36   # starts Jan 2010 .. Dec 2012; Jan 2013 would need data to Jan 2016
    np.testing.assert_allclose(r.to_numpy(), 0.10, atol=2e-3)


def test_per_asset_tax_rates():
    # A gains and is sold; B is bought. Only A's rate should apply.
    px = frame([[100, 100], [200, 100]])
    low = simulate(px, SimConfig(weights=(.5, .5), band=0.10, asset_tax=(0.10, 0.30), initial=1000))
    high = simulate(px, SimConfig(weights=(.5, .5), band=0.10, asset_tax=(0.30, 0.10), initial=1000))
    flat = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0.10, initial=1000))
    assert low.events[0].tax == pytest.approx(flat.events[0].tax)
    assert high.events[0].tax > low.events[0].tax
    # liquidation taxes each asset's unrealized gain at its own rate
    r = simulate(frame([[100, 100], [200, 300]]), SimConfig(weights=(.5, .5), band=None,
                                                            asset_tax=(0.1, 0.3), initial=1000))
    assert r.liquidation_value == pytest.approx(2500 - (0.1 * 500 + 0.3 * 1000))   # 1000 + 1500 held


def test_quarterly_and_yearly_checks_wait_for_period_end():
    idx = pd.to_datetime(["2020-01-02", "2020-02-14", "2020-03-31", "2020-04-01", "2020-12-31", "2021-01-04"])
    px = pd.DataFrame([[100, 100], [300, 100], [300, 100], [300, 100], [300, 100], [300, 100]],
                      index=idx, columns=["A", "B"])
    q = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0, check="quarterly"))
    assert [e.date for e in q.events] == [pd.Timestamp("2020-03-31")]
    y = simulate(px, SimConfig(weights=(.5, .5), band=0.10, tax_rate=0, check="yearly"))
    assert [e.date for e in y.events] == [pd.Timestamp("2020-12-31")]


# ---- rebalancing with new money (top-up) ----
import math  # noqa: E402


def _two_asset(prices_a, prices_b):
    idx = pd.date_range("2020-01-01", periods=len(prices_a), freq="D")
    return pd.DataFrame({"A": prices_a, "B": prices_b}, index=idx)


def test_topup_adds_money_instead_of_selling():
    px = _two_asset([100, 200, 200], [100, 100, 100])          # A doubles: 66.7% vs 50% target
    r = simulate(px, SimConfig(weights=(0.5, 0.5), band=0.10, tax_rate=0.2, initial=100_000, topup=math.inf))
    e = r.events[0]
    assert e.tax == 0 and e.realized_gain == 0 and (e.trades >= -1e-9).all()     # nothing sold
    assert e.cash == pytest.approx(50_000)                                       # B topped up from 50k to 100k
    assert r.weights.iloc[-1].tolist() == pytest.approx([0.5, 0.5])
    assert r.invested == pytest.approx(150_000) and r.new_money == pytest.approx(50_000)
    assert r.final_value == pytest.approx(200_000)


def test_topup_cap_then_sells_the_rest():
    px = _two_asset([100, 200, 200], [100, 100, 100])
    r = simulate(px, SimConfig(weights=(0.5, 0.5), band=0.10, tax_rate=0.2, initial=100_000, topup=0.10))
    e = r.events[0]
    assert e.cash == pytest.approx(15_000)                                       # 10% of the 150k portfolio
    assert e.tax > 0                                                             # the rest was sold back
    assert r.weights.iloc[-1].tolist() == pytest.approx([0.5, 0.5], abs=1e-9)


def test_contributions_and_xirr():
    px = _two_asset([100, 110, 121], [100, 110, 121])
    px.index = pd.date_range("2020-01-01", periods=3, freq="YS")
    base = simulate(px, SimConfig(weights=(0.5, 0.5), band=None, tax_rate=0.0))
    years = (px.index[-1] - px.index[0]).days / 365.25
    assert base.xirr == pytest.approx(1.21 ** (1 / years) - 1, rel=1e-6)        # no new money: XIRR = CAGR
    more = simulate(px, SimConfig(weights=(0.5, 0.5), band=None, tax_rate=0.0), contributions={px.index[1]: 50_000})
    assert more.invested == pytest.approx(150_000)
    assert more.final_value == pytest.approx(100_000 * 1.21 + 50_000 * 1.1)
    assert more.nav.iloc[-1] == pytest.approx(1.21)                              # growth per unit ignores new money
