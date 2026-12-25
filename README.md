# Latent

**A BTC/USDT paper-trading simulator that shows why a price gap can disappear after fees.**

[Open the dashboard](https://nithis-057.github.io/Latent/) · [Watch the original CLI demo](https://github.com/user-attachments/assets/4d10b47c-5d65-4c3d-b734-38730368b918) · [Read the calculation tests](engine.test.cjs)


The dashboard opens with five minutes of seeded synthetic quotes. Pause the feed, inspect a trade in **Trade history**, then try increasing the minimum profit in **Simulation settings**. The same starting sequence makes the two runs comparable.

## How a scan works

```mermaid
flowchart TD
  A[Binance and Coinbase quotes] --> B[Scout compares bids and asks]
  B --> C[Analyst subtracts fees and slippage]
  C --> D{Meets profit threshold?}
  D -->|No| E[Log skipped scan]
  D -->|Yes| F{Executor checks liquidity}
  F -->|Low| E
  F -->|Sufficient| G[Update paper balance]
```

The chart plots the midpoint on each venue. Each trade uses the buy venue's ask and the sell venue's bid. The spread column is per BTC. Costs and net estimates apply to the selected trade size.

### A worked scan

Buying 0.01 BTC at 60,000 USDT on Binance and selling at 61,000 on Coinbase gives a gross difference of 10 USDT.

| Component | USDT |
| --- | ---: |
| Gross difference | 10.000 |
| Binance fee at 0.1% | −0.600 |
| Coinbase fee at 0.5% | −3.050 |
| Assumed slippage at 0.05% per side | −0.605 |
| Net estimate rounded to cents | **5.75** |

That clears the default 5 USDT threshold. Both venues must also report at least 100 BTC in 24-hour volume. The browser checks the paper balance before crediting a fill.

## Run the dashboard

Open [docs/index.html](docs/index.html) locally or serve the folder with Python.

```sh
python3 -m http.server 8000 --directory docs
```

Open http://localhost:8000. The static site runs without a build step. Run the calculation tests with Node.js 20 or newer.

```sh
node --test engine.test.cjs
```

- **Synthetic demo** generates repeatable prices with intentionally exaggerated gaps. Its returns do not represent market performance.
- **Live public quotes** requests Binance and Coinbase directly from your browser. Network, regional or browser restrictions may prevent access. Failed scans show a retry message and never substitute generated prices.
- **Session state** starts at 10,000 USDT. Reset, settings changes and page reloads clear it. The log retains up to 1,201 scans. Chart ranges show the available portion of the selected period.

## Run the Python scanner

Use Python 3.12 in a fresh virtual environment.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

The CLI calls the three CrewAI tools directly. The Scout uses CCXT to fetch public quotes concurrently, the Analyst applies the rates in [config.py](config.py), and the Executor writes simulated fills to [mock_portfolio.json](mock_portfolio.json). Press Ctrl+C to stop.

The browser implements the same default fee and threshold rules in [engine.js](docs/engine.js) independently of the CLI. It does not read or modify the CLI portfolio. Neither version submits orders. Fees are illustrative, 24-hour volume is only a proxy for liquidity, and the model assumes immediate fills without transfer delays, order book depth or inventory rebalancing.
