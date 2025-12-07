from __future__ import annotations

import argparse
import datetime as dt
import logging
from pathlib import Path
from typing import Any

from common import get_settings, parse_date, setup_logging
from pipeline.adapters.akshare_adapter import AkshareAdapter
from pipeline.etl import extract_daily_bars, transform_daily_bars, upsert_daily_bars, upsert_symbols
from pipeline.quality import (
    emit_quality_logs,
    write_quality_report,
    check_primary_key_duplicates,
    check_null_rate,
    check_price_relations,
    check_pct_change_outliers,
    check_amount_outliers_zscore,
)
from pipeline.db import init_db

logger = logging.getLogger(__name__)


def _resolve_date_args(args: argparse.Namespace) -> tuple[dt.date, dt.date]:
    if args.date:
        start = end = parse_date(args.date)
    else:
        if not args.start or not args.end:
            raise ValueError("Either --date or both --start and --end must be provided.")
        start = parse_date(args.start)
        end = parse_date(args.end)
    if start > end:
        raise ValueError("start date must be <= end date.")
    return start, end


def _maybe_init_db(init_db_flag: bool) -> None:
    settings = get_settings()
    db_path = None
    if settings.DB_URL.startswith("sqlite:///"):
        db_path = settings.DB_URL.replace("sqlite:///", "")
    if init_db_flag:
        init_db()
    elif db_path and not Path(db_path).exists():
        init_db()


def run_range(start: dt.date, end: dt.date, init_db_flag: bool, no_load: bool) -> dict[str, Any]:
    setup_logging()
    _maybe_init_db(init_db_flag)

    adapter = AkshareAdapter()
    logger.info("Running pipeline for %s to %s with adapter=%s", start, end, adapter.name)

    raw_paths = extract_daily_bars(adapter, start, end)
    df = transform_daily_bars(raw_paths)

    quality_results = []
    quality_results.extend(check_primary_key_duplicates(df))
    quality_results.extend(check_null_rate(df, ["open", "close", "volume", "amount"], threshold=0.05))
    quality_results.extend(check_price_relations(df))
    quality_results.extend(check_pct_change_outliers(df))
    quality_results.extend(check_amount_outliers_zscore(df))
    emit_quality_logs(quality_results)

    stats = {"raw_files": len(raw_paths), "staged_rows": int(df.shape[0]) if hasattr(df, "shape") else 0}
    if not no_load:
        symbol_df = adapter.fetch_symbol_list(end)
        symbol_load = upsert_symbols(symbol_df)
        load_result = upsert_daily_bars(df)
        write_quality_report(quality_results)
        stats.update(
            {
                "load_rows": load_result.get("rows_processed", 0),
                "symbol_rows": symbol_load.get("rows_processed", 0),
            }
        )
    else:
        stats.update({"load_rows": 0, "symbol_rows": 0})

    pass_count = sum(1 for r in quality_results if r.status == "PASS")
    warn_count = sum(1 for r in quality_results if r.status == "WARN")
    fail_count = sum(1 for r in quality_results if r.status == "FAIL")
    stats.update({"quality_pass": pass_count, "quality_warn": warn_count, "quality_fail": fail_count})

    logger.info("Pipeline summary: %s", stats)
    return stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run daily/backfill ETL jobs.")
    parser.add_argument("--date", type=str, help="单日 YYYY-MM-DD")
    parser.add_argument("--start", type=str, help="开始日期 YYYY-MM-DD")
    parser.add_argument("--end", type=str, help="结束日期 YYYY-MM-DD")
    parser.add_argument("--init-db", action="store_true", help="初始化数据库")
    parser.add_argument("--adapter", type=str, default="akshare", help="数据源适配器占位")
    parser.add_argument("--no-load", action="store_true", help="仅抽取和转换，不入库")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    start, end = _resolve_date_args(args)
    run_range(start, end, init_db_flag=args.init_db, no_load=args.no_load)


if __name__ == "__main__":
    main()
