import logging
import time

from bot.client import BinanceFuturesTestnetClient
from bot.validators import validate_order_params

logger = logging.getLogger(__name__)

ORDER_STATUS_POLL_ATTEMPTS = 3
ORDER_STATUS_POLL_DELAY_SECONDS = 1

PENDING_STATUSES = {"NEW", "PARTIALLY_FILLED"}


def build_request_summary(symbol, side, order_type, quantity, price, stop_price=None) -> dict:
    summary = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }
    if order_type in ("LIMIT", "STOP_LIMIT"):
        summary["price"] = price
    if order_type == "STOP_LIMIT":
        summary["stop_price"] = stop_price
    return summary


def normalize_response(response: dict) -> dict:
    """Map both the standard order response shape (orderId/status/...)
    and the conditional/algo order response shape (algoId/algoStatus/...,
    used for STOP orders) onto one consistent set of keys.
    """
    return {
        "orderId": response.get("orderId", response.get("algoId")),
        "status": response.get("status", response.get("algoStatus")),
        "executedQty": response.get("executedQty", "0.0000"),
        "avgPrice": response.get("avgPrice"),
        "symbol": response.get("symbol"),
        "side": response.get("side"),
        "type": response.get("type", response.get("orderType")),
    }


def build_result_summary(response: dict) -> dict:
    return normalize_response(response)


def place_order(client: BinanceFuturesTestnetClient, symbol, side, order_type,
                 quantity, price=None, stop_price=None) -> dict:
    symbol, side, order_type, quantity, price, stop_price = validate_order_params(
        symbol, side, order_type, quantity, price, stop_price
    )

    request_summary = build_request_summary(symbol, side, order_type, quantity, price, stop_price)
    logger.info("Placing order: %s", request_summary)

    response = client.place_order(
        symbol=symbol, side=side, order_type=order_type,
        quantity=quantity, price=price, stop_price=stop_price,
    )

    normalized_status = normalize_response(response)["status"]

    # Only poll/re-query for MARKET and LIMIT — these use Binance's
    # standard order endpoint, which supports get_order(). STOP_LIMIT
    # (conditional/algo) orders resting as NEW is the correct, expected
    # final state until the trigger price is hit — same as an untriggered
    # resting LIMIT order — so there's nothing to re-query yet.
    if order_type in ("MARKET", "LIMIT") and normalized_status in PENDING_STATUSES:
        order_id = response.get("orderId")
        for attempt in range(1, ORDER_STATUS_POLL_ATTEMPTS + 1):
            time.sleep(ORDER_STATUS_POLL_DELAY_SECONDS)
            logger.info("Re-checking order status (attempt %d/%d)",
                        attempt, ORDER_STATUS_POLL_ATTEMPTS)
            refreshed = client.get_order(symbol=symbol, order_id=order_id)
            if refreshed.get("status") not in PENDING_STATUSES:
                response = refreshed
                break
            response = refreshed

    result_summary = build_result_summary(response)
    logger.info("Order placed successfully: %s", result_summary)

    return {
        "request": request_summary,
        "result": result_summary,
        "raw_response": response,
    }