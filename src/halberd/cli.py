"""Command line interface: ``halberd <command>``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .backtest import BacktestEngine
from .config import load_config
from .data import generate_synthetic_ohlcv, load_ohlcv
from .logger import get_logger
from .strategy import REGISTRY, build_strategy
from .utils import dump_frame, dump_json, git_revision, make_run_dir

log = get_logger("cli")


def _cmd_gen_data(args: argparse.Namespace) -> int:
    df = generate_synthetic_ohlcv(days=args.days, seed=args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, encoding="utf-8")
    log.info("wrote %d bars -> %s", len(df), out)
    return 0


def _cmd_backtest(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    run_dir = make_run_dir(cfg.runs_dir, tag=cfg.strategy.name)

    df = load_ohlcv(cfg.data.path, cfg.data.start, cfg.data.end)
    strategy = build_strategy(cfg.strategy.name, cfg.strategy.params)
    signals = strategy.generate_signals(df)

    result = BacktestEngine(cfg.backtest).run(df, signals)

    dump_frame(result.to_frame(df["close"]), run_dir / "curves.csv")
    dump_frame(result.trades, run_dir / "trades.csv")
    dump_json(
        {
            "halberd_version": __version__,
            "git_revision": git_revision(Path(__file__).resolve().parents[2]),
            "data": cfg.data.__dict__,
            "strategy": {"name": strategy.name, "params": strategy.params},
            "backtest": cfg.backtest.__dict__,
            "seed": cfg.seed,
            "stats": result.stats,
        },
        run_dir / "run.json",
    )

    print(json.dumps(result.stats, indent=2, ensure_ascii=False))
    log.info("artifacts -> %s", run_dir)
    return 0


def _cmd_list_strategies(_: argparse.Namespace) -> int:
    for name, cls in sorted(REGISTRY.items()):
        doc = (cls.__doc__ or "").strip().splitlines()[0]
        print(f"{name:<16} {doc}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="halberd", description="Halberd quant toolkit")
    parser.add_argument("--version", action="version", version=f"halberd {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_gen = sub.add_parser("gen-data", help="generate synthetic OHLCV data")
    p_gen.add_argument("--days", type=int, default=1200)
    p_gen.add_argument("--seed", type=int, default=42)
    p_gen.add_argument("--out", default="data/synth.csv")
    p_gen.set_defaults(func=_cmd_gen_data)

    p_bt = sub.add_parser("backtest", help="run a backtest from a YAML config")
    p_bt.add_argument("--config", default="configs/example.yaml")
    p_bt.set_defaults(func=_cmd_backtest)

    p_ls = sub.add_parser("strategies", help="list registered strategies")
    p_ls.set_defaults(func=_cmd_list_strategies)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        log.error("%s", exc)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
