from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Generator, Iterable


def ensure_dir(path: str | Path) -> Path:
    """Create directory if missing and return Path."""
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def parse_date(s: str) -> dt.date:
    """Parse ISO date string to date."""
    return dt.date.fromisoformat(s)


def daterange(start: dt.date, end: dt.date) -> Iterable[dt.date]:
    """Yield dates from start to end (inclusive)."""
    current = start
    step = dt.timedelta(days=1)
    while current <= end:
        yield current
        current += step
