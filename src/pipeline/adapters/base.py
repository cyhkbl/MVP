from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod

import pandas as pd


class MarketDataAdapter(ABC):
    """Abstract adapter for market and announcement data sources."""

    name: str

    @abstractmethod
    def fetch_trading_calendar(self, start: dt.date, end: dt.date) -> list[dt.date]:
        raise NotImplementedError

    @abstractmethod
    def fetch_symbol_list(self, as_of: dt.date) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def fetch_daily_bars(self, start: dt.date, end: dt.date) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def fetch_industry_map(self, as_of: dt.date) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def fetch_announcements(self, start: dt.date, end: dt.date) -> pd.DataFrame:
        raise NotImplementedError
