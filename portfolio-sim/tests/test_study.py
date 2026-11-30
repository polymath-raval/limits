import numpy as np
import pandas as pd
import pytest

from portfolio_sim import study
from portfolio_sim.study import (MIXES, cagr, flow_config, mix, render, rolling_cagr, run_mix, share_beating, windows)


def prices(n=40, growth=(0.01, 0.005)):
    idx = pd.date_range("2010-01-31", periods=n, freq="ME")
    return pd.DataFrame({k: 100 * (1 + g) ** np.arange(n) for k, g in zip(("A", "B"), growth)}, index=idx)


def test_registry_weights_sum_to_100_and_classes_known():
    for m in MIXES.values():
        assert sum(m.weights.values()) == pytest.approx(100)
        assert all(a in study.CLASS for a in m.weights)
    assert mix("b").weights == {"LM": 45, "G": 25, "U": 30}
    assert mix("n500", name="X").name == "X" and MIXES["n500"].name != "X"     # override doesn't leak


def test_flow_config_band_only_for_several_assets(monkeypatch):
    monkeypatch.setitem(study.CLASS, "A", "eq")
    monkeypatch.setitem(study.CLASS, "B", "eq")
    assert flow_config({"A": 100}).band is None
    cfg = flow_config({"A": 60, "B": 40})
    assert cfg.band == 0.05 and cfg.check == "yearly" and cfg.weights == pytest.approx((0.6, 0.4))


def test_windows_include_the_month_end_just_after_the_anniversary():
    idx = pd.date_range("2010-01-31", periods=30, freq="ME")
    w = list(windows(idx, 1))
    assert w[0] == (idx[0], idx[12])                       # 2010-01-31 -> 2011-01-31
    feb = [e for s, e in w if s == pd.Timestamp("2010-02-28")][0]
    assert feb == pd.Timestamp("2011-02-28")
    assert len(w) == 30 - 12


def test_rolling_cagr_matches_single_runs_and_steady_growth(monkeypatch):
    monkeypatch.setitem(study.CLASS, "A", "eq")
    pm = prices()
    v = rolling_cagr(pm, {"A": 100}, 2, initial=100_000)
    s, e = next(windows(pm.index, 2))
    assert v[0] == pytest.approx(cagr(run_mix(pm, {"A": 100}, s, e, initial=100_000)))
    # held > 1 year and the gain (~₹27k) is inside the ₹1.25 lakh exemption: no tax, so CAGR = growth
    assert np.allclose(v, 1.01 ** 12 - 1, atol=2e-3)


def test_share_beating_ignores_ties():
    assert share_beating([1, 2, 3], [1, 1, 4]) == pytest.approx(1 / 3)


def test_render_inlines_stylesheet_and_data(tmp_path):
    tpl = tmp_path / "t.html"
    tpl.write_text("<style>/*__BASE_CSS__*/</style><script>const DATA=/*__DATA__*/null;</script>")
    out = render(tpl, {"x": np.float64(1.5), "s": "</script>"}, tmp_path / "out" / "r.html")
    html = out.read_text()
    assert "--mix-b" in html and "/*__BASE_CSS__*/" not in html
    assert '"x":1.5' in html and "<\\/script>" in html
