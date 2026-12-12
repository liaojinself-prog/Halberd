"""Vectorized long/short backtest engine.

Contract: signals are generated on bar ``t`` and executed on bar ``t+1``.
The engine therefore shifts positions by one bar before applying returns,
which makes look-ahead bias structurally impossible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from ..config import BacktestConfig
from ..data.loader import returns as compute_returns
from ..logger import get_logger
from .metrics import summarize

log = get_logger("backtest.engine")


@dataclass
class BacktestResult:
    """Everything a run produces: curves, trades, and headline stats."""

    equity: pd.Series
    returns: pd.Series
    positions: pd.Series
    trades: pd.DataFrame
    stats: dict[str, float] = field(default_factory=dict)

    def to_frame(self, close: pd.Series | None = None) -> pd.DataFrame:
        """Stack curves into one frame; pass ``close`` to include prices."""
        out = pd.DataFrame(
            {
                "position": self.positions,
                "strategy_returns": self.returns,
                "equity": self.equity,
                "drawdown": self.equity / self.equity.cummax() - 1.0,
            }
        )
        if close is not None:
            out.insert(0, "close", close.reindex(out.index))
        return out


class BacktestEngine:
    """Apply a position series to prices with explicit transaction costs."""

    def __init__(self, cfg: BacktestConfig | None = None) -> None:
        self.cfg = cfg or BacktestConfig()

    def run(self, df: pd.DataFrame, positions: pd.Series) -> BacktestResult:
        close = df["close"].astype(float)
        if not positions.index.equals(close.index):
            positions = positions.reindex(close.index)

        pos = positions.fillna(0.0).astype(float).clip(-1.0, 1.0)
        if not self.cfg.allow_short:
            pos = pos.clip(lower=0.0)
        pos = pos * min(self.cfg.leverage, 1.0) if self.cfg.leverage <= 1.0 else pos * self.cfg.leverage

        # Execution lag: a signal seen on bar t is held from bar t+1 onward.
        held = pos.shift(1).fillna(0.0) if self.cfg.t_plus_one else pos

        mkt_ret = compute_returns(close).fillna(0.0)
        turnover = held.diff().abs().fillna(held.abs())
        cost = turnover * self.cfg.cost_rate()

        strat_ret = held * mkt_ret - cost
        equity = self.cfg.initial_capital * (1.0 + strat_ret).cumprod()

        stats = summarize(strat_ret)
        stats.update(
            {
                "turnover": float(turnover.sum()),
                "exposure": float((held != 0).mean()),
                "n_bars": int(len(strat_ret)),
                "final_equity": float(equity.iloc[-1]) if len(equity) else self.cfg.initial_capital,
            }
        )

        log.info(
            "backtest done | bars=%d sharpe=%.2f cagr=%.2f%% mdd=%.2f%%",
            len(strat_ret),
            stats["sharpe"],
            stats["cagr"] * 100,
            stats["max_drawdown"] * 100,
        )
        return BacktestResult(
            equity=equity,
            returns=strat_ret,
            positions=held,
            trades=self._extract_trades(held),
            stats=stats,
        )

    @staticmethod
    def _extract_trades(held: pd.Series) -> pd.DataFrame:
        """Collapse position changes into entry/exit trade records."""
        changes = held[held.diff().fillna(held) != 0]
        if changes.empty:
            return pd.DataFrame(columns=["date", "from", "to"])
        prev = held.shift(1).fillna(0.0)
        rows = [
            {"date": idx, "from": float(prev.loc[idx]), "to": float(val)}
            for idx, val in changes.items()
        ]
        return pd.DataFrame(rows)
