"""Performance metrics for daily strategy returns."""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def total_return(returns: pd.Series) -> float:
    """Cumulative simple return over the whole period."""
    return float((1.0 + returns.fillna(0.0)).prod() - 1.0)


def cagr(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    """Compound annual growth rate."""
    r = returns.fillna(0.0)
    if len(r) < 2:
        return 0.0
    growth = float((1.0 + r).prod())
    if growth <= 0:
        return -1.0
    years = len(r) / periods_per_year
    return float(growth ** (1.0 / years) - 1.0) if years > 0 else 0.0


def annual_vol(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    r = returns.fillna(0.0)
    if len(r) < 2:
        return 0.0
    return float(r.std(ddof=1) * np.sqrt(periods_per_year))


def sharpe(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    """Annualized Sharpe with zero risk-free rate."""
    vol = annual_vol(returns, periods_per_year)
    if vol == 0:
        return 0.0
    r = returns.fillna(0.0)
    return float(r.mean() * periods_per_year / vol)


def sortino(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    """Sharpe variant penalizing only downside deviation."""
    r = returns.fillna(0.0)
    downside = r[r < 0]
    if len(downside) == 0:
        return 0.0
    dd = float(downside.std(ddof=1) * np.sqrt(periods_per_year))
    if dd == 0:
        return 0.0
    return float(r.mean() * periods_per_year / dd)


def drawdown_series(returns: pd.Series) -> pd.Series:
    """Drawdown path of the equity curve, as negative fractions."""
    equity = (1.0 + returns.fillna(0.0)).cumprod()
    peak = equity.cummax()
    return equity / peak - 1.0


def max_drawdown(returns: pd.Series) -> float:
    """Worst peak-to-trough decline (negative number)."""
    if returns.empty:
        return 0.0
    return float(drawdown_series(returns).min())


def calmar(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    """CAGR divided by absolute max drawdown."""
    mdd = abs(max_drawdown(returns))
    if mdd == 0:
        return 0.0
    return float(cagr(returns, periods_per_year) / mdd)


def win_rate(returns: pd.Series) -> float:
    """Share of active (nonzero) bars with positive PnL."""
    active = returns.fillna(0.0)
    active = active[active != 0]
    if active.empty:
        return 0.0
    return float((active > 0).mean())


def profit_factor(returns: pd.Series) -> float:
    """Gross profit / gross loss on active bars."""
    r = returns.fillna(0.0)
    gains = float(r[r > 0].sum())
    losses = float(-r[r < 0].sum())
    if losses == 0:
        return float("inf") if gains > 0 else 0.0
    return float(gains / losses)


def summarize(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> dict[str, float]:
    """All headline metrics in one dict."""
    return {
        "total_return": total_return(returns),
        "cagr": cagr(returns, periods_per_year),
        "annual_vol": annual_vol(returns, periods_per_year),
        "sharpe": sharpe(returns, periods_per_year),
        "sortino": sortino(returns, periods_per_year),
        "max_drawdown": max_drawdown(returns),
        "calmar": calmar(returns, periods_per_year),
        "win_rate": win_rate(returns),
        "profit_factor": profit_factor(returns),
    }
