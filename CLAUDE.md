# CLAUDE.md

Personal Japanese stock portfolio analysis tool.

## Stack
- Python 3.11 (conda env: `stockanalysis`)
- yfinance for market data
- pandas + numpy for analysis
- matplotlib for charts (Obsidian-friendly PNG)
- Markdown reports

## Commands

Conda 不在 PATH，使用完整路径调用：
```bash
/c/Users/rooki/miniconda3/Scripts/conda.exe run -n stockanalysis python analyze.py
/c/Users/rooki/miniconda3/Scripts/conda.exe run -n stockanalysis python update_prices.py
```

或先激活：
```bash
source /c/Users/rooki/miniconda3/etc/profile.d/conda.sh
conda activate stockanalysis
python analyze.py
```

## Conventions
- 所有数据放 `data/`，所有报告放 `reports/`
- ticker 用 yfinance 格式 + `.T` 后缀（如 `7974.T`）
- 所有金额以 JPY 为单位（除非显式标注）
- 所有时间使用 JST
- 报告头部必须保留免责声明（输出**非投资建议**）

## Important Notes
- `data/portfolio.csv` 入 git（仓库私有），含真实持仓数据
- `data/prices/` 在 .gitignore 中（缓存可重抓）
- 持仓数据中 `shares` 是反算的（评价额/当前价），用户后续从券商核对
- yfinance 有 ~15 分钟延迟；盘中数据为近似值
- `Ticker.info` 有时返回空，需 try/except 包裹

## Sector Map (硬编码在 src/config.py)
- Gaming: 任天堂、ネクソン
- Electronics: ソニー、TDK、京セラ、富士フイルム、リコー
- Consumer: 花王、資生堂、味の素、日清食品
- Internet: 楽天、ソフトバンクG
- Entertainment: オリエンタルランド
- Building: TOTO
- Trading: 伊藤忠、住友、三菱
- Retail: イオン
- Airlines: JAL、ANA

## Hidden Concentration Groups (报告必须警示)
- **Airlines**: JAL + ANA（油价/汇率/旅游需求三重共振）
- **Trading**: 伊藤忠 + 住友 + 三菱（大宗商品/汇率敞口高度相似）
- **Consumer**: 資生堂 + 花王 + 味の素 + 日清（内需 + 中国敞口）
- **Entertainment IP**: 任天堂 + OLC + ネクソン + ソフトバンクG
- **Electronics**: ソニー + TDK + 京セラ + 富士フイルム + リコー
