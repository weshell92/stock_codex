from __future__ import annotations

import sqlite3
from typing import Dict, Iterable, List

from .models import Trade


def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    _create_tables(conn)
    return conn


def _create_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy TEXT,
            mode TEXT,
            date TEXT,
            symbol TEXT,
            action TEXT,
            price REAL,
            qty INTEGER,
            notional REAL,
            fees REAL,
            cash_after REAL,
            pnl REAL,
            buy_ref_date TEXT,
            sell_ref_date TEXT,
            holding_days INTEGER,
            entry_date TEXT,
            entry_price REAL,
            entry_ref_date TEXT,
            entry_ref_price REAL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_curve (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy TEXT,
            mode TEXT,
            date TEXT,
            equity REAL,
            cash REAL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS backtest_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy TEXT,
            mode TEXT,
            start_date TEXT,
            end_date TEXT,
            initial_capital REAL,
            final_capital REAL,
            total_profit REAL,
            trade_count INTEGER,
            win_rate REAL,
            avg_holding_days REAL,
            max_drawdown REAL,
            annual_return REAL
        )
        """
    )
    conn.commit()


def insert_trades(conn: sqlite3.Connection, trades: Iterable[Trade], strategy: str, mode: str) -> None:
    rows = []
    for trade in trades:
        rows.append(
            (
                strategy,
                mode,
                trade.date,
                trade.symbol,
                trade.action,
                trade.price,
                trade.qty,
                trade.notional,
                trade.fees,
                trade.cash_after,
                trade.pnl,
                trade.buy_ref_date,
                trade.sell_ref_date,
                trade.holding_days,
                trade.entry_date,
                trade.entry_price,
                trade.entry_ref_date,
                trade.entry_ref_price,
            )
        )

    conn.executemany(
        """
        INSERT INTO trades (
            strategy, mode, date, symbol, action, price, qty, notional, fees, cash_after, pnl,
            buy_ref_date, sell_ref_date, holding_days, entry_date, entry_price, entry_ref_date, entry_ref_price
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def insert_equity_curve(conn: sqlite3.Connection, equity_curve: List[Dict], strategy: str, mode: str) -> None:
    rows = [(strategy, mode, row.get("date"), row.get("equity"), row.get("cash")) for row in equity_curve]
    conn.executemany(
        """
        INSERT INTO equity_curve (strategy, mode, date, equity, cash)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def insert_summary(
    conn: sqlite3.Connection,
    summary: Dict,
    strategy: str,
    mode: str,
    start_date: str,
    end_date: str,
    initial_capital: float,
) -> None:
    conn.execute(
        """
        INSERT INTO backtest_summary (
            strategy, mode, start_date, end_date, initial_capital, final_capital, total_profit,
            trade_count, win_rate, avg_holding_days, max_drawdown, annual_return
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            strategy,
            mode,
            start_date,
            end_date,
            initial_capital,
            summary.get("final_capital"),
            summary.get("total_profit"),
            summary.get("trade_count"),
            summary.get("win_rate"),
            summary.get("avg_holding_days"),
            summary.get("max_drawdown"),
            summary.get("annual_return"),
        ),
    )
    conn.commit()
