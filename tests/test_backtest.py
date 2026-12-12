"""Tests for the backtest engine and metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from halberd.backtest import BacktestEngine
from halberd.backtest.metrics import (
    cagr,
    max_drawdown,
    sharpe,
    summarize,
    total_return,
    win_rate,
)
from halberd.config import BacktestConfig


def _flat_df(n: int = 10, price: float = 100.0) -> pd.DataFrame:
    idx = pd.date_range("2020-01-01", periods=n, freq="B")
    return pd.DataFrame({"close": np.full(n, price)}, index=idx)


def test_no_lookahead_signal_shifted():
    """A signal first raised on bar 1 must not earn bar 1's own return."""
    df = _flat_df(5)
    df["close"] = [100.0, 110.0, 110.0, 110.0, 110.0]  # +10% on bar 1, flat after
    # Signal appears only at bar 1 -> position is held from bar 2 onward.
    positions = pd.Series([0.0, 1.0, 1.0, 1.0, 1.0], index=df.index)

    res = BacktestEngine(BacktestConfig(fee_bps=0, slippage_bps=0)).run(df, positions)
    assert res.returns.iloc[1] == pytest.approx(0.0)  # the +10% bar is not captured
    assert res.stats["total_return"] == pytest.approx(0.0)


def test_signal_held_one_bar_earns_next_bar():
    """Signal at bar 0 is executed at bar 1, so bar 1's return is captured."""
    df = _flat_df(5)
    df["close"] = [100.0, 110.0, 110.0, 110.0, 110.0]  # +10% on bar 1
    positions = pd.Series([1.0] * 5, index=df.index)

    res = BacktestEngine(BacktestConfig(fee_bps=0, slippage_bps=0)).run(df, positions)
    assert res.returns.iloc[1] == pytest.approx(0.10)


def test_flat_market_yields_flat_equity():
    df = _flat_df(30)
    pos = pd.Series(1.0, index=df.index)
    res = BacktestEngine(BacktestConfig(fee_bps=0, slippage_bps=0)).run(df, pos)
    assert res.stats["total_return"] == pytest.approx(0.0)
    assert res.equity.iloc[-1] == pytest.approx(res.equity.iloc[0])


def test_costs_reduce_performance(price_df):
    pos = pd.Series(1.0, index=price_df.index)
    free = BacktestEngine(BacktestConfig(fee_bps=0, slippage_bps=0)).run(price_df, pos)
    costly = BacktestEngine(BacktestConfig(fee_bps=10, slippage_bps=10)).run(price_df, pos)
    assert costly.stats["total_return"] < free.stats["total_return"]


def test_short_disallowed_by_default(price_df):
    pos = pd.Series(-1.0, index=price_df.index)
    res = BacktestEngine(BacktestConfig()).run(price_df, pos)
    assert (res.positions >= 0).all()


def test_short_allowed(price_df):
    pos = pd.Series(-1.0, index=price_df.index)
    res = BacktestEngine(BacktestConfig(allow_short=True)).run(price_df, pos)
    assert (res.positions <= 0).all()
    assert res.stats["exposure"] == pytest.approx(1.0 - 1 / len(price_df))


def test_trades_extracted(price_df):
    pos = pd.Series(0.0, index=price_df.index)
    pos.iloc[10:50] = 1.0
    pos.iloc[60:100] = 1.0
    res = BacktestEngine().run(price_df, pos)
    assert len(res.trades) >= 2
    assert set(res.trades.columns) == {"date", "from", "to"}


def test_to_frame_columns(price_df):
    res = BacktestEngine().run(price_df, pd.Series(1.0, index=price_df.index))
    frame = res.to_frame(price_df["close"])
    assert list(frame.columns) == ["close", "position", "strategy_returns", "equity", "drawdown"]


def test_metrics_basics():
    r = pd.Series([0.01, -0.02, 0.03, 0.0, -0.01])
    assert total_return(r) == pytest.approx(float((1 + r).prod() - 1))
    assert max_drawdown(r) <= 0
    assert win_rate(r) == pytest.approx(2 / 4)
    assert np.isfinite(sharpe(r))
    assert np.isfinite(cagr(r))


def test_summarize_keys():
    stats = summarize(pd.Series([0.001] * 252))
    for key in (
        "total_return",
        "cagr",
        "annual_vol",
        "sharpe",
        "sortino",
        "max_drawdown",
        "calmar",
        "win_rate",
        "profit_factor",
    ):
        assert key in stats
