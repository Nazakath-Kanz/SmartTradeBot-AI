class TradingBotError(Exception):
    """Base class for all trading bot errors."""
    pass


class ValidationError(TradingBotError):
    """Raised when user-supplied input fails validation."""
    pass


class APIError(TradingBotError):
    """Raised when Binance API returns an error response."""
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


class NetworkError(TradingBotError):
    """Raised when a request to Binance fails due to connectivity issues."""
    pass