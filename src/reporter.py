"""Markdown report renderer + matplotlib chart helpers."""
from __future__ import annotations
from datetime import datetime, date
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

from src.config import REPORTS_DIR, ASSETS_DIR


for cand in ["Yu Gothic", "Meiryo", "MS Gothic", "Noto Sans CJK JP"]:
    if any(cand in f.name for f in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break
plt.rcParams["axes.unicode_minus"] = False


def _money(v: float) -> str:
    return f"¥{v:,.0f}"


def _pct(v: float | None, decimals: int = 2) -> str:
    if v is None or pd.isna(v):
        return "N/A"
    return f"{v:+.{decimals}f}%" if decimals > 0 else f"{v:+.0f}%"


def _num(v: float | None, decimals: int = 2) -> str:
    if v is None or pd.isna(v):
        return "N/A"
    return f"{v:.{decimals}f}"


def render_sector_pie(sector_df: pd.DataFrame, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 8))
    colors = plt.cm.tab20.colors
    labels = [f"{s}\n{p:.1f}%" for s, p in zip(sector_df["sector"], sector_df["weight_pct"])]
    ax.pie(sector_df["market_value_jpy"], labels=labels, startangle=90, colors=colors[:len(sector_df)])
    ax.set_title("Sector Allocation by Market Value", fontsize=14)
    plt.tight_layout()
    plt.savefig(out_path, dpi=100, bbox_inches="tight")
    plt.close()
    return out_path


def render_pnl_bar(df: pd.DataFrame, out_path: Path) -> Path:
    sorted_df = df.sort_values("return_pct")
    fig, ax = plt.subplots(figsize=(10, 8))
    colors = ["#d65a5a" if r < 0 else "#5a8fd6" for r in sorted_df["return_pct"]]
    bars = ax.barh(sorted_df["name_jp"], sorted_df["return_pct"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Return (%)")
    ax.set_title("Per-Stock Return (sorted)", fontsize=14)
    for bar, val in zip(bars, sorted_df["return_pct"]):
        ax.text(val + (0.5 if val >= 0 else -0.5), bar.get_y() + bar.get_height()/2,
                f"{val:+.1f}%", va="center", ha="left" if val >= 0 else "right", fontsize=9)
    plt.tight_layout()
    plt.savefig(out_path, dpi=100, bbox_inches="tight")
    plt.close()
    return out_path


def render_concentration_bar(related_groups: list[dict], out_path: Path) -> Path:
    if not related_groups:
        return out_path
    fig, ax = plt.subplots(figsize=(10, 5))
    names = [g["group"] for g in related_groups]
    pcts = [g["total_weight_pct"] for g in related_groups]
    colors = ["#e57373" if p > 15 else "#90a4ae" for p in pcts]
    bars = ax.barh(names, pcts, color=colors)
    ax.axvline(15, color="orange", linestyle="--", linewidth=1, label="15% threshold")
    ax.set_xlabel("Weight in Portfolio (%)")
    ax.set_title("Hidden Concentration (Related Groups)", fontsize=14)
    for bar, val in zip(bars, pcts):
        ax.text(val + 0.3, bar.get_y() + bar.get_height()/2, f"{val:.1f}%", va="center", fontsize=10)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=100, bbox_inches="tight")
    plt.close()
    return out_path


def _stock_section(row: pd.Series, analysis: dict, recommendation: dict) -> str:
    a = analysis or {}
    r = recommendation or {"action": "N/A", "signals": []}
    lines = [f"### {row['ticker']} {row['name_jp']} ({row['name_en']})"]
    lines.append(f"- **行业**: {row['sector']} | **持仓**: {int(row['shares'])} 株 | **占比**: {row['weight_pct']:.2f}%")
    lines.append(f"- **均价**: {_money(row['avg_cost_jpy'])} | **当前**: {_money(row['current_price_jpy'])} "
                 f"| **评价**: {_money(row['market_value_jpy'])} | **损益**: {_money(row['unrealized_pnl_jpy'])} "
                 f"({_pct(row['return_pct'])})")
    val_label = a.get("valuation_label", "N/A")
    val_ratio = a.get("valuation_ratio")
    per_str = _num(a.get("per"))
    pbr_str = _num(a.get("pbr"))
    div_str = _num(a.get("dividend_yield_pct"), 2) + "%" if a.get("dividend_yield_pct") is not None else "N/A"
    val_extra = f" (vs 行业基准 {val_ratio:.2f}x)" if val_ratio else ""
    lines.append(f"- **估值**: PER {per_str} | PBR {pbr_str} | 分红率 {div_str} → **{val_label}**{val_extra}")
    pos52 = a.get("position_in_52w_pct")
    high = a.get("fifty_two_week_high")
    low = a.get("fifty_two_week_low")
    if high and low:
        lines.append(f"- **52周区间**: [{_money(low)} – {_money(high)}] | 当前位置: "
                     f"{(pos52 if pos52 is not None else 0):.0f}%")
    trend = a.get("trend_signal", "N/A")
    ma50 = a.get("ma50")
    ma200 = a.get("ma200")
    rsi = a.get("rsi14")
    lines.append(f"- **趋势**: {trend} | MA50: {_num(ma50, 0) if ma50 else 'N/A'} | "
                 f"MA200: {_num(ma200, 0) if ma200 else 'N/A'} | RSI(14): {_num(rsi, 0) if rsi else 'N/A'}")
    chgs = []
    for label, key in [("1M", "change_1m_pct"), ("3M", "change_3m_pct"), ("6M", "change_6m_pct")]:
        v = a.get(key)
        if v is not None:
            chgs.append(f"{label} {_pct(v, 1)}")
    if chgs:
        lines.append(f"- **近期表现**: {' | '.join(chgs)}")
    badge = {"TRIM": "🔻", "ADD": "🟢", "HOLD": "⏸️"}.get(r["action"], "❓")
    lines.append(f"- **建议**: {badge} **{r['action']}**")
    for action, conf, reason in r["signals"][:4]:
        lines.append(f"  - [{action} · {conf:.1f}] {reason}")
    return "\n".join(lines)


def render_markdown(
    portfolio: pd.DataFrame,
    summary: dict,
    sector_df: pd.DataFrame,
    concentration: dict,
    related_groups: list[dict],
    winners: pd.DataFrame,
    losers: pd.DataFrame,
    individuals: dict,
    recommendations: dict,
    reconciliation: dict,
    chart_paths: dict,
    report_date: date,
) -> str:
    rel_assets = f"assets/{report_date.isoformat()}"
    md = []
    md.append(f"# 持仓分析报告 — {report_date.isoformat()}")
    md.append("")
    md.append("> ⚠️ **免责声明**: 本报告由自动化脚本生成，仅供个人持仓分析参考，**不构成任何投资建议**。")
    md.append("> 数据来源: yfinance（约 15 分钟延迟），可能存在错误。最终决策请独立判断。")
    md.append("")
    md.append(f"_生成时刻_: {datetime.now().strftime('%Y-%m-%d %H:%M')} JST")
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 0. 执行要点")
    md.append("")
    trim_list = [(tk, r) for tk, r in recommendations.items() if r["action"] == "TRIM"]
    add_list = [(tk, r) for tk, r in recommendations.items() if r["action"] == "ADD"]
    name_lookup = dict(zip(portfolio["ticker"], portfolio["name_jp"]))
    md.append(f"**总体**: 投入 {_money(summary['total_cost_jpy'])} → 评价 {_money(summary['total_market_value_jpy'])} "
              f"({_pct(summary['total_return_pct'])}); 盈利 {summary['n_winners']} / 亏损 {summary['n_losers']}.")
    md.append("")
    if trim_list:
        md.append(f"**🔻 TRIM ({len(trim_list)})**: " +
                  ", ".join(f"{name_lookup.get(tk, tk)}" for tk, _ in trim_list))
    if add_list:
        md.append(f"**🟢 ADD ({len(add_list)})**: " +
                  ", ".join(f"{name_lookup.get(tk, tk)}" for tk, _ in add_list))
    if not trim_list and not add_list:
        md.append("**无明确 TRIM / ADD 信号** — 整体处于震荡区间，建议维持仓位等待催化")
    md.append("")
    md.append("**主要风险点**:")
    sig_groups = [g for g in related_groups if g["is_significant"]]
    if sig_groups:
        md.append(f"- 隐性集中度: " + " / ".join(f"{g['group']} {g['total_weight_pct']:.1f}%" for g in sig_groups))
    md.append(f"- 行业集中: 最大行业 {concentration['max_sector_name']} {concentration['max_sector_pct']:.1f}%"
              + ("（接近/超 30% 阈值）" if concentration['max_sector_pct'] > 28 else ""))
    md.append(f"- 单仓集中: {concentration['max_single_name']} {concentration['max_single_weight_pct']:.1f}%"
              + ("（接近/超 15% 阈值）" if concentration['max_single_weight_pct'] > 13 else ""))
    deep_loss = portfolio[portfolio["return_pct"] < -20]
    if not deep_loss.empty:
        md.append(f"- 深度亏损 (>20%): " + ", ".join(
            f"{r['name_jp']} ({r['return_pct']:+.1f}%)" for _, r in deep_loss.iterrows()))
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 1. 组合概览")
    md.append("")
    md.append(f"- **持仓数**: {summary['n_positions']} 支 (盈利 {summary['n_winners']} / 亏损 {summary['n_losers']})")
    md.append(f"- **投入元本**: {_money(summary['total_cost_jpy'])}")
    md.append(f"- **评价额**: {_money(summary['total_market_value_jpy'])}")
    md.append(f"- **含み损益**: {_money(summary['total_unrealized_pnl_jpy'])} ({_pct(summary['total_return_pct'])})")
    md.append(f"- **最佳**: {summary['best']['name_jp']} ({summary['best']['ticker']}) {_pct(summary['best']['return_pct'])}")
    md.append(f"- **最差**: {summary['worst']['name_jp']} ({summary['worst']['ticker']}) {_pct(summary['worst']['return_pct'])}")
    md.append("")
    md.append("### 与券商快照对账")
    md.append(f"- 用户提供评价额: {_money(reconciliation['user_eval_total_jpy'])}")
    md.append(f"- 脚本计算评价额: {_money(reconciliation['script_eval_total_jpy'])}")
    md.append(f"- 偏差: {_money(reconciliation['diff_jpy'])} ({_pct(reconciliation['diff_pct'])})")
    if reconciliation["warning"]:
        md.append(f"- ⚠️ **偏差超过 2%**，可能由价格延迟或股数反算误差导致，建议核对券商持仓页")
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 2. 行业分布")
    md.append("")
    md.append(f"![sector pie]({rel_assets}/sector_pie.png)")
    md.append("")
    md.append("| 行业 | 持仓数 | 评价额 | 占比 |")
    md.append("|---|---:|---:|---:|")
    for _, r in sector_df.iterrows():
        md.append(f"| {r['sector']} | {int(r['n_positions'])} | {_money(r['market_value_jpy'])} | {r['weight_pct']:.2f}% |")
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 3. 集中度与隐性风险")
    md.append("")
    md.append(f"- **HHI 指数**: {concentration['hhi']:.4f}" + (
        " ⚠️ 偏集中" if concentration["hhi_warning"] else " ✅ 分散度尚可"))
    md.append(f"- **Top 3 持仓占比**: {concentration['top3_pct']:.2f}%")
    md.append(f"- **Top 5 持仓占比**: {concentration['top5_pct']:.2f}%")
    md.append(f"- **最大单仓**: {concentration['max_single_name']} "
              f"({concentration['max_single_ticker']}) {concentration['max_single_weight_pct']:.2f}%")
    md.append(f"- **最大行业**: {concentration['max_sector_name']} {concentration['max_sector_pct']:.2f}%")
    md.append("")
    md.append("### 关联组合警示（隐性集中度）")
    md.append("")
    md.append(f"![concentration]({rel_assets}/concentration.png)")
    md.append("")
    md.append("| 关联组 | 成员 | 合计占比 | 风险逻辑 |")
    md.append("|---|---|---:|---|")
    risk_logic = {
        "Airlines (JAL+ANA)": "油价、汇率、旅游需求三重共振；本质是同一个 bet",
        "Trading (商社)": "大宗商品、汇率敞口高度相似；常同涨同跌",
        "Consumer (内需+中国)": "内需 + 化妆品中国敞口",
        "Entertainment IP": "可选消费 + 日元汇率正相关",
        "Electronics (出口/半导体周期)": "半导体周期 + 出口为主 → 日元/外需敞口",
    }
    for g in related_groups:
        names = ", ".join(m["name_jp"] for m in g["members"])
        warn = " ⚠️" if g["is_significant"] else ""
        md.append(f"| {g['group']}{warn} | {names} | {g['total_weight_pct']:.2f}% | {risk_logic.get(g['group'], '')} |")
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 4. 表现 Top / Bottom")
    md.append("")
    md.append(f"![pnl bar]({rel_assets}/pnl_bar.png)")
    md.append("")
    md.append("### Top 5 Winners")
    md.append("| Ticker | 名称 | 行业 | 收益率 | 含み益 | 占比 |")
    md.append("|---|---|---|---:|---:|---:|")
    for _, w in winners.iterrows():
        md.append(f"| {w['ticker']} | {w['name_jp']} | {w['sector']} | "
                  f"{_pct(w['return_pct'])} | {_money(w['unrealized_pnl_jpy'])} | {w['weight_pct']:.2f}% |")
    md.append("")
    md.append("### Top 5 Losers")
    md.append("| Ticker | 名称 | 行业 | 收益率 | 含み损 | 占比 |")
    md.append("|---|---|---|---:|---:|---:|")
    for _, l in losers.iterrows():
        md.append(f"| {l['ticker']} | {l['name_jp']} | {l['sector']} | "
                  f"{_pct(l['return_pct'])} | {_money(l['unrealized_pnl_jpy'])} | {l['weight_pct']:.2f}% |")
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 5. 个股详细分析")
    md.append("")
    sorted_p = portfolio.sort_values("weight_pct", ascending=False)
    for _, row in sorted_p.iterrows():
        md.append(_stock_section(row, individuals.get(row["ticker"], {}),
                                 recommendations.get(row["ticker"], {"action": "HOLD", "signals": []})))
        md.append("")

    md.append("---")
    md.append("")
    md.append("## 6. 操作建议汇总")
    md.append("")
    md.append("| Ticker | 名称 | 占比 | 收益率 | 估值 | 趋势 | 建议 | 主要理由 |")
    md.append("|---|---|---:|---:|---|---|---|---|")
    for _, row in sorted_p.iterrows():
        a = individuals.get(row["ticker"], {})
        r = recommendations.get(row["ticker"], {"action": "HOLD", "signals": [("HOLD", 0.5, "无明显信号")]})
        badge = {"TRIM": "🔻 TRIM", "ADD": "🟢 ADD", "HOLD": "⏸️ HOLD"}.get(r["action"], r["action"])
        top_reason = r["signals"][0][2] if r["signals"] else ""
        md.append(f"| {row['ticker']} | {row['name_jp']} | {row['weight_pct']:.1f}% | "
                  f"{_pct(row['return_pct'])} | {a.get('valuation_label', 'N/A')} | "
                  f"{a.get('trend_signal', 'N/A')} | {badge} | {top_reason} |")
    md.append("")
    md.append("---")
    md.append("")

    md.append("## 7. 附录")
    md.append("")
    md.append("**指标定义**:")
    md.append("- HHI = Σ wᵢ²；> 0.18 视为偏集中（仅参考）")
    md.append("- 估值: PER 与行业基准比较，比例 > 1.5 偏高 / < 0.7 偏低 / 否则合理")
    md.append("- 趋势: 价格 vs MA50/MA200；同时上方为上升、同时下方为下降，否则震荡")
    md.append("- RSI(14): > 70 超买 / < 30 超卖")
    md.append("- 52w 位置: (current - low) / (high - low) × 100")
    md.append("")
    md.append("**数据来源 & 时间戳**:")
    md.append(f"- 行情: yfinance (约 15 分钟延迟)")
    md.append(f"- 报告生成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} JST")
    md.append("")
    md.append("**再次声明**: 本报告**不构成任何投资建议**。所有标记为 TRIM / ADD / HOLD 的输出仅基于"
              "硬编码规则，未考虑你的投资目标、风险承受能力、税务情况、个股的根本性变化（如新业务、并购、")
    md.append("管理层变动）。最终决策请独立判断，必要时咨询专业顾问。")
    md.append("")
    return "\n".join(md)


def save_report(content: str, report_date: date) -> Path:
    out_path = REPORTS_DIR / f"{report_date.isoformat()}_portfolio_analysis.md"
    out_path.write_text(content, encoding="utf-8")
    return out_path


def render_all_charts(portfolio: pd.DataFrame, sector_df: pd.DataFrame,
                      related_groups: list[dict], report_date: date) -> dict:
    asset_dir = ASSETS_DIR / report_date.isoformat()
    asset_dir.mkdir(parents=True, exist_ok=True)
    return {
        "sector_pie": render_sector_pie(sector_df, asset_dir / "sector_pie.png"),
        "pnl_bar": render_pnl_bar(portfolio, asset_dir / "pnl_bar.png"),
        "concentration": render_concentration_bar(related_groups, asset_dir / "concentration.png"),
    }
