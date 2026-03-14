from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Asset:
    symbol: str
    name: str
    asset_type: str  # stock, etf, future
    exchange: str
    lot_size: int = 100
    multiplier: float = 1.0
    margin_ratio: float = 0.0
    provider: str = "baostock"
    commission_rate: float = 0.0003
    stamp_rate: float = 0.001
    provider_func: Optional[str] = None
    provider_kwargs: Optional[str] = None  # JSON string for provider-specific params


@dataclass
class TradeLot:
    symbol: str
    qty: int
    entry_date: str
    entry_price: float
    entry_ref_date: Optional[str]
    entry_ref_price: Optional[float]


@dataclass
class Trade:
    date: str
    symbol: str
    action: str  # BUY / SELL
    price: float
    qty: int
    notional: float
    fees: float
    cash_after: float
    pnl: float
    buy_ref_date: Optional[str] = None
    sell_ref_date: Optional[str] = None
    holding_days: Optional[int] = None
    entry_date: Optional[str] = None
    entry_price: Optional[float] = None
    entry_ref_date: Optional[str] = None
    entry_ref_price: Optional[float] = None
