import json
from crewai.tools import tool

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import TRADE_SIZE, FEES, SLIPPAGE, MIN_PROFIT_THRESHOLD


@tool("analyst_tool")
def analyst_tool(scout_data: str) -> str:
    """
    Analyzes the price gap data from the Scout tool.
    Calculates gross profit, exchange fees, slippage cost, and net profit
    for a 0.01 BTC trade. Only recommends a trade if net profit exceeds $5.
    Input: JSON string from scout_tool output.
    """
    try:
        data = json.loads(scout_data)
    except (json.JSONDecodeError, TypeError):
        return json.dumps({"error": "Invalid input", "trade_recommended": False})

    if "error" in data:
        return json.dumps({"error": data["error"], "trade_recommended": False})

    buy_exchange = data.get("buy_exchange", "unknown")
    sell_exchange = data.get("sell_exchange", "unknown")
    buy_price = float(data.get("buy_price", 0))
    sell_price = float(data.get("sell_price", 0))
    gap = float(data.get("gap", 0))
    buy_volume = float(data.get("buy_volume", 0))
    sell_volume = float(data.get("sell_volume", 0))

    gross_profit = gap * TRADE_SIZE

    buy_fee_rate = FEES.get(buy_exchange, 0.001)
    sell_fee_rate = FEES.get(sell_exchange, 0.001)

    buy_fee = buy_price * TRADE_SIZE * buy_fee_rate
    sell_fee = sell_price * TRADE_SIZE * sell_fee_rate
    total_fees = buy_fee + sell_fee

    slippage_cost = (buy_price + sell_price) * TRADE_SIZE * SLIPPAGE

    net_profit = gross_profit - total_fees - slippage_cost

    trade_recommended = net_profit >= MIN_PROFIT_THRESHOLD

    result = {
        "buy_exchange": buy_exchange,
        "sell_exchange": sell_exchange,
        "buy_price": round(buy_price, 2),
        "sell_price": round(sell_price, 2),
        "gap": round(gap, 2),
        "trade_size": TRADE_SIZE,
        "gross_profit": round(gross_profit, 2),
        "buy_fee": round(buy_fee, 2),
        "sell_fee": round(sell_fee, 2),
        "total_fees": round(total_fees, 2),
        "slippage_cost": round(slippage_cost, 2),
        "net_profit": round(net_profit, 2),
        "trade_recommended": trade_recommended,
        "min_threshold": MIN_PROFIT_THRESHOLD,
        "buy_volume": buy_volume,
        "sell_volume": sell_volume,
    }
    return json.dumps(result)
