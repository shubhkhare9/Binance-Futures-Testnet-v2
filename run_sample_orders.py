"""
Run this once after adding real testnet keys to .env.
It places one MARKET and one LIMIT order and prints the log file path.

Usage:
    python3 run_sample_orders.py
"""
import os
import sys

from dotenv import load_dotenv
from rich.console import Console

from bot.client import BinanceClient, BinanceAPIError
from bot.orders import place_order
from bot.validators import ValidationError

load_dotenv()
console = Console()

API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")

if not API_KEY or not API_SECRET or "your_testnet" in API_KEY:
    console.print("[bold red]Error:[/] Add real testnet keys to .env first.")
    sys.exit(1)

SYMBOL = "BTCUSDT"
MARKET_QTY = "0.001"
LIMIT_QTY = "0.01"       # 0.01 BTC * ~$60k = ~$600, well above $50 minimum notional
LIMIT_PRICE = "10000"   # Far below market — will rest as open order on testnet

orders = [
    dict(side="BUY",  order_type="MARKET", qty=MARKET_QTY, price=None,        stop_price=None),
    dict(side="BUY",  order_type="LIMIT",  qty=LIMIT_QTY,  price=LIMIT_PRICE, stop_price=None),
]

with BinanceClient(API_KEY, API_SECRET) as client:
    for cfg in orders:
        console.rule(f"[bold]{cfg['side']} {cfg['order_type']} order")
        try:
            resp = place_order(
                client=client,
                symbol=SYMBOL,
                side=cfg["side"],
                order_type=cfg["order_type"],
                quantity=cfg["qty"],
                price=cfg.get("price"),
                stop_price=cfg.get("stop_price"),
            )
            console.print(f"  orderId : {resp.get('orderId')}")
            console.print(f"  status  : {resp.get('status')}")
            console.print(f"  execQty : {resp.get('executedQty')}")
            console.print(f"  avgPrice: {resp.get('avgPrice')}")
        except (ValidationError, BinanceAPIError, ConnectionError, TimeoutError) as exc:
            console.print(f"[red]Failed:[/] {exc}")

log_path = os.path.join(os.path.dirname(__file__), "logs", "trading_bot.log")
console.print(f"\n[bold green]✓ Log written to:[/] {log_path}")
