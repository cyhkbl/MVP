from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from common import get_settings


def transform_daily_bars(raw_paths: Iterable[Path]) -> pd.DataFrame:
    """
    Load raw parquet files, standardize, de-duplicate, and write staged output.
    """
    paths = list(raw_paths)
    if not paths:
        return pd.DataFrame(
            columns=["symbol", "trade_date", "open", "high", "low", "close", "prev_close", "volume", "amount", "pct_chg"]
        )

    frames: list[pd.DataFrame] = []
    for path in paths:
        if not Path(path).exists():
            continue
        df = pd.read_parquet(path)
        if not df.empty:
            frames.append(df)

    if not frames:
        return pd.DataFrame(
            columns=["symbol", "trade_date", "open", "high", "low", "close", "prev_close", "volume", "amount", "pct_chg"]
        )

    df_all = pd.concat(frames, ignore_index=True)
    df_all["trade_date"] = pd.to_datetime(df_all["trade_date"]).dt.date

    numeric_cols = ["open", "high", "low", "close", "prev_close", "volume", "amount"]
    for col in numeric_cols:
        if col in df_all:
            df_all[col] = pd.to_numeric(df_all[col], errors="coerce")

    df_all.sort_values(["symbol", "trade_date"], inplace=True)
    if "prev_close" not in df_all or df_all["prev_close"].isna().all():
        df_all["prev_close"] = df_all.groupby("symbol")["close"].shift(1)

    df_all["pct_chg"] = df_all.apply(
        lambda row: (row["close"] / row["prev_close"] - 1) if pd.notna(row["prev_close"]) and row["prev_close"] else None,
        axis=1,
    )

    df_all = df_all.drop_duplicates(subset=["symbol", "trade_date"], keep="last")
    df_all = df_all[
        ["symbol", "trade_date", "open", "high", "low", "close", "prev_close", "volume", "amount", "pct_chg"]
    ]

    settings = get_settings()
    staged_dir = Path(settings.STAGED_DIR) / "daily_bars"
    staged_dir.mkdir(parents=True, exist_ok=True)
    start_date = df_all["trade_date"].min()
    end_date = df_all["trade_date"].max()
    staged_path = staged_dir / f"{start_date}_{end_date}.parquet"
    df_all.to_parquet(staged_path, index=False)

    return df_all
