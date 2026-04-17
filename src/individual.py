"""Per-stock signal extraction: valuation, trend, 52w position, RSI, dividend."""
from __future__ import annotations
import pandas as pd
import numpy as np

from src.config import SECTOR_PER_BENCHMARKS, ADVISOR_THRESHOLDS


def _rsi(closes: pd.Series, period: int = 14) -> float | None:
    if len(closes) < period + 1:
        return None
    delta = closes.diff().dropna()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/period, adjust=False).mean().iloc[-1]
    avg_loss = loss.ewm(alpha=1/period, adjust=False).mean().iloc[-1]
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return float(100 - 100 / (1 + rs))


def _trend_signal(close: float, ma50: float | None, ma200: float | None) -> str:
    if ma50 is None or ma200 is None:
        return "N/A"
    above_50 = close > ma50
    above_200 = close > ma200
    if above_50 and above_200:
        return "上升"
    if not above_50 and not above_200:
        return "下降"
    return "震荡"


def _valuation_signal(per: float | None, sector: str) -> tuple[str, float | None]:
    bench = SECTOR_PER_BENCHMARKS.get(sector)
    if per is None or bench is None or per <= 0:
        return "N/A", None
    ratio = per / bench
    if ratio > ADVISOR_THRESHOLDS["expensive_per_ratio_to_sector"]:
        label = "偏高"
    elif ratio < ADVISOR_THRESHOLDS["value_per_ratio_to_sector"]:
        label = "偏低"
    else:
        label = "合理"
    return label, ratio


def _position_in_52w(price: float, low: float | None, high: float | None) -> float | None:
    if low is None or high is None or high <= low:
        return None
    return float((price - low) / (high - low) * 100)


def _change_pct(history: pd.DataFrame, days: int) -> float | None:
    if history.empty or len(history) < days + 1:
        return None
    closes = history["Close"]
    return float((closes.iloc[-1] / closes.iloc[-days-1] - 1) * 100)


def analyze_stock(row: pd.Series, fundamentals: dict, history: pd.DataFrame) -> dict:
    sector = row["sector"]
    close = float(row["current_price_jpy"])

    per = fundamentals.get("trailing_pe") or fundamentals.get("forward_pe")
    pbr = fundamentals.get("price_to_book")
    div_yield = fundamentals.get("dividend_yield")
    high_52 = fundamentals.get("fifty_two_week_high")
    low_52 = fundamentals.get("fifty_two_week_low")
    ma50 = fundamentals.get("fifty_day_average")
    ma200 = fundamentals.get("two_hundred_day_average")
    roe = fundamentals.get("return_on_equity")
    beta = fundamentals.get("beta")

    if not history.empty:
        closes = history["Close"]
        rsi = _rsi(closes)
        if ma50 is None and len(closes) >= 50:
            ma50 = float(closes.iloc[-50:].mean())
        if ma200 is None and len(closes) >= 200:
            ma200 = float(closes.iloc[-200:].mean())
        if high_52 is None:
            high_52 = float(closes.max())
        if low_52 is None:
            low_52 = float(closes.min())
        chg_1m = _change_pct(history, 21)
        chg_3m = _change_pct(history, 63)
        chg_6m = _change_pct(history, 126)
    else:
        rsi = chg_1m = chg_3m = chg_6m = None

    valuation_label, valuation_ratio = _valuation_signal(per, sector)
    trend = _trend_signal(close, ma50, ma200)
    pos_52w = _position_in_52w(close, low_52, high_52)

    return {
        "ticker": row["ticker"],
        "name_jp": row["name_jp"],
        "sector": sector,
        "current_price": close,
        "per": per,
        "pbr": pbr,
        "dividend_yield_pct": float(div_yield) if isinstance(div_yield, (int, float)) and div_yield else None,
        "roe_pct": float(roe) * 100 if isinstance(roe, (int, float)) and roe else None,
        "beta": beta,
        "fifty_two_week_high": high_52,
        "fifty_two_week_low": low_52,
        "ma50": ma50,
        "ma200": ma200,
        "rsi14": rsi,
        "change_1m_pct": chg_1m,
        "change_3m_pct": chg_3m,
        "change_6m_pct": chg_6m,
        "valuation_label": valuation_label,
        "valuation_ratio": valuation_ratio,
        "trend_signal": trend,
        "position_in_52w_pct": pos_52w,
    }
