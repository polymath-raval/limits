"""Synthetic index paths for demos and tests. NOT market data."""
from __future__ import annotations

import numpy as np
import pandas as pd


def synthetic_prices(start="2005-04-01", end="2025-10-31", seed=7) -> pd.DataFrame:
    """Correlated geometric Brownian motion with large < mid < small risk/return.

    Shaped loosely like Indian large/mid/small caps (higher drift and vol down
    the cap curve, correlation ~0.8), purely so the pipeline can be exercised
    before real data is available.
    """
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, end)
    mu = np.array([0.13, 0.155, 0.16])
    vol = np.array([0.20, 0.23, 0.27])
    corr = np.array([[1, .85, .78], [.85, 1, .9], [.78, .9, 1]])
    cov = np.outer(vol, vol) * corr / 252
    shocks = rng.multivariate_normal((mu - vol**2 / 2) / 252, cov, size=len(idx) - 1)
    levels = 1000 * np.exp(np.vstack([np.zeros(3), np.cumsum(shocks, axis=0)]))
    return pd.DataFrame(levels, index=idx, columns=["Synthetic Large", "Synthetic Mid", "Synthetic Small"])
