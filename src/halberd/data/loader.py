"""Market data loading and synthetic series generation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("close",)


def load_ohlcv(path: str | Path, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Load OHLCV data from CSV/Parquet.

    Expected schema (case-insensitive): ``date`` (index), ``open``, ``high``,
    ``low``, ``close``, ``volume``. Only ``close`` is strictly required.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"data file not found: {p}")

    if p.suffix.lower() == ".parquet":
        df = pd.read_parquet(p)
    else:
        df = pd.read_csv(p)

    df.columns = [str(c).strip().lower() for c in df.columns]
    date_col = next((c for c in ("date", "datetime", "time", "timestamp") if c in df.columns), None)
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.set_index(date_col)
    df.index = pd.DatetimeIndex(df.index)
    df = df.sort_index()

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"missing required columns: {missing}")

    if start:
        df = df.loc[df.index >= pd.Timestamp(start)]
    if end:
        df = df.loc[df.index <= pd.Timestamp(end)]
    return df


def generate_synthetic_ohlcv(
    days: int = 1200,
    seed: int = 42,
    start: str = "2018-01-01",
    freq: str = "B",
    drift: float = 0.0004,
    vol: float = 0.015,
) -> pd.DataFrame:
    """Generate a geometric-Brownian-motion OHLCV frame for tests and demos."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start=start, periods=days, freq=freq)
    shocks = rng.normal(drift, vol, size=days)
    close = 100.0 * np.exp(np.cumsum(shocks))

    open_ = np.empty_like(close)
    open_[0] = 100.0
    open_[1:] = close[:-1]
    intrabar = np.abs(rng.normal(0, vol * 0.4, size=days))
    high = np.maximum(open_, close) * (1 + intrabar)
    low = np.minimum(open_, close) * (1 - intrabar)
    volume = rng.integers(1_000_000, 5_000_000, size=days)

    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume},
        index=pd.DatetimeIndex(idx, name="date"),
    )


def returns(close: pd.Series, method: str = "simple") -> pd.Series:
    """Close-to-close returns, either ``simple`` or ``log``."""
    if method == "log":
        return np.log(close).diff()
    return close.pct_change()
