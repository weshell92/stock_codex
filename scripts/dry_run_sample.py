from __future__ import annotations

import json
import sys
from pathlib import Path

# Add the parent directory of 'autotrader' to the Python path
autotrader_path = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(autotrader_path))

from autotrader.config import load_assets
from autotrader.backtest import run_backtest
from autotrader.reporting import summarize_trades


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    assets_path = root / "configs" / "assets.csv"

    assets_map = load_assets(str(assets_path))
    asset = assets_map["SAMPLE_STOCK"]

    result = run_backtest(
        assets=[asset],
        start_date="2025-01-02",
        end_date="2025-01-15",
        mode="all_in",
        initial_capital=100000.0,
        buy_fraction=0.2,
    )

    trades = result["trades"]
    equity = result["equity_curve"]
    summary = summarize_trades(trades, equity, 100000.0)

    print("=== SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    print("=== TRADES ===")
    for trade in trades:
        print(trade)
