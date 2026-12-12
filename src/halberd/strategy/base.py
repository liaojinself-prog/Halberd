"""Strategy interface and built-in strategies.

A strategy is anything that turns a price frame into a position series in
``{-1, 0, 1}`` indexed identically to the input. The backtest engine is
responsible for shifting signals by one bar, so strategies must not do it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


class Strategy(ABC):
    """Base class: produce target positions from OHLCV data."""

    name: str = "base"

    def __init__(self, **params: Any) -> None:
        self.params = params

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Return target position at each bar, values in ``{-1, 0, 1}``."""

    def describe(self) -> str:
        kv = ", ".join(f"{k}={v}" for k, v in sorted(self.params.items()))
        return f"{self.name}({kv})" if kv else self.name

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return self.describe()


class BuyHold(Strategy):
    """Always fully long: the benchmark baseline."""

    name = "buy_hold"

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        return pd.Series(1.0, index=df.index, name="position")


class MovingAverageCross(Strategy):
    """Fast/slow SMA crossover.

    Parameters
    ----------
    fast, slow:
        Window lengths in bars; ``fast < slow`` is enforced.
    long_only:
        When True, short signals are flattened to 0 instead of -1.
    """

    name = "ma_cross"

    def __init__(self, fast: int = 20, slow: int = 60, long_only: bool = True, **kw: Any) -> None:
        super().__init__(fast=fast, slow=slow, long_only=long_only, **kw)
        if fast >= slow:
            raise ValueError(f"fast ({fast}) must be < slow ({slow})")
        self.fast = int(fast)
        self.slow = int(slow)
        self.long_only = bool(long_only)

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        close = df["close"]
        fast_ma = close.rolling(self.fast, min_periods=self.fast).mean()
        slow_ma = close.rolling(self.slow, min_periods=self.slow).mean()
        raw = (fast_ma > slow_ma).astype(float) * 2 - 1  # +1 / -1
        raw = raw.where(slow_ma.notna(), 0.0)
        if self.long_only:
            raw = raw.clip(lower=0.0)
        return pd.Series(raw, index=df.index, name="position")


class Momentum(Strategy):
    """Time-series momentum: long when trailing return exceeds a threshold.

    Parameters
    ----------
    lookback:
        Trailing window in bars.
    threshold:
        Absolute return threshold (e.g. ``0.02`` for 2%) to trigger exposure.
    long_only:
        When True, disables shorting on negative momentum.
    """

    name = "momentum"

    def __init__(
        self,
        lookback: int = 60,
        threshold: float = 0.0,
        long_only: bool = True,
        **kw: Any,
    ) -> None:
        super().__init__(lookback=lookback, threshold=threshold, long_only=long_only, **kw)
        if lookback < 1:
            raise ValueError("lookback must be >= 1")
        self.lookback = int(lookback)
        self.threshold = float(threshold)
        self.long_only = bool(long_only)

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        mom = df["close"].pct_change(self.lookback)
        pos = pd.Series(0.0, index=df.index)
        pos[mom > self.threshold] = 1.0
        if not self.long_only:
            pos[mom < -self.threshold] = -1.0
        return pos.where(mom.notna(), 0.0).rename("position")
