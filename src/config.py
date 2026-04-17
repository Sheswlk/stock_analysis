"""Project paths and constants."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PORTFOLIO_CSV = DATA_DIR / "portfolio.csv"
SNAPSHOTS_DIR = DATA_DIR / "snapshots"
PRICES_DIR = DATA_DIR / "prices"
REPORTS_DIR = ROOT / "reports"
ASSETS_DIR = REPORTS_DIR / "assets"

for d in (SNAPSHOTS_DIR, PRICES_DIR, ASSETS_DIR):
    d.mkdir(parents=True, exist_ok=True)

SECTORS = (
    "Gaming", "Electronics", "Consumer", "Internet",
    "Entertainment", "Building", "Trading", "Retail", "Airlines",
)

RELATED_GROUPS = {
    "Airlines (JAL+ANA)": ["9201.T", "9202.T"],
    "Trading (商社)": ["8001.T", "8053.T", "8058.T"],
    "Consumer (内需+中華)": ["4452.T", "4911.T", "2802.T", "2897.T"],
    "Entertainment IP": ["7974.T", "4661.T", "3659.T", "9984.T"],
    "Electronics (輸出/半導体)": ["6758.T", "6762.T", "6971.T", "4901.T", "7752.T"],
}

ADVISOR_THRESHOLDS = {
    "single_position_trim_pct": 15.0,
    "sector_trim_pct": 30.0,
    "stoploss_return_pct": -25.0,
    "deep_value_return_pct": -20.0,
    "overbought_rsi": 70.0,
    "oversold_rsi": 30.0,
    "value_per_ratio_to_sector": 0.7,
    "expensive_per_ratio_to_sector": 1.5,
    "low_52w_pct": 30.0,
    "high_52w_pct": 80.0,
    "concentration_warn_hhi": 0.18,
}

SECTOR_PER_BENCHMARKS = {
    "Gaming": 18.0,
    "Electronics": 16.0,
    "Consumer": 22.0,
    "Internet": 20.0,
    "Entertainment": 30.0,
    "Building": 14.0,
    "Trading": 9.5,
    "Retail": 18.0,
    "Airlines": 12.0,
}
