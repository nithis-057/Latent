
from crewai import Task, Agent


def create_scout_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Use the scout_tool to fetch live BTC/USDT prices from Binance "
            "and Coinbase. Return the raw JSON output from the tool directly, "
            "without any modification or additional text. The output must be "
            "valid JSON containing snapshots, buy/sell exchange, prices, gap, "
            "and volumes."
        ),
        expected_output=(
            "Raw JSON string from scout_tool containing: snapshots array, "
            "buy_exchange, buy_price, sell_exchange, sell_price, gap, "
            "buy_volume, sell_volume."
        ),
        agent=agent,
    )


def create_analyst_task(agent: Agent, scout_task: Task) -> Task:
    return Task(
        description=(
            "Take the JSON output from the Scout task and pass it directly "
            "to the analyst_tool as input. Return the raw JSON output from "
            "the tool directly, without any modification. The tool will "
            "calculate gross profit, fees, slippage, and net profit."
        ),
        expected_output=(
            "Raw JSON string from analyst_tool containing: buy_exchange, "
            "sell_exchange, prices, gross_profit, total_fees, slippage_cost, "
            "net_profit, trade_recommended."
        ),
        agent=agent,
        context=[scout_task],
    )


def create_executor_task(agent: Agent, analyst_task: Task) -> Task:
    return Task(
        description=(
            "Take the JSON output from the Analyst task and pass it directly "
            "to the executor_tool as input. Return the raw JSON output from "
            "the tool directly, without any modification. The tool will check "
            "liquidity and execute a mock trade if conditions are met."
        ),
        expected_output=(
            "Raw JSON string from executor_tool containing: trade_executed, "
            "trade details, net_profit, and updated portfolio."
        ),
        agent=agent,
        context=[analyst_task],
    )
