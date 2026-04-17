"""Portfolio-level analysis: sector distribution, concentration, related groups."""
from __future__ import annotations
import pandas as pd

from src.config import RELATED_GROUPS, ADVISOR_THRESHOLDS


def sector_distribution(df: pd.DataFrame) -> pd.DataFrame:
    grouped = df.groupby("sector").agg(
        market_value_jpy=("market_value_jpy", "sum"),
        n_positions=("ticker", "count"),
    ).reset_index()
    total = grouped["market_value_jpy"].sum()
    grouped["weight_pct"] = grouped["market_value_jpy"] / total * 100
    grouped = grouped.sort_values("market_value_jpy", ascending=False).reset_index(drop=True)
    return grouped


def concentration_metrics(df: pd.DataFrame) -> dict:
    weights = df["market_value_jpy"] / df["market_value_jpy"].sum()
    hhi = float((weights ** 2).sum())
    top3 = float(weights.nlargest(3).sum() * 100)
    top5 = float(weights.nlargest(5).sum() * 100)
    sector_weights = df.groupby("sector")["market_value_jpy"].sum()
    sector_pcts = (sector_weights / sector_weights.sum() * 100).sort_values(ascending=False)
    return {
        "hhi": hhi,
        "hhi_warning": hhi > ADVISOR_THRESHOLDS["concentration_warn_hhi"],
        "top3_pct": top3,
        "top5_pct": top5,
        "max_single_weight_pct": float(weights.max() * 100),
        "max_single_ticker": df.loc[weights.idxmax(), "ticker"],
        "max_single_name": df.loc[weights.idxmax(), "name_jp"],
        "max_sector_pct": float(sector_pcts.iloc[0]),
        "max_sector_name": sector_pcts.index[0],
        "sector_pcts": sector_pcts.to_dict(),
    }


def related_group_exposure(df: pd.DataFrame) -> list[dict]:
    out = []
    total = df["market_value_jpy"].sum()
    for group_name, tickers in RELATED_GROUPS.items():
        sub = df[df["ticker"].isin(tickers)]
        if sub.empty:
            continue
        value = float(sub["market_value_jpy"].sum())
        pct = value / total * 100
        members = sub[["ticker", "name_jp", "weight_pct", "return_pct"]].to_dict("records")
        out.append({
            "group": group_name,
            "tickers": tickers,
            "members": members,
            "total_value_jpy": value,
            "total_weight_pct": pct,
            "is_significant": pct > 15.0,
        })
    return sorted(out, key=lambda x: -x["total_weight_pct"])


def winners_losers(df: pd.DataFrame, top_n: int = 5):
    sorted_df = df.sort_values("return_pct", ascending=False)
    cols = ["ticker", "name_jp", "sector", "return_pct",
            "unrealized_pnl_jpy", "weight_pct"]
    winners = sorted_df.head(top_n)[cols].reset_index(drop=True)
    losers = sorted_df.tail(top_n)[cols].iloc[::-1].reset_index(drop=True)
    return winners, losers
