# Stock Analysis — 日股持仓分析工具

个人日股投资组合分析脚本，输出 Markdown 报告供 Obsidian 工作流使用。

## 功能

- 加载持仓数据 (`data/portfolio.csv`)
- 通过 yfinance 拉取实时行情 + 基本面（PER/PBR/分红率/52周区间）
- 组合层面分析：行业分布、HHI 集中度、关联组合警示
- 个股分析：估值信号、趋势、52周位置、RSI、分红
- 规则引擎输出 HOLD/TRIM/ADD 建议（保守措辞，**非投资建议**）
- 生成带图表的 Markdown 报告

## 快速开始

```bash
conda activate stockanalysis
python analyze.py                 # 全流程：刷新价格 → 分析 → 生成报告
python update_prices.py           # 仅刷新价格缓存
python analyze.py --no-fetch      # 跳过价格刷新（用本地缓存）
```

## 目录结构

```
data/
  portfolio.csv          # 持仓主数据（手动维护 + 脚本更新当前价）
  snapshots/             # 每次分析时自动归档
  prices/                # yfinance 历史价格缓存（gitignore）
src/
  config.py              # 路径常量、行业映射、阈值
  portfolio.py           # 加载/校验持仓
  fetcher.py             # yfinance 封装
  analyzer.py            # 组合层面分析
  individual.py          # 个股分析
  advisor.py             # 建议规则引擎
  reporter.py            # Markdown + 图表渲染
reports/
  YYYY-MM-DD_portfolio_analysis.md
  assets/YYYY-MM-DD/     # 图表 PNG
```

## 环境

- Python 3.11 (conda env: `stockanalysis`)
- 依赖见 `requirements.txt` / `environment.yml`

## 免责声明

本工具仅用于个人持仓分析与学习。所有输出**不构成任何投资建议**。yfinance 数据约 15 分钟延迟，准确性以官方数据为准。投资有风险，决策需独立判断。
