from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Iterable

from common import get_settings
from pipeline.adapters.base import MarketDataAdapter


def _month_chunks(start: dt.date, end: dt.date) -> Iterable[tuple[dt.date, dt.date]]:
    """Yield (start, end) pairs for each month overlapping the range."""
    current = dt.date(start.year, start.month, 1)
    while current <= end:
        if current.month == 12:
            next_month = dt.date(current.year + 1, 1, 1)
        else:
            next_month = dt.date(current.year, current.month + 1, 1)
        chunk_start = max(current, start)
        chunk_end = min(next_month - dt.timedelta(days=1), end)
        yield chunk_start, chunk_end
        current = next_month


def extract_daily_bars(adapter: MarketDataAdapter, start: dt.date, end: dt.date) -> list[Path]:
    """
    Fetch daily bars by month and cache raw parquet files.

    Already cached files are skipped to ensure idempotency.
    """
    settings = get_settings()
    base_dir = Path(settings.RAW_DIR) / adapter.name / "daily_bars"
    base_dir.mkdir(parents=True, exist_ok=True)

    written_paths: list[Path] = []
    for chunk_start, chunk_end in _month_chunks(start, end):
        path = base_dir / f"{chunk_start:%Y-%m-%d}_{chunk_end:%Y-%m-%d}.parquet"
        if path.exists():
            written_paths.append(path)
            continue

        df = adapter.fetch_daily_bars(chunk_start, chunk_end)
        if df.empty:
            path.touch()
            written_paths.append(path)
            continue

        df.to_parquet(path, index=False)
        written_paths.append(path)
    return written_paths
