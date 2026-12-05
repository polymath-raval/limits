import numpy as np
import pandas as pd
import pytest

from portfolio_sim.flows import FlowConfig, _allocate, simulate_flows, xirr


def monthly(rows, start="2020-01-31"):
    idx = pd.date_range(start, periods=len(rows), freq="ME")
    return pd.DataFrame(rows, index=idx, columns=list("AB")[: len(rows[0])], dtype=float)


def test_xirr_constant_growth():
    d0 = pd.Timestamp("2020-01-01")
    flows = [(d0, -100.0), (d0 + pd.Timedelta(days=round(365.25 * 2)), 121.0)]
    assert xirr(flows) == pytest.approx(0.10, abs=1e-4)


def test_underweight_allocation_fills_gaps_first():
    a = _allocate(np.array([60.0, 40.0]), np.array([0.5, 0.5]), 10.0, "underweight")
    np.testing.assert_allclose(a, [0, 10])
    a = _allocate(np.array([60.0, 40.0]), np.array([0.5, 0.5]), 40.0, "underweight")   # gap 20, rest pro-rata
    np.testing.assert_allclose(a, [10, 30])


def test_no_selling_means_no_tax_until_final_sale_and_exemption_applies():
    # one equity asset doubling over 3 years, lump sum only
    px = monthly([[100.0]] * 1 + [[100.0 + 100.0 * k / 36] for k in range(1, 37)])
    cfg = FlowConfig(weights=(1.0,), classes=("eq",), initial=200_000, sip=0)
    r = simulate_flows(px, cfg)
    assert r.trades == 0
    gain = 200_000.0
    assert r.total_tax == pytest.approx(0.125 * (gain - 125_000))     # long-term, above the exemption
    assert r.final_after_tax == pytest.approx(400_000 - 0.125 * (gain - 125_000))


def test_short_term_sale_taxed_at_20_percent():
    # A rises 50% in 6 months, B flat; band rebalancing in December sells A held < 1 year
    rows = [[100, 100]] + [[100 + 50 * k / 6, 100] for k in range(1, 7)] + [[150, 100]] * 6
    px = monthly(rows, start="2020-06-30")
    cfg = FlowConfig(weights=(.5, .5), classes=("eq", "eq"), initial=100_000, sip=0, band=0.05, check="yearly")
    r = simulate_flows(px, cfg)
    assert r.trades == 1
    # sold value: A 75k of 125k total -> target 62.5k, sold 12.5k of A with cost 100 per 150 price
    st_gain = 12_500 * (1 - 100 / 150)
    first_fy_tax = r.tax_by_fy[2021]
    assert first_fy_tax == pytest.approx(0.20 * st_gain, rel=1e-6)


def test_harvesting_uses_the_exemption_and_lowers_later_tax():
    # equity rising steadily for 4 years from a big lump sum
    rows = [[100 * 1.15 ** (k / 12)] for k in range(49)]
    px = monthly(rows, start="2020-03-31")
    base = simulate_flows(px, FlowConfig(weights=(1.0,), classes=("eq",), initial=2_000_000, sip=0))
    harv = simulate_flows(px, FlowConfig(weights=(1.0,), classes=("eq",), initial=2_000_000, sip=0, harvest=True))
    assert harv.harvested > 0
    assert harv.total_tax < base.total_tax
    assert harv.final_after_tax > base.final_after_tax
    assert harv.xirr > base.xirr


def test_gold_short_term_uses_slab_rate():
    rows = [[100, 100]] + [[100, 100 + 50 * k / 6] for k in range(1, 7)] + [[100, 150]] * 6
    px = monthly(rows, start="2020-06-30")
    cfg = FlowConfig(weights=(.5, .5), classes=("eq", "gold"), initial=100_000, sip=0, band=0.05, slab=0.30)
    r = simulate_flows(px, cfg)
    st_gain = 12_500 * (1 - 100 / 150)
    assert r.tax_by_fy[2021] == pytest.approx(0.30 * st_gain, rel=1e-6)


def test_flat_mode_taxes_everything_at_one_rate():
    rows = [[100, 100]] + [[100 + 50 * k / 6, 100] for k in range(1, 7)] + [[150, 100]] * 6
    px = monthly(rows, start="2020-06-30")
    cfg = FlowConfig(weights=(.5, .5), classes=("eq", "eq"), initial=100_000, sip=0, band=0.05, flat=True)
    r = simulate_flows(px, cfg)
    st_gain = 12_500 * (1 - 100 / 150)
    assert r.tax_by_fy[2021] == pytest.approx(0.125 * st_gain, rel=1e-6)
    assert r.gains["eq_st"] > 0   # final-sale gains are added to the same bucket


def test_schedule_changes_target_and_rebalances():
    idx = pd.date_range("2020-01-31", periods=30, freq="ME")
    px = pd.DataFrame({"A": 100.0, "B": 100.0}, index=idx)
    cfg = FlowConfig(weights=(0.5, 0.5), classes=("eq", "eq"), initial=100_000, sip=0, band=0.05, check="yearly")
    sched = pd.DataFrame({"A": [0.8], "B": [0.2]}, index=[pd.Timestamp("2020-12-31")])
    r = simulate_flows(px, cfg, schedule=sched)
    assert r.weights.loc["2020-11-30"].round(3).tolist() == [0.5, 0.5]
    assert r.weights.loc["2020-12-31"].round(3).tolist() == [0.8, 0.2]
    assert r.trades == 1


def test_yearly_withdrawal_takes_a_share_each_april_and_leaves_nav_alone():
    # flat prices for 3 years: each April 10% of the value comes out, no gains so no tax, nav stays 1
    px = monthly([[100.0, 50.0]] * 37)
    cfg = FlowConfig(weights=(0.5, 0.5), classes=("eq", "gold"), initial=100_000, sip=0, withdraw=0.10)
    r = simulate_flows(px, cfg)
    outs = [a for d, a in r.flows if a > 0 and d != r.dates[-1]]
    assert [d.month for d, a in r.flows if a > 0 and d != r.dates[-1]] == [4, 4, 4]
    assert outs == pytest.approx([10_000, 9_000, 8_100])
    assert r.withdrawn == pytest.approx(27_100)
    assert r.final_after_tax == pytest.approx(72_900)
    assert r.total_tax == 0
    assert r.nav.iloc[-1] == pytest.approx(r.nav.iloc[0])
    w = r.weights.iloc[-1]
    assert w.iloc[0] == pytest.approx(0.5)                          # sold in proportion: weights unchanged


def test_fixed_withdrawal_grows_and_realises_taxable_gains():
    # price doubles over 3 years; ₹10,000 a year rising 10% is withdrawn; each sale realises some gain
    px = monthly([[100.0]] + [[100.0 + 100.0 * k / 36] for k in range(1, 37)])
    cfg = FlowConfig(weights=(1.0,), classes=("eq",), initial=1_000_000, sip=0, withdraw_fixed=10_000, withdraw_growth=0.10)
    r = simulate_flows(px, cfg)
    outs = [a for d, a in r.flows if a > 0 and d != r.dates[-1]]
    assert outs == pytest.approx([10_000, 11_000, 12_100])
    base = simulate_flows(px, FlowConfig(weights=(1.0,), classes=("eq",), initial=1_000_000, sip=0))
    assert r.final_value < base.final_value - 33_100 + 1                # the money withdrawn no longer grows


def test_sip_months_stops_the_sip():
    idx = pd.date_range("2020-01-31", periods=36, freq="ME")
    px = pd.DataFrame({"A": np.linspace(100, 150, 36)}, index=idx)
    r = simulate_flows(px, FlowConfig(weights=(1.0,), classes=("eq",), initial=1e5, sip=1e4, sip_months=12))
    assert r.invested == 1e5 + 12 * 1e4
    assert sum(1 for _, x in r.flows if x < 0) == 12          # 12 instalments (the lump sum shares the first)


def test_loss_carry_forward_and_cess():
    from portfolio_sim.flows import _Book
    cfg = FlowConfig(weights=(1.0,), classes=("eq",), carry_forward=True, cess=0.04)
    b = _Book(("eq",))
    b.realised["eq_st"] = -100_000.0
    assert b.settle(cfg, 2021) == 0 and b.carry == [[2021, 100_000.0, 0.0]]
    b.realised["eq_st"] = 150_000.0
    assert abs(b.settle(cfg, 2022) - 50_000 * 0.20 * 1.04) < 1e-6 and b.carry == []
    # a long-term loss carried forward cannot offset short-term gains, and lapses after 8 years
    b.realised["eq_lt"] = -50_000.0
    b.settle(cfg, 2023)
    b.realised["eq_st"] = 10_000.0
    assert abs(b.settle(cfg, 2024) - 2_000 * 1.04) < 1e-6 and b.carry == [[2023, 0.0, 50_000.0]]
    b.realised["oth_lt"] = 60_000.0
    assert abs(b.settle(cfg, 2032) - 60_000 * 0.125 * 1.04) < 1e-6          # 2023's loss has lapsed
    off = FlowConfig(weights=(1.0,), classes=("eq",))
    b2 = _Book(("eq",))
    b2.realised["eq_st"] = -100_000.0
    b2.settle(off, 2021)
    b2.realised["eq_st"] = 150_000.0
    assert abs(b2.settle(off, 2022) - 150_000 * 0.20) < 1e-6
