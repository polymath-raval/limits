import json
import re

from portfolio_sim.builder import LEAD, PRESETS, UNIVERSE, build


def test_builder_page_embeds_every_holding_with_its_own_start(tmp_path):
    html = build(tmp_path).read_text(encoding="utf-8")
    data = json.loads(re.search(r"const FULL = (\{.*?\});\n", html, re.S).group(1))
    assert data["assets"] == [u[0] for u in UNIVERSE]
    assert len(data["prices"][0]) == len(UNIVERSE)
    cash = data["assets"].index("Cash (liquid fund)")
    s = data["starts"][cash]
    assert s > 0 and data["prices"][s - 1][cash] is None and data["prices"][s][cash] is not None
    names = set(data["assets"])
    assert set(LEAD) <= names and all(set(w) <= names for _, w in PRESETS)
    assert all(abs(sum(w.values()) - 100) < 1e-9 for _, w in PRESETS)


def test_js_engine_matches_python_on_volatile_prices(tmp_path):
    """Synthetic swings so that losses, carry-forward, debt and short-term slab gains all occur."""
    import shutil
    import subprocess

    import numpy as np
    import pandas as pd
    import pytest

    from portfolio_sim.builder import ROOT
    from portfolio_sim.flows import FlowConfig, simulate_flows

    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    rng = np.random.default_rng(7)
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    px = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0.005, [0.12, 0.09, 0.05, 0.002], (120, 4)), axis=0)),
                      index=idx, columns=list("ABCD")).round(6)
    classes = ("eq", "gold", "intl", "debt")
    cases, taxes = [], {}
    for carry in (False, True):
        for opts in ({"initial": 1e6, "band": 0.02, "check": "monthly"},
                     {"initial": 2e5, "sip": 3e4, "sipMonths": 30, "band": 0.05, "check": "quarterly",
                      "contrib": "underweight", "cess": 0.04, "slab": 0.2}):
            o = {**opts, "carryForward": carry}
            kw = {{"sipMonths": "sip_months", "carryForward": "carry_forward"}.get(k, k): v for k, v in o.items()}
            kw.setdefault("sip", 0.0)
            r = simulate_flows(px, FlowConfig(weights=(0.4, 0.2, 0.3, 0.1), classes=classes, **kw))
            taxes[(carry, opts["initial"])] = r.total_tax
            cases.append({"dates": [d.strftime("%Y-%m-%d") for d in idx], "px": px.to_numpy().tolist(),
                          "weights": [0.4, 0.2, 0.3, 0.1], "classes": list(classes), "opts": o,
                          "expect": {"xirr": r.xirr, "final_after_tax": r.final_after_tax, "total_tax": r.total_tax,
                                     "trades": r.trades}})
    assert taxes[(True, 1e6)] < taxes[(False, 1e6)]          # carry-forward matters in this history
    f = tmp_path / "cases.json"
    f.write_text(json.dumps({"cases": cases}))
    res = subprocess.run([node, str(ROOT / "mixlab" / "parity_cases.js"), str(f)], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
