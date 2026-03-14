from __future__ import annotations

from typing import Dict, List

import pandas as pd

from .models import Trade


def summarize_trades(trades: List[Trade], equity_curve: List[Dict], initial_capital: float) -> Dict:
    if not trades:
        return {
            "final_capital": initial_capital,
            "total_profit": 0.0,
            "trade_count": 0,
            "win_rate": 0.0,
            "avg_holding_days": 0.0,
            "max_drawdown": 0.0,
            "annual_return": 0.0,
        }

    sell_trades = [t for t in trades if t.action == "SELL"]
    total_profit = sum(t.pnl for t in sell_trades)
    win_trades = [t for t in sell_trades if t.pnl > 0]
    win_rate = len(win_trades) / len(sell_trades) if sell_trades else 0.0

    holding_days = [t.holding_days for t in sell_trades if t.holding_days is not None]
    avg_holding = sum(holding_days) / len(holding_days) if holding_days else 0.0

    equity_df = pd.DataFrame(equity_curve)
    equity_df["equity"] = equity_df["equity"].astype(float)
    peak = equity_df["equity"].cummax()
    drawdown = (equity_df["equity"] - peak) / peak
    max_drawdown = float(drawdown.min()) if not drawdown.empty else 0.0

    final_capital = float(equity_df["equity"].iloc[-1]) if not equity_df.empty else initial_capital

    annual_return = 0.0
    if not equity_df.empty and len(equity_df) > 1:
        start_date = pd.to_datetime(equity_df["date"].iloc[0])
        end_date = pd.to_datetime(equity_df["date"].iloc[-1])
        years = max((end_date - start_date).days / 365.0, 1e-9)
        annual_return = (final_capital / initial_capital) ** (1 / years) - 1

    return {
        "final_capital": final_capital,
        "total_profit": total_profit,
        "trade_count": len(sell_trades),
        "win_rate": win_rate,
        "avg_holding_days": avg_holding,
        "max_drawdown": max_drawdown,
        "annual_return": annual_return,
    }
