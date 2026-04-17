"""Fetch latest closing prices and daily change from Yahoo Finance."""

import datetime
import yfinance as yf
import pandas as pd


# Nikkei 225 index ticker on Yahoo Finance
NIKKEI_TICKER = "^N225"


def fetch_prices(tickers: list[str]) -> dict[str, dict]:
    """
    Fetch the latest close price and daily change for each ticker.

    Returns a dict keyed by ticker symbol:
        {
            "close": float,          # Latest closing price (JPY)
            "prev_close": float,     # Previous day's close
            "change_pct": float,     # Percentage change (e.g. 1.5 means +1.5%)
            "date": datetime.date,   # Date of the closing price
        }
    Tickers that fail are omitted from the result.
    """
    all_tickers = list(set(tickers + [NIKKEI_TICKER]))
    result: dict[str, dict] = {}

    for ticker in all_tickers:
        data = _fetch_single(ticker)
        if data:
            result[ticker] = data

    return result


def _fetch_single(ticker: str) -> dict | None:
    """Fetch price data for a single ticker; return None on failure."""
    try:
        t = yf.Ticker(ticker)
        # Fetch last 5 trading days to ensure we have at least 2 rows
        hist = t.history(period="5d")

        if hist is None or len(hist) < 2:
            # Try fast_info as fallback
            return _fetch_via_fast_info(t, ticker)

        close_series = hist["Close"].dropna()
        if len(close_series) < 2:
            return _fetch_via_fast_info(t, ticker)

        close = float(close_series.iloc[-1])
        prev_close = float(close_series.iloc[-2])
        change_pct = (close - prev_close) / prev_close * 100
        date = close_series.index[-1].date() if hasattr(close_series.index[-1], "date") else None

        return {
            "close": close,
            "prev_close": prev_close,
            "change_pct": change_pct,
            "date": date,
        }
    except Exception:
        return None


def _fetch_via_fast_info(ticker_obj: yf.Ticker, ticker_str: str) -> dict | None:
    """Fallback using yfinance fast_info."""
    try:
        fi = ticker_obj.fast_info
        close = getattr(fi, "last_price", None) or getattr(fi, "regular_market_price", None)
        prev_close = getattr(fi, "previous_close", None) or getattr(fi, "regular_market_previous_close", None)
        if close is None or prev_close is None:
            return None
        change_pct = (close - prev_close) / prev_close * 100
        return {
            "close": float(close),
            "prev_close": float(prev_close),
            "change_pct": change_pct,
            "date": datetime.date.today(),
        }
    except Exception:
        return None


def enrich_holdings(holdings: list[dict], prices: dict[str, dict]) -> list[dict]:
    """
    Merge price data into each holding record and compute P&L.

    Adds to each holding:
        current_price, change_pct, market_value, cost_basis,
        unrealized_pnl, unrealized_pnl_pct
    """
    enriched = []
    for h in holdings:
        ticker = h["code"]
        price_data = prices.get(ticker)
        if price_data is None:
            h["current_price"] = None
            h["change_pct"] = None
            h["market_value"] = None
            h["cost_basis"] = h["avg_cost"] * h["shares"]
            h["unrealized_pnl"] = None
            h["unrealized_pnl_pct"] = None
            h["price_date"] = None
        else:
            current_price = price_data["close"]
            market_value = current_price * h["shares"]
            cost_basis = h["avg_cost"] * h["shares"]
            unrealized_pnl = market_value - cost_basis
            unrealized_pnl_pct = (unrealized_pnl / cost_basis) * 100 if cost_basis else 0.0

            h["current_price"] = current_price
            h["change_pct"] = price_data["change_pct"]
            h["market_value"] = market_value
            h["cost_basis"] = cost_basis
            h["unrealized_pnl"] = unrealized_pnl
            h["unrealized_pnl_pct"] = unrealized_pnl_pct
            h["price_date"] = price_data["date"]
        enriched.append(h)

    return enriched
