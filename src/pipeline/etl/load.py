from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from pipeline.db import engine


def _execute_many(statement: str, rows: list[dict]) -> None:
    if not rows:
        return
    with engine.begin() as conn:
        conn.execute(text(statement), rows)


def upsert_daily_bars(df: pd.DataFrame) -> dict:
    """
    Upsert daily bars into SQLite.
    """
    if df.empty:
        return {"rows_processed": 0}

    rows = []
    for row in df.to_dict(orient="records"):
        rows.append(
            {
                "symbol": row.get("symbol"),
                "trade_date": row.get("trade_date"),
                "open": row.get("open"),
                "high": row.get("high"),
                "low": row.get("low"),
                "close": row.get("close"),
                "prev_close": row.get("prev_close"),
                "volume": row.get("volume"),
                "amount": row.get("amount"),
            }
        )

    statement = """
    INSERT INTO fact_daily_bar (symbol, trade_date, open, high, low, close, prev_close, volume, amount)
    VALUES (:symbol, :trade_date, :open, :high, :low, :close, :prev_close, :volume, :amount)
    ON CONFLICT(symbol, trade_date) DO UPDATE SET
        open=excluded.open,
        high=excluded.high,
        low=excluded.low,
        close=excluded.close,
        prev_close=excluded.prev_close,
        volume=excluded.volume,
        amount=excluded.amount
    """
    _execute_many(statement, rows)
    return {"rows_processed": len(rows)}


def upsert_symbols(df_symbols: pd.DataFrame) -> dict:
    if df_symbols.empty:
        return {"rows_processed": 0}

    rows = []
    for row in df_symbols.to_dict(orient="records"):
        rows.append(
            {
                "symbol": row.get("symbol"),
                "name": row.get("name"),
                "exchange": row.get("exchange"),
                "list_date": row.get("list_date"),
            }
        )

    statement = """
    INSERT INTO dim_symbol (symbol, name, exchange, list_date)
    VALUES (:symbol, :name, :exchange, :list_date)
    ON CONFLICT(symbol) DO UPDATE SET
        name=excluded.name,
        exchange=excluded.exchange,
        list_date=excluded.list_date
    """
    _execute_many(statement, rows)
    return {"rows_processed": len(rows)}
