# Trading Bot — Binance Futures Testnet (USDT-M)

A Python CLI (plus an optional Streamlit UI) that places MARKET, LIMIT,
and STOP_LIMIT orders on Binance Futures Testnet (USDT-M), with input
validation, structured logging, and clean request/response output.

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Setup](#setup)
3. [Running the CLI](#running-the-cli)
4. [Running the Streamlit UI](#running-the-streamlit-ui)
5. [CLI Arguments Reference](#cli-arguments-reference)
6. [Output & Logging](#output--logging)
7. [Assumptions](#assumptions)
8. [Known Limitations](#known-limitations)
9. [Troubleshooting](#troubleshooting)
10. [Possible Future Improvements](#possible-future-improvements)

---

## Project Structure
trading_bot/
bot/
init.py          # makes bot/ an importable package
client.py             # Binance Futures Testnet API wrapper
orders.py              # order placement logic, request/result formatting
validators.py           # CLI input validation
logging_config.py       # logging setup (file + console)
exceptions.py            # custom exception types
cli.py                    # CLI entry point (argparse)
app.py                     # optional Streamlit UI (reuses bot/ modules)
logs/
trading_bot.log           # generated at runtime — request/response/error log
requirements.txt
.env.example
.env                        # your real credentials — NEVER commit this
.gitignore
README.md

**Design note:** `bot/` is a self-contained, reusable library with no
knowledge of the CLI or the UI. `cli.py` and `app.py` are both thin
presentation layers that call into `bot/orders.py` — neither duplicates
validation or API logic. This is what "separate client/API layer and
command/CLI layer" means in the task brief.

---

## Setup

### 1. Clone and install dependencies

​```bash
git clone <your-repo-url>
cd trading_bot
pip install -r requirements.txt
​```

### 2. Create a Binance Futures Testnet account

1. Go to https://testnet.binancefuture.com
2. Log in (GitHub login supported)
3. Open the API Key section of your account settings and generate a new
   API Key + Secret Key
4. Testnet accounts are typically pre-funded with test USDT. If your
   balance is empty, use the site's faucet/reset option to top up.

### 3. Configure credentials

Copy the example env file:

​```bash
cp .env.example .env
​```

Then edit `.env` and fill in your real testnet credentials:

​```
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
​```

**Important (Windows/PowerShell users):** create/edit `.env` directly in
a text editor (e.g. VS Code) rather than via `echo ... > .env` in
PowerShell. PowerShell's `>` redirect writes UTF-16 with a byte-order
mark (BOM) by default, which silently corrupts the *first* line of the
file and can make `BINANCE_API_KEY` fail to load even though the value
looks correct. VS Code saves as plain UTF-8 by default, which avoids
this entirely. See [Troubleshooting](#troubleshooting) if this happens.

`.env` is excluded from version control via `.gitignore` — never commit
real credentials. `.env.example` (committed) shows the expected shape
with placeholder values only.

---

## Running the CLI

### Place a MARKET order

​```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
​```

### Place a LIMIT order

​```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000
​```

### Place a STOP_LIMIT order (bonus feature)

​```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --stop-price 55000 --price 54900
​```

A STOP_LIMIT order rests inactive until the market reaches `--stop-price`
(the trigger), at which point a LIMIT order is placed at `--price`. This
maps to Binance's `STOP` order type internally.

---

## Running the Streamlit UI

An optional web UI is included as a bonus enhancement. It is a thin
wrapper around the same `bot/` modules the CLI uses — no logic is
duplicated.

​```bash
streamlit run app.py
​```

This opens a browser window with a form for symbol, side, order type,
quantity, price, and stop price (fields adapt based on order type
selected). Submitting places a real order on Binance Futures Testnet via
the same code path as the CLI, and results are logged to the same
`logs/trading_bot.log` file.

---

## CLI Arguments Reference

| Argument       | Required                 | Description                                          |
|----------------|---------------------------|--------------------------------------------------------|
| `--symbol`     | Yes                       | Trading pair, e.g. `BTCUSDT`                            |
| `--side`       | Yes                       | `BUY` or `SELL` (case-insensitive)                      |
| `--type`       | Yes                       | `MARKET`, `LIMIT`, or `STOP_LIMIT` (case-insensitive)   |
| `--quantity`   | Yes                       | Order quantity (must be > 0; see precision note below) |
| `--price`      | For LIMIT and STOP_LIMIT  | Limit price (must be > 0, omit for MARKET)              |
| `--stop-price` | For STOP_LIMIT only       | Trigger price (must be > 0, omit otherwise)             |

---

## Output & Logging

On success, both the CLI and the UI show:

- **Order Request Summary** — the parameters sent to Binance
- **Order Result** — `orderId`, `status`, `executedQty`, `avgPrice`, plus
  symbol/side/type
- A final success or failure message

Every request, response, and error is also written to
`logs/trading_bot.log`, including full raw API payloads (file log level
is DEBUG; console output is INFO, so the console stays readable while
the file captures everything).

---

## Assumptions

- **MARKET order fill confirmation:** Binance Futures Testnet
  occasionally returns `status: NEW` in the immediate response to a
  MARKET order, before the matching engine finishes the fill. The bot
  re-queries the order (up to 3 times, 1 second apart) if the initial
  response isn't in a final state, so the printed `executedQty` /
  `avgPrice` reflect the real outcome rather than a transient in-flight
  status.
- **LIMIT and STOP_LIMIT orders use `timeInForce=GTC`** (Good-Til-Cancelled)
  — not exposed as a CLI flag, since the task only asked for MARKET/LIMIT
  support, not time-in-force variants.
- **`avgPrice` may show as `"0.00"` / `None`** for LIMIT or STOP_LIMIT
  orders that haven't filled or triggered yet (i.e. still resting as
  `NEW`) — this is expected, not an error.
- **STOP_LIMIT orders use Binance's conditional/algo order pathway:** the
  API returns a different response shape for these (`algoId`,
  `algoStatus`, `triggerPrice`) compared to standard MARKET/LIMIT orders
  (`orderId`, `status`, `executedQty`, `avgPrice`). The bot normalizes
  both shapes onto the same set of printed/logged fields so output is
  consistent across all three order types. STOP_LIMIT orders are **not**
  re-queried after placement, since `NEW` (untriggered) is their correct
  resting state, and querying algo-order status uses a different
  endpoint than standard orders.
- Only **USDT-M Futures** symbols are supported (not Coin-M or Spot).
- The user is responsible for entering a **quantity that matches the
  symbol's precision rules** (see Troubleshooting below) — the bot
  validates that quantity is a positive number, but does not fetch or
  enforce per-symbol exchange filters (`LOT_SIZE`, `PRICE_FILTER`, etc.).

---

## Known Limitations

- No order cancellation, modification, or position management — this
  was out of scope for the task's core requirements.
- No automatic fetching of exchange trading rules (min/max quantity,
  price tick size, etc. per symbol) — invalid values are rejected by
  Binance itself with an API error, not pre-validated locally.
- No automated test suite included; verification was done via live
  manual runs against the testnet (see `logs/trading_bot.log` for
  evidence of MARKET, LIMIT, and STOP_LIMIT orders placed during
  development).
- The Streamlit UI is a convenience layer for manual testing/demo
  purposes, not a production trading interface (no auth, no multi-user
  support, no order history view).

---

## Troubleshooting

**"Missing API credentials" even though `.env` has values**
Almost always an encoding issue. If `.env` was created via
`echo ... > .env` in PowerShell, it may have been saved as UTF-16 with a
BOM, which corrupts the first variable name. Open `.env` in VS Code,
check the encoding shown in the bottom status bar, and re-save as UTF-8
if needed. You can verify both variables are loading correctly with:

​```bash
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('KEY loaded:', bool(os.getenv('BINANCE_API_KEY'))); print('SECRET loaded:', bool(os.getenv('BINANCE_API_SECRET')))"
​```

Both should print `True`.

**"Precision is over the maximum defined for this asset"**
Each trading pair has its own allowed decimal precision for quantity.
High-value assets like BTC allow small fractional amounts (e.g. `0.01`);
lower-value assets like XRP typically only allow whole numbers or coarser
steps. If you hit this, increase the quantity or remove decimal places
(e.g. use `10` instead of `0.002` for XRPUSDT) and retry.

**LIMIT or STOP_LIMIT order shows `status: NEW` and never changes**
This is expected, not a bug, if the price/stop-price you set is far from
the current market price — the order is correctly resting on the book
(LIMIT) or waiting for its trigger condition (STOP_LIMIT). It will only
fill/trigger if the market actually reaches that price.

**`APIError` about invalid API key or signature**
Confirm you generated the key specifically from
https://testnet.binancefuture.com (Futures Testnet), not the separate
Spot Testnet — the two use different credentials. Also confirm the key
has trading permissions enabled.

**`NetworkError` / connection failures**
Check your internet connection and firewall settings; confirm
`https://testnet.binancefuture.com` is reachable in a browser. If it's
Binance's testnet having downtime, wait and retry.

**Dependency warning about urllib3/chardet versions on import**
Cosmetic only (`RequestsDependencyWarning`) — does not affect
functionality. Safe to ignore.

---

## Possible Future Improvements

- Order cancellation and open-order listing
- OCO (One-Cancels-the-Other) and TWAP order types
- Auto-fetch and enforce per-symbol exchange filters (`exchangeInfo`)
  before submitting, to catch precision/tick-size errors locally
- Automated unit tests with mocked API responses
- Retry-with-backoff for transient network errors
- Persistent order history (local database or file-based log parsing)