from __future__ import annotations

import datetime as dt
import logging
import time
from pathlib import Path
from typing import Any, Callable

import pandas as pd

from common import get_settings
from .base import MarketDataAdapter

logger = logging.getLogger(__name__)


class AkshareAdapter(MarketDataAdapter):
    """
    AkShare adapter for A-share daily bars.

    Uses `akshare.stock_zh_a_hist` (日线行情) with fields:
    - 日期 -> trade_date
    - 开盘 -> open
    - 收盘 -> close
    - 最高 -> high
    - 最低 -> low
    - 前收盘/前复权 -> prev_close (derived by shift)
    - 成交量 -> volume
    - 成交额 -> amount
    """

    name = "akshare"

    def __init__(self, max_symbols: int | None = 200) -> None:
        self.settings = get_settings()
        self.raw_root = Path(self.settings.RAW_DIR) / "akshare"
        self.raw_root.mkdir(parents=True, exist_ok=True)
        self.sleep_seconds = 1.0 / float(self.settings.QPS)
        self.max_symbols = max_symbols
        self.retry = self.settings.RETRY
        self.timeout = self.settings.TIMEOUT

    # --- helpers ---
    def _import_client(self):
        import akshare as ak  # type: ignore

        return ak

    def _normalize_symbol(self, code: str) -> str:
        exch = "SH" if code.startswith("6") else "SZ"
        return f"{code}.{exch}"

    def _denormalize_symbol(self, symbol: str) -> str:
        return symbol.split(".")[0]

    def _rate_limit(self) -> None:
        time.sleep(self.sleep_seconds)

    def _with_retry(self, func: Callable[[], Any]) -> Any:
        backoff = 1.0
        last_exc: Exception | None = None
        for attempt in range(self.retry):
            try:
                self._rate_limit()
                return func()
            except Exception as exc:  # pragma: no cover - network exceptions
                last_exc = exc
                logger.warning("AkShare call failed (attempt %s/%s): %s", attempt + 1, self.retry, exc)
                time.sleep(backoff)
                backoff *= 2
        if last_exc:
            raise last_exc
        raise RuntimeError("Retry loop exited unexpectedly")

    # --- interface implementations ---
    def fetch_trading_calendar(self, start: dt.date, end: dt.date) -> list[dt.date]:
        # Approximate with business days
        bdays = pd.bdate_range(start=start, end=end)
        return [d.date() for d in bdays]

    def fetch_symbol_list(self, as_of: dt.date) -> pd.DataFrame:
        ak = self._import_client()
        df = self._with_retry(lambda: ak.stock_info_a_code_name())  # code + name
        df = df.rename(columns={"code": "symbol", "name": "name"})
        df["symbol"] = df["symbol"].astype(str).str.zfill(6)
        df["exchange"] = df["symbol"].apply(lambda x: "SH" if x.startswith("6") else "SZ")
        df["symbol"] = df["symbol"].apply(self._normalize_symbol)
        if self.max_symbols:
            df = df.head(self.max_symbols)
        return df[["symbol", "name", "exchange"]]

    def fetch_daily_bars(self, start: dt.date, end: dt.date) -> pd.DataFrame:
        ak = self._import_client()
        symbol_df = self.fetch_symbol_list(end)
        if symbol_df.empty:
            return pd.DataFrame(columns=["symbol", "trade_date", "open", "high", "low", "close", "prev_close", "volume", "amount"])

        frames: list[pd.DataFrame] = []
        start_str = start.strftime("%Y%m%d")
        end_str = end.strftime("%Y%m%d")

        for _, row in symbol_df.iterrows():
            symbol = row["symbol"]
            raw_code = self._denormalize_symbol(symbol)

            def _call():
                return ak.stock_zh_a_hist(
                    symbol=raw_code,
                    start_date=start_str,
                    end_date=end_str,
                    adjust="qfq",
                )

            df_raw = self._with_retry(_call)
            if df_raw is None or df_raw.empty:
                continue

            mapping = {
                "日期": "trade_date",
                "开盘": "open",
                "最高": "high",
                "最低": "low",
                "收盘": "close",
                "成交量": "volume",
                "成交额": "amount",
            }
            df = df_raw.rename(columns=mapping)
            missing_cols = set(mapping.values()) - set(df.columns)
            for col in missing_cols:
                df[col] = None

            df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.date
            df["symbol"] = symbol
            frames.append(df[["symbol", "trade_date", "open", "high", "low", "close", "volume", "amount"]])

        if not frames:
            return pd.DataFrame(columns=["symbol", "trade_date", "open", "high", "low", "close", "prev_close", "volume", "amount"])

        combined = pd.concat(frames, ignore_index=True)
        combined.sort_values(["symbol", "trade_date"], inplace=True)
        combined["prev_close"] = combined.groupby("symbol")["close"].shift(1)
        combined = combined[(combined["trade_date"] >= start) & (combined["trade_date"] <= end)]
        combined = combined[["symbol", "trade_date", "open", "high", "low", "close", "prev_close", "volume", "amount"]]
        return combined

    def fetch_industry_map(self, as_of: dt.date) -> pd.DataFrame:
        return pd.DataFrame(columns=["symbol", "industry_id"])

    def fetch_announcements(self, start: dt.date, end: dt.date) -> pd.DataFrame:
        raise NotImplementedError("Announcement fetching not yet implemented.")
