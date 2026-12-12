"""Shared pytest fixtures."""

from __future__ import annotations

import pandas as pd
import pytest

from halberd.data import generate_synthetic_ohlcv


@pytest.fixture()
def price_df() -> pd.DataFrame:
    return generate_synthetic_ohlcv(days=300, seed=7)
