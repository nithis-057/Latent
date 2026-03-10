import json
import os
from crewai.tools import tool

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import MIN_VOLUME

PORTFOLIO_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_portfolio.json")


def _load_portfolio() -> dict:
    try:
        with open(PORTFOLIO_PATH, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"balance": 10000.00, "total_trades": 0, "wins": 0, "win_rate": 0.0}


def _save_portfolio(portfolio: dict) -> None:
    with open(PORTFOLIO_PATH, "w") as f:
        json.dump(portfolio, f, indent=4)


@tool("executor_tool")
def executor_tool(analyst_data: str) -> str:
    """
    Executes a mock trade based on the Analyst's recommendation.
    Checks 24h volume on both exchanges exceeds 100 BTC.
    If trade is recommended and liquidity is sufficient, logs a mock trade
    and updates mock_portfolio.json. Never places real orders.
    Input: JSON string from analyst_tool output.
    """
    try:
        data = json.loads(analyst_data)
    except (json.JSONDecodeError, TypeError):
        return json.dumps({"error": "Invalid input", "trade_executed": False})

    trade_recommended = data.get("trade_recommended", False)
    if not trade_recommended:
        net_profit = data.get("net_profit", 0)
        return json.dumps({
            "trade_executed": False,
            "reason": f"Trade not recommended -- net profit ${net_profit:.2f} below threshold",
        })

    buy_volume = float(data.get("buy_volume", 0))
    sell_volume = float(data.get("sell_volume", 0))

    if buy_volume < MIN_VOLUME or sell_volume < MIN_VOLUME:
        return json.dumps({
            "trade_executed": False,
            "reason": f"Insufficient liquidity -- Buy vol: {buy_volume:.0f} BTC, Sell vol: {sell_volume:.0f} BTC (min: {MIN_VOLUME} BTC)",
        })

    net_profit = float(data.get("net_profit", 0))
    buy_exchange = data.get("buy_exchange", "unknown")
    sell_exchange = data.get("sell_exchange", "unknown")
    buy_price = data.get("buy_price", 0)
    sell_price = data.get("sell_price", 0)

    portfolio = _load_portfolio()
    portfolio["balance"] = round(portfolio["balance"] + net_profit, 2)
    portfolio["total_trades"] += 1
    if net_profit > 0:
        portfolio["wins"] += 1
    portfolio["win_rate"] = round(
        (portfolio["wins"] / portfolio["total_trades"]) * 100, 2
    ) if portfolio["total_trades"] > 0 else 0.0
    _save_portfolio(portfolio)

    result = {
        "trade_executed": True,
        "buy_exchange": buy_exchange,
        "sell_exchange": sell_exchange,
        "buy_price": buy_price,
        "sell_price": sell_price,
        "net_profit": round(net_profit, 2),
        "buy_volume": buy_volume,
        "sell_volume": sell_volume,
        "portfolio": portfolio,
    }
    return json.dumps(result)
