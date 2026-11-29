"""Write the interactive HTML report (data embedded, engine re-run in the browser)."""
from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path

import pandas as pd

from .engine import SimConfig


def _pick_instruments(instruments: dict | None, names: list[str]) -> dict | None:
    """Keep only the fund lists for assets in this report; None if none match."""
    if not instruments:
        return None
    assets = {n: instruments["assets"][n] for n in names if n in instruments.get("assets", {})}
    if not assets:
        return None
    return {**{k: v for k, v in instruments.items() if k != "assets"}, "assets": assets}


def build_report(prices: pd.DataFrame, cfg: SimConfig, out: str | Path, *,
                 source: str, kind: str = "Total Return Index levels",
                 short_names: list[str] | None = None, warning: str | None = None,
                 benchmark: pd.Series | None = None, notes: str | None = None,
                 instruments: dict | None = None, hub: str | None = None,
                 kinds: list[str] | None = None) -> Path:
    """``benchmark``: optional single index (e.g. Nifty 500) shown as buy & hold,
    reindexed onto ``prices``' dates."""
    bench = None
    if benchmark is not None:
        b = benchmark.reindex(prices.index).ffill().bfill()
        bench = {"name": str(benchmark.name or "Benchmark"), "prices": [round(float(x), 4) for x in b]}
    payload = {
        "assets": list(prices.columns),
        "short": short_names or [c.split()[-1] if " " in c else c for c in prices.columns],
        "dates": [d.strftime("%Y-%m-%d") for d in prices.index],
        "prices": [[round(float(x), 4) for x in row] for row in prices.to_numpy()],
        "source": source,
        "kind": kind,
        "warning": warning,
        "bench": bench,
        "notes": notes,
        "hub": hub,
        "kinds": kinds or ["equity"] * prices.shape[1],
        "instruments": _pick_instruments(instruments, list(prices.columns)
                                         + ([str(benchmark.name)] if benchmark is not None else [])),
        "defaults": {
            "weights": list(cfg.weights),
            "band": cfg.band if cfg.calendar is None else None,
            "tax_rate": cfg.tax_rate,
            "debt_tax_rate": next((r for r, k in zip(cfg.rates, kinds or []) if k == "debt"), 0.30),
            "initial": cfg.initial,
            "check": cfg.check if cfg.check in ("daily", "monthly", "quarterly", "yearly") else "daily",
            "cost_rate": cfg.cost_rate,
        },
    }
    template = files("portfolio_sim").joinpath("report_template.html").read_text(encoding="utf-8")
    blob = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    html = template.replace("/*__DATA__*/null", blob, 1)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
