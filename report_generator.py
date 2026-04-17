"""Generate a daily portfolio analysis report in Chinese."""

import datetime


def _fmt_jpy(value: float) -> str:
    """Format a JPY amount with thousands separator."""
    return f"¥{value:,.0f}"


def _fmt_pct(value: float) -> str:
    """Format a percentage with sign and 2 decimal places."""
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.2f}%"


def _pnl_tag(value: float) -> str:
    """Return 盈 / 亏 tag based on sign."""
    return "盈利" if value >= 0 else "亏损"


def generate_report(
    holdings: list[dict],
    prices: dict[str, dict],
    report_date: datetime.date | None = None,
) -> str:
    """
    Build the full Chinese daily analysis report.

    Parameters
    ----------
    holdings  : enriched holding dicts (output of price_fetcher.enrich_holdings)
    prices    : raw price dict from price_fetcher.fetch_prices (used for Nikkei)
    report_date: override date; defaults to today
    """
    from price_fetcher import NIKKEI_TICKER

    if report_date is None:
        report_date = datetime.date.today()

    date_str = report_date.strftime("%Y年%m月%d日")

    valid = [h for h in holdings if h.get("market_value") is not None]
    invalid = [h for h in holdings if h.get("market_value") is None]

    # ── Section 0: header ──────────────────────────────────────────────────────
    lines = [
        "=" * 60,
        f"  股票组合每日分析报告",
        f"  {date_str}",
        "=" * 60,
        "",
    ]

    # ── Section 1: 整体组合概况 ────────────────────────────────────────────────
    total_market_value = sum(h["market_value"] for h in valid)
    total_cost_basis = sum(h["cost_basis"] for h in valid)
    total_unrealized_pnl = total_market_value - total_cost_basis
    total_unrealized_pnl_pct = (
        total_unrealized_pnl / total_cost_basis * 100 if total_cost_basis else 0.0
    )

    # Weighted daily change: weight by market value
    if valid:
        weighted_change = sum(
            h["change_pct"] * h["market_value"] for h in valid if h.get("change_pct") is not None
        ) / total_market_value if total_market_value else 0.0
    else:
        weighted_change = 0.0

    lines += [
        "【一、整体组合概况】",
        f"  持仓股票数量   : {len(valid)} 只",
        f"  组合总市值     : {_fmt_jpy(total_market_value)}",
        f"  总成本         : {_fmt_jpy(total_cost_basis)}",
        f"  含み損益合计   : {_fmt_jpy(total_unrealized_pnl)}  ({_fmt_pct(total_unrealized_pnl_pct)})  [{_pnl_tag(total_unrealized_pnl)}]",
        f"  当日整体涨跌幅 : {_fmt_pct(weighted_change)}",
        "",
    ]

    if invalid:
        lines.append(f"  ⚠ 以下股票未能获取行情，已从计算中排除:")
        for h in invalid:
            lines.append(f"    · {h['name']} ({h['code']})")
        lines.append("")

    # ── Section 2: 当日表现 ────────────────────────────────────────────────────
    ranked = sorted(
        [h for h in valid if h.get("change_pct") is not None],
        key=lambda x: x["change_pct"],
        reverse=True,
    )

    lines.append("【二、当日表现排行】")

    top3 = ranked[:3]
    bottom3 = ranked[-3:][::-1]  # worst first among the tail

    lines.append("  ▲ 表现最好的3只:")
    for i, h in enumerate(top3, 1):
        lines.append(
            f"    {i}. {h['name']} ({h['code']})"
            f"  {_fmt_pct(h['change_pct'])}"
            f"  收盘价: {_fmt_jpy(h['current_price'])}"
        )

    lines.append("")
    lines.append("  ▼ 表现最差的3只:")
    for i, h in enumerate(bottom3, 1):
        lines.append(
            f"    {i}. {h['name']} ({h['code']})"
            f"  {_fmt_pct(h['change_pct'])}"
            f"  收盘价: {_fmt_jpy(h['current_price'])}"
        )
    lines.append("")

    # ── Section 3: 异常波动提示 ────────────────────────────────────────────────
    threshold = 3.0
    anomalies = [h for h in valid if h.get("change_pct") is not None and abs(h["change_pct"]) >= threshold]
    anomalies.sort(key=lambda x: abs(x["change_pct"]), reverse=True)

    lines.append("【三、异常波动提示（单日涨跌幅超过±3%）】")
    if anomalies:
        for h in anomalies:
            direction = "大涨" if h["change_pct"] > 0 else "大跌"
            lines.append(
                f"  ！ {h['name']} ({h['code']})  {direction} {_fmt_pct(h['change_pct'])}"
                f"  — 当前市值 {_fmt_jpy(h['market_value'])}"
            )
    else:
        lines.append("  ✓ 今日无单日涨跌幅超过 ±3% 的异常波动个股。")
    lines.append("")

    # ── Section 4: 日経225表现 ────────────────────────────────────────────────
    nikkei_data = prices.get(NIKKEI_TICKER)
    lines.append("【四、日经225指数当日表现及与组合的对比】")
    if nikkei_data:
        n_close = nikkei_data["close"]
        n_change = nikkei_data["change_pct"]
        diff = weighted_change - n_change
        comparison = "跑赢" if diff > 0 else ("跑输" if diff < 0 else "持平")
        lines += [
            f"  日经225 收盘点位  : {n_close:,.2f} 点",
            f"  日经225 当日涨跌  : {_fmt_pct(n_change)}",
            f"  组合当日加权涨跌  : {_fmt_pct(weighted_change)}",
            f"  相对日经225       : {comparison}指数  差异 {_fmt_pct(diff)}",
        ]
    else:
        lines.append("  ⚠ 无法获取日经225指数数据。")
    lines.append("")

    # ── Section 5: 风险提示 ────────────────────────────────────────────────────
    lines.append("【五、基于当日市场情况的风险提示】")
    risk_notes = _generate_risk_notes(holdings=valid, nikkei_data=nikkei_data, weighted_change=weighted_change)
    for note in risk_notes:
        lines.append(f"  · {note}")
    lines.append("")

    # ── Appendix: Full holdings table ─────────────────────────────────────────
    lines.append("【附录：完整持仓明细】")
    lines.append(
        f"  {'銘柄名':<12} {'代码':<10} {'保有株数':>8} {'均价':>10} "
        f"{'现价':>10} {'当日涨跌':>9} {'市值':>12} {'含み損益':>12} {'盈亏%':>8}"
    )
    lines.append("  " + "-" * 95)
    for h in sorted(valid, key=lambda x: x.get("market_value", 0), reverse=True):
        lines.append(
            f"  {h['name']:<12} {h['code']:<10} {h['shares']:>8,.0f} "
            f"{h['avg_cost']:>10,.1f} {h['current_price']:>10,.1f} "
            f"{_fmt_pct(h['change_pct']):>9} {_fmt_jpy(h['market_value']):>12} "
            f"{_fmt_jpy(h['unrealized_pnl']):>12} {_fmt_pct(h['unrealized_pnl_pct']):>8}"
        )
    lines.append("")
    lines.append("=" * 60)
    lines.append(f"  报告生成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 60)

    return "\n".join(lines)


def _generate_risk_notes(
    holdings: list[dict],
    nikkei_data: dict | None,
    weighted_change: float,
) -> list[str]:
    """Generate contextual risk notes based on the day's data."""
    notes = []

    # Market-wide direction
    if nikkei_data:
        n_change = nikkei_data["change_pct"]
        if n_change <= -2.0:
            notes.append(
                f"日经225今日下跌 {_fmt_pct(n_change)}，市场整体承压，注意系统性风险。"
            )
        elif n_change >= 2.0:
            notes.append(
                f"日经225今日上涨 {_fmt_pct(n_change)}，市场情绪偏好，但需警惕追高风险。"
            )

    # Portfolio volatility vs index
    if nikkei_data:
        diff = abs(weighted_change - nikkei_data["change_pct"])
        if diff >= 2.0:
            notes.append(
                f"组合表现与日经225偏差较大（{_fmt_pct(diff)}），请检查个股是否有重大消息驱动。"
            )

    # Concentration risk: largest position > 30% of total market value
    total_mv = sum(h["market_value"] for h in holdings)
    for h in holdings:
        weight = h["market_value"] / total_mv * 100 if total_mv else 0
        if weight >= 30:
            notes.append(
                f"{h['name']} 占组合市值约 {weight:.1f}%，持仓集中度较高，注意分散风险。"
            )

    # Large unrealized loss positions (< -10%)
    loss_positions = [h for h in holdings if h.get("unrealized_pnl_pct") is not None and h["unrealized_pnl_pct"] <= -10]
    if loss_positions:
        names = "、".join(h["name"] for h in loss_positions)
        notes.append(
            f"以下个股浮亏超过 10%，建议关注止损策略：{names}。"
        )

    # Large single-day drop in portfolio
    if weighted_change <= -2.0:
        notes.append(
            f"组合今日整体下跌 {_fmt_pct(weighted_change)}，短期波动加大，建议保持冷静，避免恐慌性操作。"
        )

    # Anomaly count
    anomaly_count = sum(1 for h in holdings if h.get("change_pct") is not None and abs(h["change_pct"]) >= 3.0)
    if anomaly_count >= 3:
        notes.append(
            f"今日有 {anomaly_count} 只个股出现超过 ±3% 的较大波动，市场分化明显，请关注个股基本面变化。"
        )

    if not notes:
        notes.append("今日市场整体运行平稳，暂无特别需要关注的风险事项，请继续保持长期投资纪律。")

    return notes
