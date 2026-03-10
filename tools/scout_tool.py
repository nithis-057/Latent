
import asyncio
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone

import ccxt.async_support as ccxt_async
from crewai.tools import tool

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import SYMBOL, EXCHANGES


@dataclass
class PriceSnapshot:
    symbol: str
    exchange: str
    bid: float
    ask: float
    timestamp: str
    volume: float


async def _fetch_ticker(exchange_id: str, symbol: str) -> PriceSnapshot:
    exchange_class = getattr(ccxt_async, exchange_id)
    exchange = exchange_class({"enableRateLimit": True})
    try:
        ticker = await exchange.fetch_ticker(symbol)
        return PriceSnapshot(
            symbol=symbol,
            exchange=exchange_id,
            bid=ticker.get("bid", 0.0) or 0.0,
            ask=ticker.get("ask", 0.0) or 0.0,
            timestamp=datetime.now(timezone.utc).isoformat(),
            volume=ticker.get("baseVolume", 0.0) or 0.0,
        )
    finally:
        await exchange.close()


async def _fetch_all_prices() -> list[PriceSnapshot]:
    tasks = [_fetch_ticker(ex, SYMBOL) for ex in EXCHANGES]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    snapshots = []
    for r in results:
        if isinstance(r, PriceSnapshot):
            snapshots.append(r)
        else:
            print(f"  Exchange fetch error: {r}")
    return snapshots


@tool("scout_tool")
def scout_tool(query: str) -> str:
    """
    Fetches live BTC/USDT bid/ask prices and 24h volume from Binance and
    Coinbase simultaneously. Returns price snapshots and the detected gap.
    Input: any string (ignored, tool is self-contained).
    """
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                snapshots = pool.submit(asyncio.run, _fetch_all_prices()).result()
        else:
            snapshots = loop.run_until_complete(_fetch_all_prices())
    except RuntimeError:
        snapshots = asyncio.run(_fetch_all_prices())

    if len(snapshots) < 2:
        return json.dumps({
            "error": "Could not fetch prices from both exchanges",
            "snapshots": [asdict(s) for s in snapshots],
        })

    s1, s2 = snapshots[0], snapshots[1]
    if s1.bid > s2.ask:
        buy_exchange, sell_exchange = s2, s1
    elif s2.bid > s1.ask:
        buy_exchange, sell_exchange = s1, s2
    else:
        buy_exchange, sell_exchange = s1, s2

    gap = sell_exchange.bid - buy_exchange.ask

    result = {
        "snapshots": [asdict(s) for s in snapshots],
        "buy_exchange": buy_exchange.exchange,
        "buy_price": buy_exchange.ask,
        "sell_exchange": sell_exchange.exchange,
        "sell_price": sell_exchange.bid,
        "gap": round(gap, 2),
        "buy_volume": buy_exchange.volume,
        "sell_volume": sell_exchange.volume,
    }
    return json.dumps(result)
