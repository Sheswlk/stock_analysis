"""Read stock holdings from a Notion database."""

import os
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()

NOTION_API_KEY = os.getenv("NOTION_API_KEY")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")


def get_holdings() -> list[dict]:
    """
    Fetch all stock holdings from the Notion database.

    Expected columns: 銘柄名, 証券コード, 平均取得株価, 保有株数

    Returns a list of dicts:
        {
            "name": str,        # 銘柄名
            "code": str,        # 証券コード (e.g. "7203" or "7203.T")
            "avg_cost": float,  # 平均取得株価 (JPY)
            "shares": float,    # 保有株数
        }
    """
    if not NOTION_API_KEY:
        raise EnvironmentError("NOTION_API_KEY is not set. Check your .env file.")
    if not NOTION_DATABASE_ID:
        raise EnvironmentError("NOTION_DATABASE_ID is not set. Check your .env file.")

    client = Client(auth=NOTION_API_KEY)

    holdings = []
    cursor = None

    while True:
        kwargs = {"database_id": NOTION_DATABASE_ID, "page_size": 100}
        if cursor:
            kwargs["start_cursor"] = cursor

        response = client.databases.query(**kwargs)

        for page in response.get("results", []):
            props = page.get("properties", {})
            holding = _parse_page(props)
            if holding:
                holdings.append(holding)

        if not response.get("has_more"):
            break
        cursor = response.get("next_cursor")

    return holdings


def _extract_text(prop: dict) -> str:
    """Extract plain text from a Notion title or rich_text property."""
    prop_type = prop.get("type")
    items = prop.get(prop_type, [])
    return "".join(block.get("plain_text", "") for block in items).strip()


def _extract_number(prop: dict) -> float | None:
    """Extract a number value from a Notion number property."""
    return prop.get("number")


def _parse_page(props: dict) -> dict | None:
    """Parse a Notion page's properties into a holding dict."""
    name_prop = props.get("銘柄名") or props.get("name") or props.get("Name")
    code_prop = props.get("証券コード") or props.get("code") or props.get("Code")
    cost_prop = props.get("平均取得株価") or props.get("avg_cost")
    shares_prop = props.get("保有株数") or props.get("shares")

    if not all([name_prop, code_prop, cost_prop, shares_prop]):
        return None

    name = _extract_text(name_prop)
    code_raw = _extract_text(code_prop)
    avg_cost = _extract_number(cost_prop)
    shares = _extract_number(shares_prop)

    if not name or not code_raw or avg_cost is None or shares is None:
        return None

    # Normalise ticker: Japanese stocks need ".T" suffix for Yahoo Finance
    code = _normalise_ticker(code_raw)

    return {
        "name": name,
        "code": code,
        "avg_cost": float(avg_cost),
        "shares": float(shares),
    }


def _normalise_ticker(code: str) -> str:
    """Append .T for pure-numeric Japanese stock codes."""
    code = code.strip().upper()
    if code.isdigit():
        return f"{code}.T"
    if code.endswith(".T") or "." in code:
        return code
    return f"{code}.T"
