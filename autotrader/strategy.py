from __future__ import annotations

from typing import Optional, Tuple

import pandas as pd


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate historical extreme breakout signals.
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

        # Update historical extremes using today's data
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
