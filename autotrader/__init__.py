"""Auto-trader package for historical extreme breakout strategy."""

from .models import Asset, Trade, TradeLot
from .config import load_assets
from .providers import get_provider
from .strategy import generate_signals
from .backtest import run_backtest
from .reporting import summarize_trades
