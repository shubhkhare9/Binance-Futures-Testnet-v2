import argparse
import os
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.prompt import Confirm

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import ValidationError

load_dotenv()
logger = setup_logging()
console = Console()

VERSION = "1.0.0"


def _get_credentials():
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        console.print(
            "[bold red]Error:[/] BINANCE_API_KEY and BINANCE_API_SECRET must be set "
            "in your environment or .env file."
        )
        sys.exit(1)
    return api_key, api_secret


def _print_order_summary(args):
    table = Table(title="Order Request", show_header=False, min_width=40)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("Symbol",   args.symbol.upper())
    table.add_row("Side",     args.side.upper())
    table.add_row("Type",     args.type.upper())
    table.add_row("Quantity", args.quantity)
    if args.price:
        table.add_row("Price", args.price)
    if args.stop_price:
        table.add_row("Stop Price", args.stop_price)
    console.print(table)


def _print_order_response(response: dict):
    table = Table(title="Order Response", show_header=False, min_width=40)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="green")
    fields = [
        ("Order ID",      "orderId"),
        ("Symbol",        "symbol"),
        ("Side",          "side"),
        ("Type",          "type"),
        ("Status",        "status"),
        ("Quantity",      "origQty"),
        ("Executed Qty",  "executedQty"),
        ("Avg Price",     "avgPrice"),
        ("Price",         "price"),
        ("Stop Price",    "stopPrice"),
        ("Time in Force", "timeInForce"),
    ]
    for label, key in fields:
        val = response.get(key)
        if val not in (None, "", "0", "0.00000000", "0.000", "0.00"):
            table.add_row(label, str(val))
    console.print(table)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        epilog=(
            "Examples:\n"
            "  python3 cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01\n"
            "  python3 cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 30000\n"
            "  python3 cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.1"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--symbol",     "-s", required=True,  help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side",             required=True,  help="BUY or SELL")
    parser.add_argument("--type",       "-t", required=True,  help="MARKET or LIMIT")
    parser.add_argument("--quantity",   "-q", required=True,  help="Order quantity")
    parser.add_argument("--price",      "-p", default=None,   help="Limit price (required for LIMIT)")
    parser.add_argument("--stop-price",       default=None,   dest="stop_price",
                        help="Stop price (required for STOP_MARKET)")
    parser.add_argument("--yes",        "-y", action="store_true",
                        help="Skip confirmation prompt")
    parser.add_argument("--version",          action="version", version=f"%(prog)s {VERSION}")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    # Validate before printing anything or hitting the API
    try:
        from bot.validators import (
            validate_symbol, validate_side, validate_order_type,
            validate_quantity, validate_price, validate_stop_price,
        )
        validate_symbol(args.symbol)
        validate_side(args.side)
        validate_order_type(args.type)
        validate_quantity(args.quantity)
        validate_price(args.price, args.type.upper())
        validate_stop_price(args.stop_price, args.type.upper())
    except ValidationError as exc:
        console.print(f"[bold red]Validation error:[/] {exc}")
        logger.warning("Validation error: %s", exc)
        sys.exit(1)

    _print_order_summary(args)

    if not args.yes:
        if not Confirm.ask("\nConfirm order?"):
            console.print("[yellow]Order cancelled.[/]")
            sys.exit(0)

    api_key, api_secret = _get_credentials()

    try:
        with BinanceClient(api_key, api_secret) as client:
            response = place_order(
                client=client,
                symbol=args.symbol,
                side=args.side,
                order_type=args.type,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price,
            )
        _print_order_response(response)
        console.print("\n[bold green]✓ Order placed successfully![/]")

    except ValidationError as exc:
        console.print(f"\n[bold red]Validation error:[/] {exc}")
        logger.warning("Validation error: %s", exc)
        sys.exit(1)
    except BinanceAPIError as exc:
        console.print(f"\n[bold red]API error {exc.code}:[/] {exc.message}")
        sys.exit(1)
    except (ConnectionError, TimeoutError) as exc:
        console.print(f"\n[bold red]Network error:[/] {exc}")
        sys.exit(1)
    except ValueError as exc:
        console.print(f"\n[bold red]Configuration error:[/] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
