# Binance Futures Testnet Trading Bot

A lightweight Python CLI for placing orders on [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC-SHA256 auth)
│   ├── orders.py          # Order placement logic
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Rotating file + console logging
├── logs/                  # Auto-created on first run
│   └── trading_bot.log
├── cli.py                 # CLI entry point (argparse)
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Navigate to **API Key** section and generate a key pair

### 2. Install Dependencies

```bash
cd trading_bot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
# Edit .env and fill in your API key and secret
```

`.env` file:
```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

---

## Usage

All commands are run from the `trading_bot/` directory.

### Place a MARKET order

```bash
# Buy 0.01 BTC at market price
python3 cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Sell 0.01 BTC at market price
python3 cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
# Buy 0.01 BTC at $30,000
python3 cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 30000

# Sell 0.01 BTC at $70,000
python3 cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000
```

### Place a STOP order (Bonus)

Binance Futures Testnet does not support stop orders on the standard `/fapi/v1/order` endpoint — they require the Algo Order API which is not available on testnet. Stop order support is noted as a known testnet limitation.

### Enhanced CLI UX (Bonus)

```bash
# Confirmation prompt before every order (press y/n)
python3 cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Skip confirmation with --yes flag
python3 cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --yes

# Show version
python3 cli.py --version
```

### Help

```bash
python3 cli.py --help
```

---

## Output Example

```
┌─────────────────────────────┐
│        Order Request        │
├──────────┬──────────────────┤
│ Symbol   │ BTCUSDT          │
│ Side     │ BUY              │
│ Type     │ MARKET           │
│ Quantity │ 0.01             │
└──────────┴──────────────────┘

┌──────────────────────────────────┐
│          Order Response          │
├──────────────┬───────────────────┤
│ Order ID     │ 3847291023        │
│ Symbol       │ BTCUSDT           │
│ Side         │ BUY               │
│ Type         │ MARKET            │
│ Status       │ FILLED            │
│ Quantity     │ 0.01              │
│ Executed Qty │ 0.01              │
│ Avg Price    │ 43215.30          │
└──────────────┴───────────────────┘

✓ Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot.log` (auto-created). The file rotates at 5 MB, keeping 3 backups.

- **DEBUG** level in file — full request/response details including raw params and response body
- **INFO** level on console — order summaries and outcomes
- **ERROR** — API errors, network failures

The `logs/` directory is intentionally **tracked in git** so sample log files can be committed as required by the spec. `.env` is gitignored — credentials are never committed.

### Generating sample logs

After adding your testnet keys to `.env`, run:

```bash
python3 run_sample_orders.py
```

This fires one MARKET and one LIMIT order and writes full DEBUG output to `logs/trading_bot.log`.

---

## Assumptions

- Only USDT-M Futures (not COIN-M) are targeted; the base URL is `https://testnet.binancefuture.com`.
- LIMIT orders use `timeInForce=GTC` (Good Till Cancelled) by default.
- Quantity and price precision must match the symbol's exchange filters; if Binance rejects with a precision error, adjust your input accordingly (e.g. `0.001` instead of `0.0012345`).
- Credentials are loaded from a `.env` file or environment variables — never hard-coded.
- `.env` is in `.gitignore`. Only `.env.example` (with placeholder values) is committed.
