"""yfinance wrapper: prices, fundamentals, history with local CSV cache."""
from __future__ import annotations
import time
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import yfinance as yf

from src.config import PRICES_DIR


def _cache_path(ticker: str) -> Path:
    return PRICES_DIR / f"{ticker}.csv"


def fetch_history(ticker: str, period: str = "1y", force_refresh: bool = False) -> pd.DataFrame:
    cache = _cache_path(ticker)
    if cache.exists() and not force_refresh:
        df = pd.read_csv(cache, parse_dates=["Date"], index_col="Date")
        last = df.index.max()
        if pd.Timestamp.now(tz=last.tz if last.tzinfo else None) - last < pd.Timedelta(days=1):
            return df
    try:
        t = yf.Ticker(ticker)
        df = t.history(period=period, auto_adjust=True)
        if df.empty:
            return pd.DataFrame()
        df.index.name = "Date"
        df.to_csv(cache)
        return df
    except Exception as e:
        print(f"  [warn] fetch_history({ticker}) failed: {e}")
        if cache.exists():
            return pd.read_csv(cache, parse_dates=["Date"], index_col="Date")
        return pd.DataFrame()


def fetch_fundamentals(ticker: str) -> dict:
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
    except Exception as e:
        print(f"  [warn] fetch_fundamentals({ticker}) failed: {e}")
        return {}
    fast = {}
    try:
        fast = dict(t.fast_info or {})
    except Exception:
        pass
    return {
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice")
                          or fast.get("last_price") or fast.get("lastPrice"),
        "trailing_pe": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "price_to_book": info.get("priceToBook"),
        "dividend_yield": info.get("dividendYield"),
        "market_cap": info.get("marketCap") or fast.get("market_cap"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh") or fast.get("year_high"),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow") or fast.get("year_low"),
        "fifty_day_average": info.get("fiftyDayAverage"),
        "two_hundred_day_average": info.get("twoHundredDayAverage"),
        "trailing_eps": info.get("trailingEps"),
        "return_on_equity": info.get("returnOnEquity"),
        "beta": info.get("beta"),
    }


def fetch_current_prices(tickers: list[str]) -> dict[str, float]:
    out: dict[str, float] = {}
    for tk in tickers:
        try:
            fast = yf.Ticker(tk).fast_info
            price = fast.get("last_price") or fast.get("lastPrice")
            if price:
                out[tk] = float(price)
            time.sleep(0.1)
        except Exception as e:
            print(f"  [warn] price({tk}) failed: {e}")
    return out


def update_portfolio_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Refresh current_price_jpy in-place, recompute derived columns."""
    prices = fetch_current_prices(df["ticker"].tolist())
    out = df.copy()
    for idx, row in out.iterrows():
        new_price = prices.get(row["ticker"])
        if new_price:
            out.at[idx, "current_price_jpy"] = round(new_price, 2)
    out["market_value_jpy"] = (out["shares"] * out["current_price_jpy"]).round(0)
    out["unrealized_pnl_jpy"] = (
        (out["current_price_jpy"] - out["avg_cost_jpy"]) * out["shares"]
    ).round(0)
    out["return_pct"] = (
        (out["current_price_jpy"] - out["avg_cost_jpy"]) / out["avg_cost_jpy"] * 100
    ).round(2)
    return out


def fetch_all_fundamentals(tickers: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i, tk in enumerate(tickers, 1):
        print(f"  [{i}/{len(tickers)}] {tk} ...", end=" ", flush=True)
        out[tk] = fetch_fundamentals(tk)
        print("ok" if out[tk].get("current_price") else "partial")
        time.sleep(0.3)
    return out


def fetch_all_history(tickers: list[str], period: str = "1y") -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    for i, tk in enumerate(tickers, 1):
        print(f"  [{i}/{len(tickers)}] {tk} history ...", end=" ", flush=True)
        out[tk] = fetch_history(tk, period=period)
        print(f"{len(out[tk])} rows")
        time.sleep(0.2)
    return out
