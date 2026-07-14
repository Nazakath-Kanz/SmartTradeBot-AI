import logging
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import Timeout as RequestsTimeout
from bot.exceptions import APIError, NetworkError

logger = logging.getLogger(__name__)

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"
ORDER_TYPE_MAP = {
    "MARKET": "MARKET",
    "LIMIT": "LIMIT",
    "STOP_LIMIT": "STOP",
}


class BinanceFuturesTestnetClient:
    """Thin wrapper around python-binance's Client scoped to Futures Testnet."""

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise APIError(
                "Missing API credentials. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET (e.g. in a .env file)."
            )

        self._client = Client(api_key, api_secret, testnet=True)
        self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"

        logger.info("Initialized Binance Futures Testnet client (base_url=%s)",
                    FUTURES_TESTNET_BASE_URL)

    def place_order(self, symbol: str, side: str, order_type: str,
                     quantity: float, price: float = None,
                     stop_price: float = None) -> dict:
        """Place a MARKET, LIMIT, or STOP_LIMIT order on Futures Testnet.

        Returns the raw order response dict from Binance on success.
        Raises APIError or NetworkError on failure.
        """
        binance_type = ORDER_TYPE_MAP[order_type]

        params = {
            "symbol": symbol,
            "side": side,
            "type": binance_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = "GTC"

        elif order_type == "STOP_LIMIT":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = "GTC"

        logger.info("Sending order request: %s", params)

        try:
            response = self._client.futures_create_order(**params)
            logger.info("Order response: %s", response)
            return response

        except BinanceAPIException as e:
            logger.error("Binance API error: code=%s message=%s", e.code, e.message)
            raise APIError(e.message, code=e.code) from e

        except BinanceRequestException as e:
            logger.error("Binance request error: %s", str(e))
            raise APIError(str(e)) from e

        except (RequestsConnectionError, RequestsTimeout) as e:
            logger.error("Network error while placing order: %s", str(e))
            raise NetworkError(
                "Could not reach Binance Futures Testnet. Check your internet "
                "connection and try again."
            ) from e

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a single order's current state."""
        try:
            logger.info("Querying order status: symbol=%s orderId=%s", symbol, order_id)
            response = self._client.futures_get_order(symbol=symbol, orderId=order_id)
            logger.info("Order query response: %s", response)
            return response
        except BinanceAPIException as e:
            logger.error("Binance API error querying order: code=%s message=%s",
                         e.code, e.message)
            raise APIError(e.message, code=e.code) from e
        except (RequestsConnectionError, RequestsTimeout) as e:
            logger.error("Network error querying order: %s", str(e))
            raise NetworkError(
                "Could not reach Binance Futures Testnet while querying order status."
            ) from e

    def get_account_balance(self) -> list:
        """Fetch futures account balances."""
        try:
            logger.info("Fetching futures account balance")
            balances = self._client.futures_account_balance()
            logger.info("Balance response: %s", balances)
            return balances
        except BinanceAPIException as e:
            logger.error("Binance API error fetching balance: code=%s message=%s",
                         e.code, e.message)
            raise APIError(e.message, code=e.code) from e
        except (RequestsConnectionError, RequestsTimeout) as e:
            logger.error("Network error fetching balance: %s", str(e))
            raise NetworkError(
                "Could not reach Binance Futures Testnet while checking balance."
            ) from e