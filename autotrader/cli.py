from __future__ import annotations

import argparse
import json
import os
from typing import List

import pandas as pd

from .config import load_assets
from .backtest import run_backtest


def parse_symbols(value: str) -> List[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


def normalize_strategy(name: str) -> str:
    if name.strip() in {"防狼术"}:
        return "fanglang"
    return name


def main() -> None:
    parser = argparse.ArgumentParser(description="Historical extreme breakout backtest")
    parser.add_argument("--symbols", required=True, help="Comma-separated symbol or name list")
    parser.add_argument("--start", required=True, help="Start date YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="End date YYYY-MM-DD")
    parser.add_argument("--mode", default="all_in", choices=["all_in", "partial", "multi"], help="Trading mode")
    parser.add_argument("--strategy", default="historical", help="Strategy: historical or fanglang")
    parser.add_argument("--initial", type=float, default=100000.0, help="Initial capital")
    parser.add_argument("--buy-fraction", type=float, default=0.2, help="Buy fraction for partial")
    parser.add_argument("--assets", default="configs/assets.csv", help="Assets config CSV")
    parser.add_argument("--out", default="outputs", help="Output directory")

    args = parser.parse_args()
    assets_map = load_assets(args.assets)
    symbols = parse_symbols(args.symbols)

    assets = []
    for symbol in symbols:
        if symbol not in assets_map:
            raise RuntimeError(f"Asset not found in config: {symbol}")
        assets.append(assets_map[symbol])

    strategy = normalize_strategy(args.strategy)

    result = run_backtest(
        assets=assets,
        start_date=args.start,
        end_date=args.end,
        mode=args.mode,
        initial_capital=args.initial,
        buy_fraction=args.buy_fraction,
        strategy=strategy,
        store_db=True,
    )

    trades = result["trades"]
    equity = result["equity_curve"]
    summary = result["summary"]

    os.makedirs(args.out, exist_ok=True)

    trades_df = pd.DataFrame([t.__dict__ for t in trades])
    equity_df = pd.DataFrame(equity)

    trades_path = os.path.join(args.out, "trades.csv")
    equity_path = os.path.join(args.out, "equity.csv")
    summary_path = os.path.join(args.out, "summary.json")

    trades_df.to_csv(trades_path, index=False)
    equity_df.to_csv(equity_path, index=False)
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("Backtest completed")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
