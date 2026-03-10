#!/usr/bin/env python3

import json
import logging
import sys
import time
from datetime import datetime

import colorlog

from tools.scout_tool import scout_tool
from tools.analyst_tool import analyst_tool
from tools.executor_tool import executor_tool
from config import SCAN_INTERVAL, SYMBOL


def setup_logging() -> logging.Logger:
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        "%(log_color)s%(asctime)s %(message)s",
        datefmt="%H:%M:%S",
        log_colors={
            "DEBUG": "cyan",
            "INFO": "white",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "bold_red",
        },
    ))
    logger = logging.getLogger("arbitrage_bot")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    return logger


BLUE   = "\033[94m"
YELLOW = "\033[93m"
GREEN  = "\033[92m"
CYAN   = "\033[96m"
RED    = "\033[91m"
BOLD   = "\033[1m"
RESET  = "\033[0m"
DIM    = "\033[2m"


def print_banner():
    print(f"\n{BOLD}{CYAN}{'=' * 70}")
    print(f"  MULTI-AGENT CRYPTO ARBITRAGE BOT")
    print(f"  Pair: {SYMBOL}  |  Mode: MOCK / PAPER TRADING")
    print(f"  Scan Interval: {SCAN_INTERVAL}s  |  Exchanges: Binance + Coinbase")
    print(f"  Agents: Scout -> Analyst -> Executor (Sequential Pipeline)")
    print(f"{'=' * 70}{RESET}\n")


def print_separator():
    print(f"{DIM}{'-' * 70}{RESET}")


def run_scout() -> dict | None:
    now = datetime.now().strftime("%H:%M:%S")
    try:
        raw = scout_tool.run("fetch prices")
        data = json.loads(raw)

        if "error" in data:
            print(f"{RED}{now} [SCOUT]     {data['error']}{RESET}")
            return None

        buy_ex = data.get("buy_exchange", "?").capitalize()
        sell_ex = data.get("sell_exchange", "?").capitalize()
        buy_price = data.get("buy_price", 0)
        sell_price = data.get("sell_price", 0)
        gap = data.get("gap", 0)

        print(
            f"{BLUE}{now} [SCOUT]     "
            f"{SYMBOL} -> {buy_ex}: ${buy_price:,.2f} | "
            f"{sell_ex}: ${sell_price:,.2f} | "
            f"Gap: ${gap:,.2f}{RESET}"
        )
        return data

    except Exception as e:
        print(f"{RED}{now} [SCOUT]     Error: {e}{RESET}")
        return None


def run_analyst(scout_data: dict) -> dict | None:
    now = datetime.now().strftime("%H:%M:%S")
    try:
        raw = analyst_tool.run(json.dumps(scout_data))
        data = json.loads(raw)

        if "error" in data:
            print(f"{YELLOW}{now} [ANALYST]   {data['error']}{RESET}")
            return None

        total_fees = data.get("total_fees", 0)
        slippage = data.get("slippage_cost", 0)
        net_profit = data.get("net_profit", 0)
        recommended = data.get("trade_recommended", False)

        status = "PASS" if recommended else "FAIL"
        print(
            f"{YELLOW}{now} [ANALYST]   "
            f"Fees: ${total_fees:.2f} | "
            f"Slippage: ${slippage:.2f} | "
            f"Net Profit: ${net_profit:.2f} [{status}]{RESET}"
        )
        return data

    except Exception as e:
        print(f"{RED}{now} [ANALYST]   Error: {e}{RESET}")
        return None


def run_executor(analyst_data: dict) -> dict | None:
    now = datetime.now().strftime("%H:%M:%S")
    try:
        raw = executor_tool.run(json.dumps(analyst_data))
        data = json.loads(raw)

        if data.get("trade_executed"):
            buy_vol = data.get("buy_volume", 0)
            sell_vol = data.get("sell_volume", 0)
            min_vol = min(buy_vol, sell_vol)
            portfolio = data.get("portfolio", {})

            print(
                f"{GREEN}{now} [EXECUTOR]  "
                f"Liquidity OK (Vol: {min_vol:,.0f} BTC) -> "
                f"MOCK TRADE EXECUTED{RESET}"
            )
            print(
                f"{CYAN}{now} [PORTFOLIO] "
                f"Balance: ${portfolio.get('balance', 0):,.2f} | "
                f"Trades: {portfolio.get('total_trades', 0)} | "
                f"Win Rate: {portfolio.get('win_rate', 0):.0f}%{RESET}"
            )
        else:
            reason = data.get("reason", "Unknown")
            print(f"{DIM}{now} [EXECUTOR]  {reason}{RESET}")

        return data

    except Exception as e:
        print(f"{RED}{now} [EXECUTOR]  Error: {e}{RESET}")
        return None


def run_cycle(cycle_num: int) -> None:
    now = datetime.now().strftime("%H:%M:%S")
    print(f"\n{BOLD}{CYAN}{now} === Cycle #{cycle_num} ==={RESET}")

    scout_data = run_scout()
    if scout_data is None:
        print_separator()
        return

    analyst_data = run_analyst(scout_data)
    if analyst_data is None:
        print_separator()
        return

    run_executor(analyst_data)
    print_separator()


def main():
    print_banner()
    setup_logging()

    cycle_num = 0

    try:
        while True:
            cycle_num += 1
            try:
                run_cycle(cycle_num)
            except KeyboardInterrupt:
                raise
            except Exception as e:
                now = datetime.now().strftime("%H:%M:%S")
                print(f"{RED}{now} [ERROR]     Cycle {cycle_num} failed: {e}{RESET}")

            print(f"{DIM}  Next scan in {SCAN_INTERVAL}s...{RESET}")
            time.sleep(SCAN_INTERVAL)

    except KeyboardInterrupt:
        print(f"\n{BOLD}{YELLOW}Bot stopped by user (Ctrl+C){RESET}")
        print(f"{GREEN}All trades were mock -- no real orders placed.{RESET}\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
