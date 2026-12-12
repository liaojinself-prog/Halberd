"""Configuration loading: YAML file + environment variable overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

_ENV_PREFIX = "HALBERD_"


@dataclass(frozen=True)
class BacktestConfig:
    """Execution assumptions for a single backtest run."""

    initial_capital: float = 1_000_000.0
    fee_bps: float = 1.0
    slippage_bps: float = 1.0
    t_plus_one: bool = True
    allow_short: bool = False
    leverage: float = 1.0

    def cost_rate(self) -> float:
        """Round-trip cost expressed as a fraction of notional, per unit turnover."""
        return (self.fee_bps + self.slippage_bps) / 10_000.0


@dataclass(frozen=True)
class StrategyConfig:
    name: str = "buy_hold"
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DataConfig:
    path: str = "data/synth.csv"
    symbol: str = "SYNTH"
    start: str | None = None
    end: str | None = None


@dataclass(frozen=True)
class Config:
    data: DataConfig = field(default_factory=DataConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    backtest: BacktestConfig = field(default_factory=BacktestConfig)
    runs_dir: str = "runs"
    seed: int = 42

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Config:
        raw = raw or {}
        return cls(
            data=DataConfig(**raw.get("data", {})),
            strategy=StrategyConfig(**raw.get("strategy", {})),
            backtest=BacktestConfig(**raw.get("backtest", {})),
            runs_dir=raw.get("runs_dir", "runs"),
            seed=int(raw.get("seed", 42)),
        )

    def with_env_overrides(self, environ: dict[str, str] | None = None) -> Config:
        """Apply ``HALBERD_RUNS_DIR``-style overrides for top-level fields."""
        env = os.environ if environ is None else environ
        runs_dir = env.get(f"{_ENV_PREFIX}RUNS_DIR", self.runs_dir)
        seed = int(env.get(f"{_ENV_PREFIX}SEED", self.seed))
        return Config(
            data=self.data,
            strategy=self.strategy,
            backtest=self.backtest,
            runs_dir=runs_dir,
            seed=seed,
        )


def load_config(path: str | Path) -> Config:
    """Read a YAML config file and return a validated :class:`Config`."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"config not found: {p}")
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return Config.from_dict(raw).with_env_overrides()
