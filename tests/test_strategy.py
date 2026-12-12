"""Tests for strategies."""

from __future__ import annotations

import pytest

from halberd.strategy import REGISTRY, BuyHold, Momentum, MovingAverageCross, build_strategy


def test_registry_complete():
    assert {"buy_hold", "ma_cross", "momentum"} <= set(REGISTRY)


def test_build_strategy_unknown():
    with pytest.raises(KeyError):
        build_strategy("does_not_exist")


def test_build_strategy_with_params():
    s = build_strategy("ma_cross", {"fast": 5, "slow": 10})
    assert isinstance(s, MovingAverageCross)
    assert (s.fast, s.slow) == (5, 10)


def test_ma_cross_rejects_invalid_windows():
    with pytest.raises(ValueError):
        MovingAverageCross(fast=60, slow=20)


def test_signals_domain_and_index(price_df):
    for factory in (
        lambda: BuyHold(),
        lambda: MovingAverageCross(fast=10, slow=30),
        lambda: Momentum(lookback=20),
    ):
        sig = factory().generate_signals(price_df)
        assert sig.index.equals(price_df.index)
        assert set(sig.unique()) <= {-1.0, 0.0, 1.0}
        assert sig.isna().sum() == 0


def test_buy_hold_is_all_long(price_df):
    sig = BuyHold().generate_signals(price_df)
    assert (sig == 1.0).all()


def test_ma_cross_warmup_is_flat(price_df):
    sig = MovingAverageCross(fast=5, slow=20).generate_signals(price_df)
    assert (sig.iloc[:20] == 0.0).all()


def test_long_only_clips_short(price_df):
    long_only = Momentum(lookback=20, long_only=True).generate_signals(price_df)
    both = Momentum(lookback=20, long_only=False).generate_signals(price_df)
    assert (long_only >= 0).all()
    assert (both < 0).any()
