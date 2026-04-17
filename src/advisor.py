"""Conservative rule-based advisor: HOLD / TRIM / ADD with reasons.

NOTE: Output is NOT investment advice. All wording uses '建议考虑...' to make
intent obvious. Final decision is always the user's.
"""
from __future__ import annotations
import pandas as pd

from src.config import ADVISOR_THRESHOLDS


def recommend(stock_analysis: dict, portfolio_row: pd.Series, sector_pct: float) -> dict:
    th = ADVISOR_THRESHOLDS
    signals: list[tuple[str, float, str]] = []
    weight = float(portfolio_row["weight_pct"])
    ret = float(portfolio_row["return_pct"])
    per = stock_analysis.get("per")
    val_label = stock_analysis.get("valuation_label")
    val_ratio = stock_analysis.get("valuation_ratio")
    trend = stock_analysis.get("trend_signal")
    rsi = stock_analysis.get("rsi14")
    pos52 = stock_analysis.get("position_in_52w_pct")
    chg_3m = stock_analysis.get("change_3m_pct")
    chg_6m = stock_analysis.get("change_6m_pct")
    ma200 = stock_analysis.get("ma200")
    current = stock_analysis.get("current_price")

    if weight > th["single_position_trim_pct"]:
        signals.append(("TRIM", 0.7, f"单仓占组合 {weight:.1f}% > {th['single_position_trim_pct']}%，集中度偏高"))
    if sector_pct > th["sector_trim_pct"]:
        signals.append(("TRIM", 0.5, f"所属行业占组合 {sector_pct:.1f}% > {th['sector_trim_pct']}%"))

    if val_label == "偏高" and ret > 15 and pos52 is not None and pos52 > 70:
        signals.append(("TRIM", 0.7, f"估值偏高 ({val_ratio:.1f}x 行业) + 已涨 {ret:.1f}% + 52w 位置 {pos52:.0f}%，建议考虑部分获利"))
    elif val_label == "偏高" and ret > 25:
        signals.append(("TRIM", 0.6, f"估值偏高 ({val_ratio:.1f}x 行业) + 已涨 {ret:.1f}%，注意获利时点"))

    if rsi is not None and rsi > th["overbought_rsi"] and pos52 is not None and pos52 > th["high_52w_pct"]:
        signals.append(("TRIM", 0.5, f"RSI {rsi:.0f} 超买 + 52w 位置 {pos52:.0f}%，短期或回调"))

    if ret < th["stoploss_return_pct"] and trend == "下降":
        signals.append(("TRIM", 0.6, f"亏损 {ret:.1f}% + 趋势下降，考虑止损或分批减持"))
    elif ret < -15 and trend == "下降" and val_label == "偏高":
        signals.append(("TRIM", 0.6, f"亏损 {ret:.1f}% + 趋势下降 + 估值偏高 ({val_ratio:.1f}x)，价值无支撑"))

    if (ret < th["deep_value_return_pct"] and val_label == "偏低"
            and pos52 is not None and pos52 < th["low_52w_pct"]):
        signals.append(("ADD", 0.7, f"亏损 {ret:.1f}% + 估值偏低 ({val_ratio:.1f}x) + 52w 低位 {pos52:.0f}%，存在反弹机会"))
    elif val_label == "偏低" and pos52 is not None and pos52 < 25:
        signals.append(("ADD", 0.5, f"估值偏低 ({val_ratio:.1f}x 行业) + 52w 低位 {pos52:.0f}%，可分批观察"))

    if rsi is not None and rsi < th["oversold_rsi"] + 5:
        signals.append(("WATCH", 0.3, f"RSI {rsi:.0f} 偏超卖，短期或有技术反弹"))

    if (val_label == "偏高" and trend == "下降" and pos52 is not None and pos52 < 20
            and ma200 and current and current < ma200 * 0.85):
        signals.append(("CAUTION", 0.4, f"估值仍偏高但已大幅下跌（距 MA200 {(current/ma200-1)*100:.0f}%），价值陷阱风险"))

    if chg_6m is not None and chg_6m < -25 and trend == "下降":
        signals.append(("CAUTION", 0.3, f"近 6 个月下跌 {chg_6m:.1f}%，趋势仍下行"))

    if (chg_3m is not None and chg_3m > 25 and rsi is not None and rsi > 65
            and pos52 is not None and pos52 > 80):
        signals.append(("TRIM", 0.5, f"近 3 月急涨 {chg_3m:.1f}% + RSI {rsi:.0f} + 52w {pos52:.0f}%，短期获利了结候选"))

    trim_score = sum(c for a, c, _ in signals if a == "TRIM")
    add_score = sum(c for a, c, _ in signals if a == "ADD")

    if trim_score >= 0.5 and trim_score > add_score:
        action = "TRIM"
    elif add_score >= 0.5 and add_score > trim_score:
        action = "ADD"
    else:
        action = "HOLD"

    if not signals:
        if val_label == "合理" and trend == "震荡":
            signals.append(("HOLD", 0.5, "估值合理 + 趋势震荡，无明显操作信号"))
        elif trend == "上升" and val_label == "合理":
            signals.append(("HOLD", 0.5, "趋势温和上升 + 估值合理，可继续持有观察"))
        elif trend == "下降":
            rsi_str = f"{rsi:.0f}" if rsi is not None else "N/A"
            signals.append(("HOLD", 0.4, f"趋势下降但其他信号不足以触发操作（亏损 {ret:.1f}%, RSI {rsi_str}）"))
        else:
            signals.append(("HOLD", 0.5, "综合信号偏中性，维持观察"))

    return {
        "action": action,
        "trim_score": round(trim_score, 2),
        "add_score": round(add_score, 2),
        "signals": signals,
    }


def all_recommendations(portfolio: pd.DataFrame, individual_analyses: dict, sector_pcts: dict) -> dict:
    out = {}
    for _, row in portfolio.iterrows():
        tk = row["ticker"]
        analysis = individual_analyses.get(tk)
        if not analysis:
            continue
        sector_pct = sector_pcts.get(row["sector"], 0.0)
        out[tk] = recommend(analysis, row, sector_pct)
    return out
