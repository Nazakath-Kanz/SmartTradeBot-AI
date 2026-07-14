import os
import streamlit as st
from dotenv import load_dotenv
from bot.client import BinanceFuturesTestnetClient
from bot.exceptions import TradingBotError
from bot.logging_config import setup_logging
from bot.orders import place_order

setup_logging()
load_dotenv()

st.set_page_config(page_title="Binance Futures Testnet Trading Bot", page_icon="📈")

st.title("📈 Binance Futures Testnet Trading Bot")
st.caption("Places MARKET, LIMIT, and STOP_LIMIT orders on Binance Futures Testnet (USDT-M).")

# A short list of commonly-traded USDT-M Futures pairs, so anyone testing
# this doesn't need to already know Binance's symbol naming convention.
# "Custom" reveals a free-text field for any other symbol.
COMMON_SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT",
    "XRPUSDT", "DOGEUSDT", "ADAUSDT", "Custom...",
]

api_key = os.getenv("BINANCE_API_KEY")
api_secret = os.getenv("BINANCE_API_SECRET")

if not api_key or not api_secret:
    st.error(
        "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
        "in a .env file in the project root, then restart the app."
    )
    st.stop()

with st.form("order_form"):
    col1, col2 = st.columns(2)

    with col1:
        symbol_choice = st.selectbox(
            "Symbol", COMMON_SYMBOLS,
            help="Pick a common pair, or choose 'Custom...' to type any symbol.",
        )
        if symbol_choice == "Custom...":
            symbol = st.text_input("Custom symbol", value="", help="e.g. LTCUSDT")
        else:
            symbol = symbol_choice

        side = st.selectbox("Side", ["BUY", "SELL"])
        order_type = st.selectbox("Order Type", ["MARKET", "LIMIT", "STOP_LIMIT"])

    with col2:
        quantity = st.text_input("Quantity", value="0.01")
        price = None
        stop_price = None
        if order_type in ("LIMIT", "STOP_LIMIT"):
            price = st.text_input("Price (limit price)")
        if order_type == "STOP_LIMIT":
            stop_price = st.text_input("Stop Price (trigger price)")

    submitted = st.form_submit_button("Place Order", use_container_width=True)

if submitted:
    try:
        client = BinanceFuturesTestnetClient(api_key, api_secret)

        with st.spinner("Placing order on Binance Futures Testnet..."):
            outcome = place_order(
                client=client,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )

        st.success("✅ Order placed successfully.")

        st.subheader("Order Request Summary")
        st.table(outcome["request"])

        st.subheader("Order Result")
        st.table(outcome["result"])

        with st.expander("Raw API response"):
            st.json(outcome["raw_response"])

    except TradingBotError as e:
        st.error(f"❌ Order failed: {e}")

    except Exception:
        st.error("❌ An unexpected error occurred. See logs/trading_bot.log for details.")

st.divider()
st.caption(
    "All requests, responses, and errors are logged to logs/trading_bot.log. "
    "This UI is a thin wrapper around the same bot/ modules used by cli.py — "
    "no order logic is duplicated here."
)