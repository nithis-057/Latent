from crewai import Agent
from tools.scout_tool import scout_tool
from tools.analyst_tool import analyst_tool
from tools.executor_tool import executor_tool


def create_scout_agent() -> Agent:
    return Agent(
        role="Market Scout",
        goal=(
            "Fetch live BTC/USDT bid, ask, and 24h volume from Binance and "
            "Coinbase simultaneously. Detect and report any price gap."
        ),
        backstory=(
            "You are a high-speed market data scout. Your job is to "
            "continuously monitor cryptocurrency prices across exchanges "
            "and detect arbitrage opportunities by finding price gaps."
        ),
        tools=[scout_tool],
        verbose=False,
        allow_delegation=False,
    )


def create_analyst_agent() -> Agent:
    return Agent(
        role="Arbitrage Analyst",
        goal=(
            "Evaluate the profitability of the price gap detected by the Scout. "
            "Calculate net profit after fees (Binance 0.1%, Coinbase 0.5%) "
            "and slippage (0.05%) for a 0.01 BTC trade."
        ),
        backstory=(
            "You are a quantitative analyst specializing in crypto arbitrage. "
            "You rigorously compute fees, slippage, and net profit to determine "
            "if a trade is worth executing. You only pass forward trades that "
            "exceed the $5 minimum profit threshold."
        ),
        tools=[analyst_tool],
        verbose=False,
        allow_delegation=False,
    )


def create_executor_agent() -> Agent:
    return Agent(
        role="Trade Executor",
        goal=(
            "Execute mock trades for profitable arbitrage opportunities. "
            "Check liquidity (24h volume > 100 BTC on both exchanges) before "
            "executing. Log mock trades and update the portfolio balance."
        ),
        backstory=(
            "You are a disciplined trade executor. You verify liquidity before "
            "executing any trade, then log mock trades with full details. "
            "You never place real orders. All trades are paper/mock only. "
            "You update the portfolio file to track running performance."
        ),
        tools=[executor_tool],
        verbose=False,
        allow_delegation=False,
    )
