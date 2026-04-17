"""Daily stock portfolio analysis — main entry point."""

import sys
import os
import datetime
import argparse

from dotenv import load_dotenv

load_dotenv()

# ── Demo mode: synthetic holdings used when env vars are missing ───────────
DEMO_HOLDINGS = [
    {"name": "トヨタ自動車",   "code": "7203.T", "avg_cost": 2800.0, "shares": 100},
    {"name": "ソニーグループ",  "code": "6758.T", "avg_cost": 12000.0, "shares": 50},
    {"name": "任天堂",          "code": "7974.T", "avg_cost": 7000.0,  "shares": 30},
    {"name": "ソフトバンクG",   "code": "9984.T", "avg_cost": 6500.0,  "shares": 80},
    {"name": "キーエンス",      "code": "6861.T", "avg_cost": 55000.0, "shares": 10},
    {"name": "東京エレクトロン","code": "8035.T", "avg_cost": 25000.0, "shares": 20},
]


def main():
    parser = argparse.ArgumentParser(description="Generate daily stock portfolio report.")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run with built-in demo holdings (no Notion credentials needed).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Save report to a file instead of printing to stdout.",
    )
    args = parser.parse_args()

    notion_key = os.getenv("NOTION_API_KEY", "")
    notion_db  = os.getenv("NOTION_DATABASE_ID", "")
    use_demo   = args.demo or not notion_key or not notion_db

    # ── 1. Load holdings ───────────────────────────────────────────────────
    if use_demo:
        if args.demo:
            print("[INFO] 演示模式: 使用内置示例持仓数据。")
        else:
            print("[WARN] 未检测到 NOTION_API_KEY / NOTION_DATABASE_ID 环境变量，自动切换到演示模式。")
            print("[WARN] 请在 .env 文件中配置您的 Notion 凭证后重新运行。")
        holdings = list(DEMO_HOLDINGS)  # shallow copy
    else:
        print("[INFO] 正在从 Notion 数据库读取持仓数据…")
        try:
            from notion_reader import get_holdings
            holdings = get_holdings()
            print(f"[INFO] 成功读取 {len(holdings)} 条持仓记录。")
        except Exception as exc:
            print(f"[ERROR] 读取 Notion 数据库失败: {exc}", file=sys.stderr)
            sys.exit(1)

    if not holdings:
        print("[ERROR] 未找到任何持仓数据，请检查 Notion 数据库内容。", file=sys.stderr)
        sys.exit(1)

    # ── 2. Fetch prices ────────────────────────────────────────────────────
    print("[INFO] 正在从 Yahoo Finance 获取最新行情数据…")
    from price_fetcher import fetch_prices, enrich_holdings
    try:
        tickers = [h["code"] for h in holdings]
        prices = fetch_prices(tickers)
    except Exception as exc:
        print(f"[ERROR] 获取行情数据失败: {exc}", file=sys.stderr)
        sys.exit(1)

    fetched_real = len([k for k in prices if k != "^N225"])
    if fetched_real == 0:
        print("[WARN] Yahoo Finance 行情获取失败（可能受网络限制），自动切换到模拟行情数据用于演示。")
        from simulate_prices import generate_simulated_prices
        prices = generate_simulated_prices(holdings)
        print(f"[INFO] 已生成 {len(prices)} 条模拟行情（含日经225指数）。")
    else:
        print(f"[INFO] 成功获取 {len(prices)} 个实时行情（含日经225指数）。")

    enriched = enrich_holdings(holdings, prices)

    # ── 3. Generate report ─────────────────────────────────────────────────
    print("[INFO] 正在生成分析报告…\n")
    from report_generator import generate_report
    report = generate_report(
        holdings=enriched,
        prices=prices,
        report_date=datetime.date.today(),
    )

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"[INFO] 报告已保存到: {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
