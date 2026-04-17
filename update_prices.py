"""Refresh current prices in portfolio.csv only (no analysis)."""
from src.portfolio import load_portfolio
from src.fetcher import update_portfolio_prices
from src.config import PORTFOLIO_CSV


def main():
    print("加载持仓 ...")
    df = load_portfolio()
    df = df.drop(columns=["weight_pct", "cost_basis_jpy"], errors="ignore")
    print(f"刷新 {len(df)} 支股票的当前价 ...")
    df = update_portfolio_prices(df)
    df.to_csv(PORTFOLIO_CSV, index=False)
    print(f"已写回 {PORTFOLIO_CSV}")
    print(f"总评价: ¥{df['market_value_jpy'].sum():,.0f}")


if __name__ == "__main__":
    main()
