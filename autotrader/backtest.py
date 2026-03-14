from __future__ import annotations

from typing import Dict, List, Tuple

import pandas as pd

from .db import init_db, insert_equity_curve, insert_summary, insert_trades
from .fees import calculate_fees
from .models import Asset, Trade, TradeLot
from .providers import get_provider
from .reporting import summarize_trades
from .strategy import generate_signals


def run_backtest(
    assets: List[Asset],
    start_date: str,
    end_date: str,
    mode: str = "all_in",
    initial_capital: float = 100000.0,
    buy_fraction: float = 0.2,
    strategy: str = "historical",
    store_db: bool = True,
) -> Dict:
    if mode in {"all_in", "partial"} and len(assets) != 1:
        raise ValueError("all_in/partial modes require exactly one asset")

    data_map: Dict[str, pd.DataFrame] = {}
    for asset in assets:
        provider = get_provider(asset.provider)
        df = provider.get_history(asset, start_date, end_date)
        df = generate_signals(df, strategy=strategy)
        data_map[asset.symbol] = df

    if mode in {"all_in", "partial"}:
        asset = assets[0]
        df = data_map[asset.symbol]
        trades, equity = _backtest_single(asset, df, initial_capital, mode, buy_fraction)
    else:
        trades, equity = _backtest_multi(assets, data_map, initial_capital, buy_fraction)

    summary = summarize_trades(trades, equity, initial_capital)

    db_conn = None
    if store_db:
        db_conn = init_db()
        insert_trades(db_conn, trades, strategy=strategy, mode=mode)
        insert_equity_curve(db_conn, equity, strategy=strategy, mode=mode)
        insert_summary(
            db_conn,
            summary=summary,
            strategy=strategy,
            mode=mode,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
        )

    return {
        "trades": trades,
        "equity_curve": equity,
        "summary": summary,
        "assets": [a.symbol for a in assets],
        "strategy": strategy,
        "db_conn": db_conn,
    }


def _calc_qty(asset: Asset, cash_alloc: float, price: float) -> int:
    if price <= 0:
        return 0
    if asset.asset_type == "future":
        margin_per = price * asset.multiplier * max(asset.margin_ratio, 0.0)
        if margin_per <= 0:
            return 0
        return int(cash_alloc // margin_per)

    lot_size = max(asset.lot_size, 1)
    qty = int(cash_alloc // (price * lot_size)) * lot_size
    return max(qty, 0)


def _backtest_single(
    asset: Asset,
    df: pd.DataFrame,
    initial_capital: float,
    mode: str,
    buy_fraction: float,
) -> Tuple[List[Trade], List[Dict]]:
    cash = float(initial_capital)
    trades: List[Trade] = []
    lots: List[TradeLot] = []
    equity_curve: List[Dict] = []
    prev_close = None
    margin_used = 0.0

    for _, row in df.iterrows():
        date = str(row["date"])
        buy_price = row.get("buy_price")
        sell_price = row.get("sell_price")

        if pd.notna(sell_price) and lots:
            sell_price = float(sell_price)
            sell_ref_date = row.get("sell_ref_date")
            last_close = prev_close

            for lot in list(lots):
                notional = sell_price * lot.qty * asset.multiplier
                fees = calculate_fees(asset, "SELL", notional)
                pnl_total = (sell_price - lot.entry_price) * lot.qty * asset.multiplier

                if asset.asset_type == "future":
                    margin_release = lot.entry_price * lot.qty * asset.multiplier * max(asset.margin_ratio, 0.0)
                    margin_used -= margin_release
                    cash += margin_release
                    if last_close is not None:
                        pnl_delta = (sell_price - last_close) * lot.qty * asset.multiplier
                    else:
                        pnl_delta = pnl_total
                    cash += pnl_delta
                else:
                    cash += notional

                cash -= fees

                holding_days = None
                if lot.entry_date and date:
                    try:
                        holding_days = (pd.to_datetime(date) - pd.to_datetime(lot.entry_date)).days
                    except Exception:
                        holding_days = None

                trades.append(
                    Trade(
                        date=date,
                        symbol=asset.symbol,
                        action="SELL",
                        price=sell_price,
                        qty=lot.qty,
                        notional=notional,
                        fees=fees,
                        cash_after=cash,
                        pnl=pnl_total - fees,
                        buy_ref_date=lot.entry_ref_date,
                        sell_ref_date=sell_ref_date,
                        holding_days=holding_days,
                        entry_date=lot.entry_date,
                        entry_price=lot.entry_price,
                        entry_ref_date=lot.entry_ref_date,
                        entry_ref_price=lot.entry_ref_price,
                    )
                )
                lots.remove(lot)

        if pd.notna(buy_price):
            buy_price = float(buy_price)
            if mode == "all_in" and lots:
                pass
            else:
                alloc_cash = cash if mode == "all_in" else cash * buy_fraction
                qty = _calc_qty(asset, alloc_cash, buy_price)
                if qty > 0:
                    notional = buy_price * qty * asset.multiplier
                    fees = calculate_fees(asset, "BUY", notional)
                    if asset.asset_type == "future":
                        margin = notional * max(asset.margin_ratio, 0.0)
                        if cash >= margin + fees:
                            cash -= margin
                            margin_used += margin
                            cash -= fees
                            lots.append(
                                TradeLot(
                                    symbol=asset.symbol,
                                    qty=qty,
                                    entry_date=date,
                                    entry_price=buy_price,
                                    entry_ref_date=row.get("buy_ref_date"),
                                    entry_ref_price=buy_price,
                                )
                            )
                            trades.append(
                                Trade(
                                    date=date,
                                    symbol=asset.symbol,
                                    action="BUY",
                                    price=buy_price,
                                    qty=qty,
                                    notional=notional,
                                    fees=fees,
                                    cash_after=cash,
                                    pnl=-fees,
                                    buy_ref_date=row.get("buy_ref_date"),
                                    entry_date=date,
                                    entry_price=buy_price,
                                    entry_ref_date=row.get("buy_ref_date"),
                                    entry_ref_price=buy_price,
                                )
                            )
                    else:
                        if cash >= notional + fees:
                            cash -= notional
                            cash -= fees
                            lots.append(
                                TradeLot(
                                    symbol=asset.symbol,
                                    qty=qty,
                                    entry_date=date,
                                    entry_price=buy_price,
                                    entry_ref_date=row.get("buy_ref_date"),
                                    entry_ref_price=buy_price,
                                )
                            )
                            trades.append(
                                Trade(
                                    date=date,
                                    symbol=asset.symbol,
                                    action="BUY",
                                    price=buy_price,
                                    qty=qty,
                                    notional=notional,
                                    fees=fees,
                                    cash_after=cash,
                                    pnl=-fees,
                                    buy_ref_date=row.get("buy_ref_date"),
                                    entry_date=date,
                                    entry_price=buy_price,
                                    entry_ref_date=row.get("buy_ref_date"),
                                    entry_ref_price=buy_price,
                                )
                            )

        if asset.asset_type == "future":
            close_price = float(row.get("close", 0.0))
            if prev_close is not None and lots:
                total_qty = sum(lot.qty for lot in lots)
                cash += (close_price - prev_close) * asset.multiplier * total_qty
            prev_close = close_price

        equity = _calculate_equity(asset, cash, lots, row, margin_used)
        equity_curve.append({"date": date, "equity": equity, "cash": cash})

    return trades, equity_curve


def _backtest_multi(
    assets: List[Asset],
    data_map: Dict[str, pd.DataFrame],
    initial_capital: float,
    buy_fraction: float,
) -> Tuple[List[Trade], List[Dict]]:
    cash = float(initial_capital)
    trades: List[Trade] = []
    equity_curve: List[Dict] = []

    lots_by_symbol: Dict[str, List[TradeLot]] = {a.symbol: [] for a in assets}
    prev_close: Dict[str, float] = {}
    margin_used: Dict[str, float] = {a.symbol: 0.0 for a in assets}

    all_dates = set()
    for df in data_map.values():
        all_dates.update(df["date"].astype(str).tolist())
    all_dates = sorted(all_dates)

    for date in all_dates:
        row_map = {}
        for asset in assets:
            df = data_map[asset.symbol]
            row = df[df["date"].astype(str) == date]
            row_map[asset.symbol] = row.iloc[0] if not row.empty else None

        for asset in assets:
            row = row_map.get(asset.symbol)
            if row is None:
                continue
            if pd.isna(row.get("sell_price")):
                continue
            if not lots_by_symbol[asset.symbol]:
                continue

            sell_price = float(row.get("sell_price"))
            sell_ref_date = row.get("sell_ref_date")
            last_close = prev_close.get(asset.symbol)

            for lot in list(lots_by_symbol[asset.symbol]):
                notional = sell_price * lot.qty * asset.multiplier
                fees = calculate_fees(asset, "SELL", notional)
                pnl_total = (sell_price - lot.entry_price) * lot.qty * asset.multiplier

                if asset.asset_type == "future":
                    margin_release = lot.entry_price * lot.qty * asset.multiplier * max(asset.margin_ratio, 0.0)
                    margin_used[asset.symbol] -= margin_release
                    cash += margin_release
                    if last_close is not None:
                        pnl_delta = (sell_price - last_close) * lot.qty * asset.multiplier
                    else:
                        pnl_delta = pnl_total
                    cash += pnl_delta
                else:
                    cash += notional

                cash -= fees

                holding_days = None
                if lot.entry_date and date:
                    try:
                        holding_days = (pd.to_datetime(date) - pd.to_datetime(lot.entry_date)).days
                    except Exception:
                        holding_days = None

                trades.append(
                    Trade(
                        date=str(date),
                        symbol=asset.symbol,
                        action="SELL",
                        price=sell_price,
                        qty=lot.qty,
                        notional=notional,
                        fees=fees,
                        cash_after=cash,
                        pnl=pnl_total - fees,
                        buy_ref_date=lot.entry_ref_date,
                        sell_ref_date=sell_ref_date,
                        holding_days=holding_days,
                        entry_date=lot.entry_date,
                        entry_price=lot.entry_price,
                        entry_ref_date=lot.entry_ref_date,
                        entry_ref_price=lot.entry_ref_price,
                    )
                )
                lots_by_symbol[asset.symbol].remove(lot)

        buy_candidates = []
        for asset in assets:
            row = row_map.get(asset.symbol)
            if row is None:
                continue
            if pd.notna(row.get("buy_price")):
                buy_candidates.append((asset, row))

        if buy_candidates:
            alloc_per = cash / len(buy_candidates)
            for asset, row in buy_candidates:
                buy_price = float(row.get("buy_price"))
                qty = _calc_qty(asset, alloc_per, buy_price)
                if qty <= 0:
                    continue
                notional = buy_price * qty * asset.multiplier
                fees = calculate_fees(asset, "BUY", notional)
                if asset.asset_type == "future":
                    margin = notional * max(asset.margin_ratio, 0.0)
                    if cash >= margin + fees:
                        cash -= margin
                        margin_used[asset.symbol] += margin
                        cash -= fees
                        lots_by_symbol[asset.symbol].append(
                            TradeLot(
                                symbol=asset.symbol,
                                qty=qty,
                                entry_date=str(date),
                                entry_price=buy_price,
                                entry_ref_date=row.get("buy_ref_date"),
                                entry_ref_price=buy_price,
                            )
                        )
                        trades.append(
                            Trade(
                                date=str(date),
                                symbol=asset.symbol,
                                action="BUY",
                                price=buy_price,
                                qty=qty,
                                notional=notional,
                                fees=fees,
                                cash_after=cash,
                                pnl=-fees,
                                buy_ref_date=row.get("buy_ref_date"),
                                entry_date=str(date),
                                entry_price=buy_price,
                                entry_ref_date=row.get("buy_ref_date"),
                                entry_ref_price=buy_price,
                            )
                        )
                else:
                    if cash >= notional + fees:
                        cash -= notional
                        cash -= fees
                        lots_by_symbol[asset.symbol].append(
                            TradeLot(
                                symbol=asset.symbol,
                                qty=qty,
                                entry_date=str(date),
                                entry_price=buy_price,
                                entry_ref_date=row.get("buy_ref_date"),
                                entry_ref_price=buy_price,
                            )
                        )
                        trades.append(
                            Trade(
                                date=str(date),
                                symbol=asset.symbol,
                                action="BUY",
                                price=buy_price,
                                qty=qty,
                                notional=notional,
                                fees=fees,
                                cash_after=cash,
                                pnl=-fees,
                                buy_ref_date=row.get("buy_ref_date"),
                                entry_date=str(date),
                                entry_price=buy_price,
                                entry_ref_date=row.get("buy_ref_date"),
                                entry_ref_price=buy_price,
                            )
                        )

        for asset in assets:
            if asset.asset_type != "future":
                continue
            row = row_map.get(asset.symbol)
            if row is None:
                continue
            close_price = float(row.get("close", 0.0))
            last_close = prev_close.get(asset.symbol)
            if last_close is not None and lots_by_symbol[asset.symbol]:
                total_qty = sum(lot.qty for lot in lots_by_symbol[asset.symbol])
                cash += (close_price - last_close) * asset.multiplier * total_qty
            prev_close[asset.symbol] = close_price

        equity = cash
        for asset in assets:
            row = row_map.get(asset.symbol)
            if row is None:
                continue
            equity += _calculate_equity(asset, 0.0, lots_by_symbol[asset.symbol], row, margin_used[asset.symbol])

        equity_curve.append({"date": str(date), "equity": equity, "cash": cash})

    return trades, equity_curve


def _calculate_equity(
    asset: Asset,
    cash: float,
    lots: List[TradeLot],
    row: pd.Series,
    margin_used: float = 0.0,
) -> float:
    if asset.asset_type == "future":
        return cash + margin_used

    if not lots:
        return cash

    close_price = float(row.get("close", 0.0))
    total_qty = sum(lot.qty for lot in lots)
    return cash + close_price * total_qty
