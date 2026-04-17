"""End-to-end portfolio analysis entry point.

Usage:
    python analyze.py            # full pipeline
    python analyze.py --no-fetch # skip yfinance, use cached prices
"""
from __future__ import annotations
import argparse
from datetime import date

from src.portfolio import load_portfolio, compute_summary, save_snapshot, reconcile_with_user_snapshot
from src.fetcher import update_portfolio_prices, fetch_all_fundamentals, fetch_all_history
from src.analyzer import sector_distribution, concentration_metrics, related_group_exposure, winners_losers
from src.individual import analyze_stock
from src.advisor import all_recommendations
from src.reporter import render_markdown, save_report, render_all_charts


USER_EVAL_TOTAL_JPY = 7447279


def main(no_fetch: bool = False) -> None:
    today = date.today()
    print(f"== 持仓分析 {today.isoformat()} ==\n")

    print("[1/7] 加载 portfolio.csv ...")
    df = load_portfolio()
    print(f"   → {len(df)} 支股票, 总评价 ¥{df['market_value_jpy'].sum():,.0f}")

    if not no_fetch:
        print("\n[2/7] 刷新 yfinance 当前价 ...")
        df = update_portfolio_prices(df)
        df["weight_pct"] = df["market_value_jpy"] / df["market_value_jpy"].sum() * 100
        df["cost_basis_jpy"] = df["shares"] * df["avg_cost_jpy"]
        print(f"   → 完成，更新后总评价 ¥{df['market_value_jpy'].sum():,.0f}")
    else:
        print("\n[2/7] --no-fetch，跳过价格刷新")

    print("\n[3/7] 抓取基本面 (PER/PBR/分红/52w) ...")
    fundamentals = fetch_all_fundamentals(df["ticker"].tolist())

    print("\n[4/7] 抓取历史价格 (1y) ...")
    history = fetch_all_history(df["ticker"].tolist(), period="1y")

    print("\n[5/7] 分析中 ...")
    summary = compute_summary(df)
    sector_df = sector_distribution(df)
    concentration = concentration_metrics(df)
    related = related_group_exposure(df)
    winners, losers = winners_losers(df, top_n=5)
    sector_pcts = concentration["sector_pcts"]

    individuals = {}
    for _, row in df.iterrows():
        tk = row["ticker"]
        individuals[tk] = analyze_stock(row, fundamentals.get(tk, {}), history.get(tk))

    recommendations = all_recommendations(df, individuals, sector_pcts)
    reconciliation = reconcile_with_user_snapshot(df, USER_EVAL_TOTAL_JPY)

    print("\n[6/7] 生成图表 + Markdown ...")
    chart_paths = render_all_charts(df, sector_df, related, today)
    md = render_markdown(
        portfolio=df,
        summary=summary,
        sector_df=sector_df,
        concentration=concentration,
        related_groups=related,
        winners=winners,
        losers=losers,
        individuals=individuals,
        recommendations=recommendations,
        reconciliation=reconciliation,
        chart_paths=chart_paths,
        report_date=today,
    )
    report_path = save_report(md, today)
    snapshot_path = save_snapshot(df, today)

    print("\n[7/7] 完成 ✅")
    print(f"   报告: {report_path}")
    print(f"   快照: {snapshot_path}")
    print(f"   图表: {chart_paths['sector_pie'].parent}")
    print()
    print(f"   建议 TRIM: {sum(1 for r in recommendations.values() if r['action'] == 'TRIM')} 支")
    print(f"   建议 ADD : {sum(1 for r in recommendations.values() if r['action'] == 'ADD')} 支")
    print(f"   建议 HOLD: {sum(1 for r in recommendations.values() if r['action'] == 'HOLD')} 支")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-fetch", action="store_true", help="跳过 yfinance 价格刷新")
    args = parser.parse_args()
    main(no_fetch=args.no_fetch)
