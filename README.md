# Halberd

> 量化研究 / 回测工具箱。Research first, execution second.

`Halberd`（长戟）是一个轻量、可复现的 Python 量化项目骨架：数据 → 因子/信号 → 回测 → 绩效评估，
每一层都可以单独替换。默认实现刻意保持"笨"——向量化、无未来函数、无魔法参数，
方便你先验证想法，再上真实撮合。

## 快速开始

```bash
git clone git@github.com:liaojinself-prog/Halberd.git
cd Halberd

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
```

生成一份合成行情并跑通首个回测：

```bash
halberd gen-data --symbol SYNTH --days 1200 --out data/synth.csv
halberd backtest --config configs/example.yaml
```

或用 Makefile 风格的脚本（Windows）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
```

## 目录结构

```
Halberd/
├── src/halberd/
│   ├── config.py          # 配置加载（YAML + 环境变量）
│   ├── logger.py          # 统一日志
│   ├── cli.py             # 命令行入口
│   ├── data/loader.py     # 行情读取 / 合成数据
│   ├── strategy/          # 策略层（策略 = 信号生成器）
│   ├── backtest/
│   │   ├── engine.py      # 向量化回测引擎
│   │   └── metrics.py     # Sharpe / MaxDD / Calmar / 胜率 ...
│   └── utils/io.py        # 结果落盘、产物目录管理
├── configs/               # YAML 配置
├── tests/                 # pytests
├── scripts/               # 开发脚本
└── docs/ROADMAP.md        # 路线图
```

## 设计原则

1. **无未来函数**：信号在 `t` 生成，成交在 `t+1`，引擎内部强制 `shift(1)`。
2. **配置即实验**：一次回测 = 一个 YAML + 一个数据快照，产物写入 `runs/<timestamp>/`。
3. **研究可复现**：随机数种子、参数、git commit 一并落盘。
4. **策略可替换**：策略只需实现 `generate_signals(df) -> Series[{-1,0,1}]`。
5. **成本显式化**：手续费、滑点、印花税都在配置里，不允许隐式忽略。

## 已实现的策略

| 名称 | 逻辑 | 参数 |
|---|---|---|
| `ma_cross` | 快/慢均线交叉，多空或仅多头 | `fast`, `slow`, `long_only` |
| `momentum` | N 日动量截面/时序择时 | `lookback`, `threshold` |
| `buy_hold` | 基准对照 | — |

## 绩效指标

`total_return`、`cagr`、`annual_vol`、`sharpe`、`sortino`、`max_drawdown`、
`calmar`、`win_rate`、`profit_factor`、`turnover`、`exposure`。

## 开发

```bash
pytest -q
ruff check src tests
```

## 后续

见 [docs/ROADMAP.md](docs/ROADMAP.md)。数据源接入（akshare / tushare / 交易所 API）、
组合层与风险预算、事件驱动引擎、参数搜索都在待办里。

## License

MIT © liaojinself-prog
