from __future__ import annotations

import json
import os
from typing import Dict, Optional

import pandas as pd

from .models import Asset

class DataProvider:
    def get_history(self, asset: Asset, start_date: str, end_date: str) -> pd.DataFrame:
        raise NotImplementedError


class BaostockProvider(DataProvider):
    def get_history(self, asset: Asset, start_date: str, end_date: str) -> pd.DataFrame:
        try:
            import baostock as bs
        except ImportError as exc:
            raise RuntimeError("baostock is required for this provider") from exc

        login = bs.login()
        if login.error_code != "0":
            raise RuntimeError(f"baostock login failed: {login.error_msg}")

        rs = bs.query_history_k_data_plus(
            asset.symbol,
            "date,open,high,low,close,volume",
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag="3",
        )
        if rs.error_code != "0":
            bs.logout()
            raise RuntimeError(f"baostock query failed: {rs.error_msg}")

        rows = []
        while rs.next():
            rows.append(rs.get_row_data())

        bs.logout()

        df = pd.DataFrame(rows, columns=rs.fields)
        if df.empty:
            return df

        df = df[df["volume"].astype(str) != "0"].copy()
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = df[col].astype(float)
        df = df.sort_values(by="date").reset_index(drop=True)
        return df


class AkShareProvider(DataProvider):
    def get_history(self, asset: Asset, start_date: str, end_date: str) -> pd.DataFrame:
        try:
            import akshare as ak
        except ImportError as exc:
            raise RuntimeError("akshare is required for this provider") from exc

        if not asset.provider_func:
            raise RuntimeError("AkShare provider requires provider_func in assets config")

        func = getattr(ak, asset.provider_func, None)
        if func is None:
            raise RuntimeError(f"AkShare function not found: {asset.provider_func}")

        kwargs = {}
        if asset.provider_kwargs:
            try:
                kwargs = json.loads(asset.provider_kwargs)
            except json.JSONDecodeError as exc:
                raise RuntimeError("Invalid provider_kwargs JSON in assets config") from exc

        if "symbol" not in kwargs:
            kwargs["symbol"] = asset.symbol
        if "start_date" not in kwargs:
            kwargs["start_date"] = start_date
        if "end_date" not in kwargs:
            kwargs["end_date"] = end_date

        df = func(**kwargs)
        if df is None or df.empty:
            return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])

        column_map = {
            "日期": "date",
            "date": "date",
            "开盘": "open",
            "open": "open",
            "最高": "high",
            "high": "high",
            "最低": "low",
            "low": "low",
            "收盘": "close",
            "close": "close",
            "成交量": "volume",
            "volume": "volume",
        }
        df = df.rename(columns=column_map)
        df = df[[c for c in ["date", "open", "high", "low", "close", "volume"] if c in df.columns]].copy()
        for col in ["open", "high", "low", "close", "volume"]:
            if col in df.columns:
                df[col] = df[col].astype(float)
        df["date"] = df["date"].astype(str)
        df = df.sort_values(by="date").reset_index(drop=True)
        return df


class CsvProvider(DataProvider):
    def get_history(self, asset: Asset, start_date: str, end_date: str) -> pd.DataFrame:
        kwargs = {}
        if asset.provider_kwargs:
            try:
                kwargs = json.loads(asset.provider_kwargs)
            except json.JSONDecodeError as exc:
                raise RuntimeError("Invalid provider_kwargs JSON in assets config") from exc

        path = kwargs.get("path") if kwargs else None
        if not path:
            raise RuntimeError("CSV provider requires provider_kwargs with path")

        # path = os.path.normpath(path)
        path = '../data/sample_stock.csv'
        df = pd.read_csv(path)
        if df.empty:
            return df

        df["date"] = df["date"].astype(str)
        for col in ["open", "high", "low", "close", "volume"]:
            if col in df.columns:
                df[col] = df[col].astype(float)
        df = df.sort_values(by="date").reset_index(drop=True)
        df = df[(df["date"] >= start_date) & (df["date"] <= end_date)].reset_index(drop=True)
        return df


def get_provider(provider_name: str) -> DataProvider:
    name = provider_name.lower()
    if name == "baostock":
        return BaostockProvider()
    if name == "akshare":
        return AkShareProvider()
    if name == "csv":
        return CsvProvider()
    raise RuntimeError(f"Unknown provider: {provider_name}")
