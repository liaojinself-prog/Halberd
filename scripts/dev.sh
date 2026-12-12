#!/usr/bin/env bash
# 开发环境一键脚本（macOS / Linux）
# 用法: bash scripts/dev.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d ".venv" ]; then
  echo "==> creating venv"
  python3 -m venv .venv
fi

PY=".venv/bin/python"
echo "==> installing deps"
$PY -m pip install --upgrade pip -q
$PY -m pip install -e ".[dev]" -q

echo "==> generating synthetic data"
$PY -m halberd gen-data --days 1200 --out data/synth.csv

echo "==> running tests"
$PY -m pytest -q

echo "==> demo backtest"
$PY -m halberd backtest --config configs/example.yaml

echo "done."
