"""Load index history from CSV files.

Each index lives in its own CSV with a date column and a level column. The
loader is lenient about column names so files downloaded straight from
niftyindices.com (Reports > Historical Data > Total Returns Index) work as-is:

    Index Name,Date,Total Returns Index
    NIFTY 100,01 Apr 2005,2245.12

Any of these column names are recognised for the level, in this order of
preference: "Total Returns Index", "TRI", "Close", "Adj Close", "Value".
Several CSVs for the same index (niftyindices limits each download to about
a year) can be passed as a glob, e.g. ``data/midcap150_*.csv``.
"""
from __future__ import annotations

import glob
from pathlib import Path

import pandas as pd

LEVEL_COLUMNS = ["total returns index", "totalreturnsindex", "tri", "close",
                 "adj close", "value", "level", "nav"]


def _find_column(cols: list[str], candidates: list[str]) -> str:
    norm = {c.strip().lower(): c for c in cols}
    for cand in candidates:
        if cand in norm:
            return norm[cand]
    for c in cols:
        if any(cand in c.strip().lower() for cand in candidates):
            return c
    raise ValueError(f"none of {candidates} found in columns {cols}")


def _parse_dates(col: pd.Series) -> pd.DatetimeIndex:
    """ISO (2005-04-01) as year-first; everything else (01 Apr 2005, 01-04-2005) day-first."""
    col = col.astype(str).str.strip()
    iso = col.str.match(r"^\d{4}-\d{1,2}-\d{1,2}")
    out = pd.Series(pd.NaT, index=col.index, dtype="datetime64[ns]")
    if iso.any():
        out[iso] = pd.to_datetime(col[iso].str[:10], format="%Y-%m-%d")
    if (~iso).any():
        out[~iso] = pd.to_datetime(col[~iso], format="mixed", dayfirst=True)
    return pd.DatetimeIndex(out)


def load_series(pattern: str | Path) -> pd.Series:
    """Load one index from a CSV path or glob; returns a date-indexed Series."""
    paths = sorted(glob.glob(str(pattern))) or [str(pattern)]
    parts = []
    for p in paths:
        df = pd.read_csv(p, thousands=",")
        dcol = _find_column(list(df.columns), ["date"])
        vcol = _find_column(list(df.columns), LEVEL_COLUMNS)
        s = pd.Series(pd.to_numeric(df[vcol], errors="coerce").to_numpy(),
                      index=_parse_dates(df[dcol]))
        parts.append(s.dropna())
    s = pd.concat(parts).sort_index()
    s = s[~s.index.duplicated(keep="last")]
    if s.empty:
        raise ValueError(f"no data in {pattern}")
    return s


def load_prices(sources: dict[str, str | Path], start=None, end=None,
                calendar: str | None = None) -> pd.DataFrame:
    """Load several indices and align them on common trading days.

    Days where one index is missing are forward-filled from its previous
    close; the range is trimmed to where every index has data. With
    ``calendar`` set to one of the names, only that series' trading days are
    kept (e.g. the Indian calendar when mixing in US-traded assets).
    """
    series = {name: load_series(src) for name, src in sources.items()}
    frame = pd.DataFrame(series).sort_index().ffill()
    if calendar is not None:
        frame = frame.loc[frame.index.isin(series[calendar].index)]
    frame = frame.dropna()
    if start is not None:
        frame = frame.loc[pd.Timestamp(start):]
    if end is not None:
        frame = frame.loc[:pd.Timestamp(end)]
    if len(frame) < 2:
        raise ValueError("fewer than two overlapping dates across the indices")
    return frame
