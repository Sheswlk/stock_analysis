"""
Generate simulated price data for demo/testing when Yahoo Finance is unavailable.
Prices are randomized around realistic values for Japanese stocks.
"""

import random
import datetime
from price_fetcher import NIKKEI_TICKER


def generate_simulated_prices(holdings: list[dict], seed: int | None = None) -> dict[str, dict]:
    """
    Build synthetic price data for each holding.
    Daily changes are drawn from a normal distribution (mean 0%, std 1.8%).
    A few positions are forced to trigger anomalies for demonstration.
    """
    rng = random.Random(seed)
    today = datetime.date.today()

    prices: dict[str, dict] = {}

    for i, h in enumerate(holdings):
        ticker = h["code"]
        base_price = h["avg_cost"]

        # Simulate drift: price moved ±20% from average cost since purchase
        drift = rng.uniform(-0.20, 0.20)
        prev_close = base_price * (1 + drift)

        # Daily change: mostly small, with 2 forced outliers
        if i == 0:
            daily_change_pct = rng.uniform(3.2, 5.5)    # forced big gainer
        elif i == 1:
            daily_change_pct = rng.uniform(-4.8, -3.1)  # forced big loser
        else:
            daily_change_pct = rng.gauss(0.0, 1.2)

        close = prev_close * (1 + daily_change_pct / 100)

        prices[ticker] = {
            "close": round(close, 1),
            "prev_close": round(prev_close, 1),
            "change_pct": daily_change_pct,
            "date": today,
        }

    # Simulated Nikkei 225
    nikkei_prev = 38_500.0
    nikkei_daily = rng.gauss(0.3, 0.9)
    nikkei_close = nikkei_prev * (1 + nikkei_daily / 100)
    prices[NIKKEI_TICKER] = {
        "close": round(nikkei_close, 2),
        "prev_close": nikkei_prev,
        "change_pct": nikkei_daily,
        "date": today,
    }

    return prices
