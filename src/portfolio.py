"""Load and validate portfolio.csv."""
from __future__ import annotations
import shutil
from datetime import date
import pandas as pd

from src.config import PORTFOLIO_CSV, SNAPSHOTS_DIR


REQUIRED_COLS = [
    "ticker", "name_jp", "name_en", "sector",
    "shares", "avg_cost_jpy", "current_price_jpy",
    "market_value_jpy", "unrealized_pnl_jpy", "return_pct",
]


def load_portfolio() -> pd.DataFrame:
    df = pd.read_csv(PORTFOLIO_CSV)
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"portfolio.csv 缺少必需列: {missing}")
    df["shares"] = df["shares"].astype(int)
    df["avg_cost_jpy"] = df["avg_cost_jpy"].astype(float)
    df["current_price_jpy"] = df["current_price_jpy"].astype(float)
    df["market_value_jpy"] = df["market_value_jpy"].astype(float)
    df["unrealized_pnl_jpy"] = df["unrealized_pnl_jpy"].astype(float)
    df["return_pct"] = df["return_pct"].astype(float)
    df["weight_pct"] = df["market_value_jpy"] / df["market_value_jpy"].sum() * 100
    df["cost_basis_jpy"] = df["shares"] * df["avg_cost_jpy"]
    return df


def compute_summary(df: pd.DataFrame) -> dict:
    total_cost = df["cost_basis_jpy"].sum()
    total_value = df["market_value_jpy"].sum()
    total_pnl = total_value - total_cost
    return {
        "n_positions": len(df),
        "n_winners": int((df["return_pct"] > 0).sum()),
        "n_losers": int((df["return_pct"] < 0).sum()),
        "total_cost_jpy": total_cost,
        "total_market_value_jpy": total_value,
        "total_unrealized_pnl_jpy": total_pnl,
        "total_return_pct": total_pnl / total_cost * 100 if total_cost else 0.0,
        "best": df.loc[df["return_pct"].idxmax()][["name_jp", "ticker", "return_pct"]].to_dict(),
        "worst": df.loc[df["return_pct"].idxmin()][["name_jp", "ticker", "return_pct"]].to_dict(),
    }


def save_snapshot(df: pd.DataFrame, snapshot_date: date | None = None) -> str:
    snapshot_date = snapshot_date or date.today()
    dest = SNAPSHOTS_DIR / f"{snapshot_date.isoformat()}_portfolio.csv"
    shutil.copy(PORTFOLIO_CSV, dest)
    return str(dest)


def reconcile_with_user_snapshot(df: pd.DataFrame, user_eval_total: float) -> dict:
    script_total = df["market_value_jpy"].sum()
    diff = script_total - user_eval_total
    diff_pct = diff / user_eval_total * 100 if user_eval_total else 0.0
    return {
        "user_eval_total_jpy": user_eval_total,
        "script_eval_total_jpy": script_total,
        "diff_jpy": diff,
        "diff_pct": diff_pct,
        "warning": abs(diff_pct) > 2.0,
    }
