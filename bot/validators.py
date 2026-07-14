import re
from bot.exceptions import ValidationError

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}

# Binance Futures USDT-M symbols: uppercase letters/digits, e.g. BTCUSDT, ETHUSDT
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValidationError("Symbol is required (e.g. BTCUSDT).")
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            f"Invalid symbol format: '{symbol}'. Expected uppercase letters/"
            f"digits like BTCUSDT (5-20 chars)."
        )
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValidationError("Side is required (BUY or SELL).")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side: '{side}'. Must be one of {VALID_SIDES}.")
    return side


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValidationError("Order type is required (MARKET, LIMIT, or STOP_LIMIT).")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type: '{order_type}'. Must be one of {VALID_ORDER_TYPES}."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got: '{quantity}'.")
    if quantity <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got: {quantity}.")
    return quantity


def validate_price(price, order_type: str):
    """Price (the limit price) is required for LIMIT and STOP_LIMIT.
    For MARKET orders, price must NOT be supplied.
    """
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None:
            raise ValidationError(f"Price is required for {order_type} orders.")
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise ValidationError(f"Price must be a number, got: '{price}'.")
        if price <= 0:
            raise ValidationError(f"Price must be greater than 0, got: {price}.")
        return price

    # order_type == MARKET
    if price is not None:
        raise ValidationError("Price must not be supplied for MARKET orders.")
    return None


def validate_stop_price(stop_price, order_type: str):
    """Stop price (trigger price) is required only for STOP_LIMIT.
    Must not be supplied for MARKET or LIMIT.
    """
    if order_type == "STOP_LIMIT":
        if stop_price is None:
            raise ValidationError("Stop price is required for STOP_LIMIT orders.")
        try:
            stop_price = float(stop_price)
        except (TypeError, ValueError):
            raise ValidationError(f"Stop price must be a number, got: '{stop_price}'.")
        if stop_price <= 0:
            raise ValidationError(f"Stop price must be greater than 0, got: {stop_price}.")
        return stop_price

    if stop_price is not None:
        raise ValidationError(f"Stop price must not be supplied for {order_type} orders.")
    return None


def validate_order_params(symbol, side, order_type, quantity, price, stop_price=None):
    """Run all validations together and return the cleaned/normalized values.

    Convenience wrapper so cli.py can call one function instead of several.
    """
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)
    price = validate_price(price, order_type)
    stop_price = validate_stop_price(stop_price, order_type)
    return symbol, side, order_type, quantity, price, stop_price