from __future__ import annotations

from typing import Callable, Optional

import pandas as pd


def generate_signals_historical(df: pd.DataFrame) -> pd.DataFrame:
    """
    Historical extreme breakout.
    Buy when today's low < prior historical low; sell when today's high > prior historical high.
    Execution price uses the prior extreme price and records the extreme date.
    """
    if df.empty:
        return df

    df = df.sort_values(by="date").reset_index(drop=True).copy()

    buy_prices = []
    sell_prices = []
    buy_ref_dates = []
    sell_ref_dates = []

    prior_min_low: Optional[float] = None
    prior_min_date: Optional[str] = None
    prior_max_high: Optional[float] = None
    prior_max_date: Optional[str] = None

    for i in range(len(df)):
        current_low = float(df.loc[i, "low"])
        current_high = float(df.loc[i, "high"])

        buy_price = None
        sell_price = None
        buy_ref_date = None
        sell_ref_date = None

        if prior_min_low is not None and current_low < prior_min_low:
            buy_price = prior_min_low
            buy_ref_date = prior_min_date

        if prior_max_high is not None and current_high > prior_max_high:
            sell_price = prior_max_high
            sell_ref_date = prior_max_date

        buy_prices.append(buy_price)
        sell_prices.append(sell_price)
        buy_ref_dates.append(buy_ref_date)
        sell_ref_dates.append(sell_ref_date)

        if prior_min_low is None or current_low < prior_min_low:
            prior_min_low = current_low
            prior_min_date = df.loc[i, "date"]

        if prior_max_high is None or current_high > prior_max_high:
            prior_max_high = current_high
            prior_max_date = df.loc[i, "date"]

    df["buy_price"] = buy_prices
    df["sell_price"] = sell_prices
    df["buy_ref_date"] = buy_ref_dates
    df["sell_ref_date"] = sell_ref_dates

    df["buy_signal"] = df["buy_price"].notna()
    df["sell_signal"] = df["sell_price"].notna()
    return df


def generate_signals_fanglang(df: pd.DataFrame) -> pd.DataFrame:
    """
    ∑¿¿« ı:
    Buy when today's low < yesterday's low, execute at yesterday's low.
    Sell when today's high > yesterday's high, execute at yesterday's high.
    """
    if df.empty:
        return df

    df = df.sort_values(by="date").reset_index(drop=True).copy()

    buy_prices = [None]
    sell_prices = [None]
    buy_ref_dates = [None]
    sell_ref_dates = [None]

    for i in range(1, len(df)):
        current_low = float(df.loc[i, "low"])
        current_high = float(df.loc[i, "high"])
        prev_low = float(df.loc[i - 1, "low"])
        prev_high = float(df.loc[i - 1, "high"])
        prev_date = df.loc[i - 1, "date"]

        buy_price = None
        sell_price = None
        buy_ref_date = None
        sell_ref_date = None

        if current_low < prev_low:
            buy_price = prev_low
            buy_ref_date = prev_date

        if current_high > prev_high:
            sell_price = prev_high
            sell_ref_date = prev_date

        buy_prices.append(buy_price)
        sell_prices.append(sell_price)
        buy_ref_dates.append(buy_ref_date)
        sell_ref_dates.append(sell_ref_date)

    df["buy_price"] = buy_prices
    df["sell_price"] = sell_prices
    df["buy_ref_date"] = buy_ref_dates
    df["sell_ref_date"] = sell_ref_dates

    df["buy_signal"] = df["buy_price"].notna()
    df["sell_signal"] = df["sell_price"].notna()
    return df


def get_strategy(name: str) -> Callable[[pd.DataFrame], pd.DataFrame]:
    key = name.lower().strip()
    if key in {"historical", "historical_extreme", "extreme"}:
        return generate_signals_historical
    if key in {"fanglang", "∑¿¿« ı", "defense"}:
        return generate_signals_fanglang
    raise ValueError(f"Unknown strategy: {name}")


def generate_signals(df: pd.DataFrame, strategy: str = "historical") -> pd.DataFrame:
    generator = get_strategy(strategy)
    return generator(df)
