from __future__ import annotations

import numpy as np
import pandas as pd


def calc_pct_change(df: pd.DataFrame) -> pd.Series:
    """Percentage change based on close and prev_close."""
    if "close" not in df or "prev_close" not in df:
        return pd.Series(dtype=float)
    return (df["close"] / df["prev_close"]) - 1


def calc_log_return(df: pd.DataFrame) -> pd.Series:
    """Log return using close and prev_close."""
    if "close" not in df or "prev_close" not in df:
        return pd.Series(dtype=float)
    return np.log(df["close"] / df["prev_close"])


def calc_rolling_volatility(log_ret: pd.Series, window: int = 20, ann_factor: int = 252) -> pd.Series:
    """Annualized rolling volatility from log returns."""
    if log_ret.empty:
        return log_ret
    return log_ret.rolling(window=window).std() * np.sqrt(ann_factor)


def aggregate_by_industry(df_bars: pd.DataFrame, df_industry_map: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate pct change and amount by industry (or fallback grouping).

    If no industry map is provided, group by exchange or symbol prefix as a placeholder.
    """
    if df_bars.empty:
        return pd.DataFrame()

    df = df_bars.copy()
    if "pct_chg" not in df and {"close", "prev_close"}.issubset(df.columns):
        df["pct_chg"] = calc_pct_change(df)
    if not df_industry_map.empty and {"symbol", "industry_id"}.issubset(df_industry_map.columns):
        merged = df.merge(df_industry_map[["symbol", "industry_id"]], on="symbol", how="left")
        group_col = "industry_id"
    else:
        merged = df.copy()
        if "exchange" in merged:
            group_col = "exchange"
        else:
            merged["exchange"] = merged["symbol"].str[-2:]
            group_col = "exchange"

    agg = (
        merged.groupby(group_col)
        .agg(avg_pct_chg=("pct_chg", "mean"), total_amount=("amount", "sum"), count=("symbol", "count"))
        .reset_index()
    )
    return agg
