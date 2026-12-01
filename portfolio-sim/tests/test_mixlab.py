import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mixlab"))


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node")
def test_browser_engine_matches_python_engine(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    import build
    from portfolio_sim.study import monthly_prices
    pm = monthly_prices(tuple(build.ASSETS + [build.BENCH]))
    payload = {"dates": [str(d.date()) for d in pm.index], "assets": build.ASSETS, "bench": build.BENCH,
               "classes": {a: build.CLASS[a] for a in build.ASSETS + [build.BENCH]},
               "prices": {a: [round(float(x), 6) for x in pm[a]] for a in build.ASSETS + [build.BENCH]},
               "lump": build.LUMP, "presets": build.PRESETS, "rules": build.RULES, "reference": build.reference(pm)}
    f = tmp_path / "payload.json"
    f.write_text(json.dumps(payload))
    res = subprocess.run(["node", str(ROOT / "mixlab" / "parity.js"), str(f)], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
