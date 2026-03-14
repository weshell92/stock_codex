from __future__ import annotations

from typing import Dict

import pandas as pd

from .models import Asset


DEFAULT_ASSETS_PATH = "configs/assets.csv"


def _read_assets_csv(path: str) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="gbk")


def _to_float(value, default=0.0):
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_int(value, default=0):
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def load_assets(path: str = DEFAULT_ASSETS_PATH) -> Dict[str, Asset]:
    df = _read_assets_csv(path)
    assets: Dict[str, Asset] = {}

    for _, row in df.iterrows():
        asset = Asset(
            symbol=str(row.get("symbol", "")).strip(),
            name=str(row.get("name", "")).strip(),
            asset_type=str(row.get("asset_type", "stock")).strip().lower(),
            exchange=str(row.get("exchange", "")).strip(),
            lot_size=_to_int(row.get("lot_size", 100), 100),
            multiplier=_to_float(row.get("multiplier", 1.0), 1.0),
            margin_ratio=_to_float(row.get("margin_ratio", 0.0), 0.0),
            provider=str(row.get("provider", "baostock")).strip().lower(),
            commission_rate=_to_float(row.get("commission_rate", 0.0003), 0.0003),
            stamp_rate=_to_float(row.get("stamp_rate", 0.001), 0.001),
            provider_func=str(row.get("provider_func", "")).strip() or None,
            provider_kwargs=str(row.get("provider_kwargs", "")).strip() or None,
        )
        if asset.symbol:
            assets[asset.symbol] = asset
        if asset.name:
            assets[asset.name] = asset

    return assets
