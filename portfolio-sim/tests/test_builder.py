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
