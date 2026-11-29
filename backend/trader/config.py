"""Instruments and default cost / risk assumptions."""
from dataclasses import dataclass
from pathlib import Path

import os

DATA_DIR = Path(os.environ.get("KX_DATA_DIR") or Path(__file__).resolve().parent.parent / "data")
REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"


@dataclass(frozen=True)
class Instrument:
    key: str
    binance_symbol: str          # Binance USD-M perpetual futures symbol
    yahoo_proxy: str | None      # longer-history proxy for research (underlying futures)
    slippage_bps: float          # assumed adverse slippage per fill, basis points
    group: str                   # correlation group for portfolio risk caps
    session: str = "24/7"        # "24/7" or "cme" (only trade while the underlying market is open)
    core: bool = False           # one of the five instruments originally chosen


INSTRUMENTS: dict[str, Instrument] = {
    "BTC": Instrument("BTC", "BTCUSDT", None, 1.0, "crypto", core=True),
    "ETH": Instrument("ETH", "ETHUSDT", None, 1.5, "crypto", core=True),
    "GOLD": Instrument("GOLD", "XAUUSDT", "GC=F", 3.0, "metals", "cme", core=True),
    "SILVER": Instrument("SILVER", "XAGUSDT", "SI=F", 4.0, "metals", "cme", core=True),
    "OIL": Instrument("OIL", "CLUSDT", "CL=F", 4.0, "energy", "cme", core=True),
    # Expansion candidates (Phase 3 research): liquid Binance perps, > $50M/day
    "SOL": Instrument("SOL", "SOLUSDT", None, 2.0, "crypto"),
    "BNB": Instrument("BNB", "BNBUSDT", None, 2.0, "crypto"),
    "XRP": Instrument("XRP", "XRPUSDT", None, 2.0, "crypto"),
    "DOGE": Instrument("DOGE", "DOGEUSDT", None, 2.5, "crypto"),
    "ADA": Instrument("ADA", "ADAUSDT", None, 3.0, "crypto"),
    "LINK": Instrument("LINK", "LINKUSDT", None, 3.0, "crypto"),
    "AVAX": Instrument("AVAX", "AVAXUSDT", None, 3.0, "crypto"),
    # Survivorship test: the 7 most-traded Binance alt perps at the START of each period
    # (Jan 2020 and Jun 2024), i.e. a universe chosen without hindsight.
    "BCH": Instrument("BCH", "BCHUSDT", None, 3.0, "crypto"),
    "ETC": Instrument("ETC", "ETCUSDT", None, 3.0, "crypto"),
    "EOS": Instrument("EOS", "EOSUSDT", None, 3.0, "crypto"),
    "LTC": Instrument("LTC", "LTCUSDT", None, 3.0, "crypto"),
    "TRX": Instrument("TRX", "TRXUSDT", None, 3.0, "crypto"),
    "NOT": Instrument("NOT", "NOTUSDT", None, 4.0, "crypto"),
    "PEPE": Instrument("PEPE", "1000PEPEUSDT", None, 3.0, "crypto"),
    "PEOPLE": Instrument("PEOPLE", "PEOPLEUSDT", None, 4.0, "crypto"),
    "WIF": Instrument("WIF", "WIFUSDT", None, 4.0, "crypto"),
    "ORDI": Instrument("ORDI", "ORDIUSDT", None, 4.0, "crypto"),
    "BRENT": Instrument("BRENT", "BZUSDT", "BZ=F", 3.0, "energy", "cme"),
    "NATGAS": Instrument("NATGAS", "NATGASUSDT", "NG=F", 6.0, "energy", "cme"),
    "SP500": Instrument("SP500", "SPYUSDT", "ES=F", 4.0, "equity", "cme"),
    "NASDAQ": Instrument("NASDAQ", "QQQUSDT", "NQ=F", 4.0, "equity", "cme"),
}

# Binance USD-M futures, regular (VIP 0) taker fee per side. Market orders assumed everywhere.
TAKER_FEE = 0.0005
# Funding is charged as a flat cost on every open position (conservative: real funding
# is sometimes received). 0.01% per 8h is Binance's baseline rate.
FUNDING_RATE_8H = 0.0001

INITIAL_EQUITY = 10_000.0     # USDT
RISK_PER_TRADE = 0.01         # 1% of equity lost if the stop-loss is hit
MAX_LEVERAGE = 3.0            # notional cap per position
MAX_COST_TO_RISK = 0.25       # skip trades where fees+slippage > 25% of the stop distance

# India: gains on virtual digital assets taxed at 30%; losses cannot be set off.
INDIA_VDA_TAX = 0.30
