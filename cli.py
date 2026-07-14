import argparse
import logging
import os
import sys
from dotenv import load_dotenv
from bot.client import BinanceFuturesTestnetClient
from bot.exceptions import TradingBotError
from bot.logging_config import setup_logging
from bot.orders import place_order
logger = logging.getLogger(__name__)

def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Place MARKET, LIMIT, or STOP_LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"],
                         help="Order side")
    parser.add_argument("--type", required=True, dest="order_type",
                         choices=["MARKET", "LIMIT", "STOP_LIMIT",
                                  "market", "limit", "stop_limit"],
                         help="Order type")
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", required=False, default=None,
                         help="Order price (required for LIMIT and STOP_LIMIT)")
    parser.add_argument("--stop-price", required=False, default=None, dest="stop_price",
                         help="Trigger price (required for STOP_LIMIT only)")
    return parser.parse_args(argv)


def print_summary(title: str, data: dict):
    print(f"\n{title}")
    print("-" * len(title))
    for key, value in data.items():
        print(f"  {key}: {value}")


def main(argv=None):
    setup_logging()
    load_dotenv()

    args = parse_args(argv)

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")

    try:
        client = BinanceFuturesTestnetClient(api_key, api_secret)

        outcome = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )

        print_summary("Order Request Summary", outcome["request"])
        print_summary("Order Result", outcome["result"])
        print("\n✅ SUCCESS: Order placed successfully.\n")
        return 0

    except TradingBotError as e:
        logger.error("Order failed: %s", str(e))
        print(f"\n❌ FAILED: {e}\n")
        return 1

    except Exception as e:
        logger.exception("Unexpected error")
        print(f"\n❌ FAILED: An unexpected error occurred. See logs/trading_bot.log for details.\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())