from __future__ import annotations

from .models import Asset


def calculate_fees(asset: Asset, action: str, notional: float) -> float:
    commission = notional * asset.commission_rate if asset.commission_rate else 0.0
    stamp = 0.0
    if action.upper() == "SELL" and asset.stamp_rate:
        stamp = notional * asset.stamp_rate
    return commission + stamp
