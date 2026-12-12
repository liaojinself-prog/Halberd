"""Tests for the data layer."""

from __future__ import annotations

import pandas as pd
import pytest

from halberd.data import generate_synthetic_ohlcv, load_ohlcv, returns


def test_synthetic_shape_and_columns():
    df = generate_synthetic_ohlcv(days=120, seed=1)
    assert len(df) == 120
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert (df["high"] >= df[["open", "close"]].max(axis=1)).all()
    assert (df["low"] <= df[["open", "close"]].min(axis=1)).all()


def test_synthetic_is_reproducible():
    a = generate_synthetic_ohlcv(days=50, seed=3)
    b = generate_synthetic_ohlcv(days=50, seed=3)
    pd.testing.assert_frame_equal(a, b)


def test_load_ohlcv_roundtrip(tmp_path, price_df):
    path = tmp_path / "prices.csv"
    price_df.reset_index().to_csv(path, index=False)
    loaded = load_ohlcv(path)
    assert isinstance(loaded.index, pd.DatetimeIndex)
    assert len(loaded) == len(price_df)
    assert loaded["close"].iloc[-1] == pytest.approx(price_df["close"].iloc[-1])


def test_load_ohlcv_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_ohlcv(tmp_path / "nope.csv")


def test_returns_methods(price_df):
    import numpy as np

    simple = returns(price_df["close"])
    logr = returns(price_df["close"], method="log")
    assert simple.isna().sum() == 1
    assert logr.isna().sum() == 1
    # log(1 + r_simple) == r_log exactly, to floating point precision
    lhs = np.log1p(simple.dropna())
    assert np.allclose(lhs, logr.dropna(), atol=1e-12)
