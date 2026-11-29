"""Instruments and default cost / risk assumptions."""
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"


@dataclass(frozen=True)
class Instrument:
    key: str
    binance_symbol: str          # Binance USD-M perpetual futures symbol
    yahoo_proxy: str | None      # longer-history proxy for research (underlying futures)
    slippage_bps: float          # assumed adverse slippage per fill, basis points
    group: str                   # correlation group for portfolio risk caps
    session: str = "24/7"        # "24/7" or "cme" (only trade while the underlying market is open)


INSTRUMENTS: dict[str, Instrument] = {
    "BTC": Instrument("BTC", "BTCUSDT", None, 1.0, "crypto"),
    "ETH": Instrument("ETH", "ETHUSDT", None, 1.5, "crypto"),
    "GOLD": Instrument("GOLD", "XAUUSDT", "GC=F", 3.0, "metals", "cme"),
    "SILVER": Instrument("SILVER", "XAGUSDT", "SI=F", 4.0, "metals", "cme"),
    "OIL": Instrument("OIL", "CLUSDT", "CL=F", 4.0, "energy", "cme"),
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
