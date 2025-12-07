from __future__ import annotations

import dataclasses
from typing import Any

import numpy as np
import pandas as pd


@dataclasses.dataclass
class QualityResult:
    check_name: str
    dataset: str
    biz_date: str
    status: str
    details: dict[str, Any]


def _biz_date(df: pd.DataFrame) -> str:
    if "trade_date" in df and not df.empty:
        return str(pd.to_datetime(df["trade_date"]).max().date())
    return "N/A"


def check_primary_key_duplicates(df: pd.DataFrame) -> list[QualityResult]:
    if df.empty:
        return [
            QualityResult(
                check_name="primary_key_duplicates",
                dataset="daily_bars",
                biz_date=_biz_date(df),
                status="PASS",
                details={"count": 0},
            )
        ]

    dup_mask = df.duplicated(subset=["symbol", "trade_date"], keep=False)
    count = int(dup_mask.sum())
    status = "PASS" if count == 0 else "FAIL"
    return [
        QualityResult(
            check_name="primary_key_duplicates",
            dataset="daily_bars",
            biz_date=_biz_date(df),
            status=status,
            details={"count": count},
        )
    ]


def check_null_rate(df: pd.DataFrame, columns: list[str], threshold: float) -> list[QualityResult]:
    results: list[QualityResult] = []
    for col in columns:
        if df.empty or col not in df:
            rate = 1.0
        else:
            rate = float(df[col].isna().mean())
        status = "PASS" if rate <= threshold else "WARN"
        results.append(
            QualityResult(
                check_name=f"null_rate_{col}",
                dataset="daily_bars",
                biz_date=_biz_date(df),
                status=status,
                details={"null_rate": rate, "threshold": threshold},
            )
        )
    return results


def check_price_relations(df: pd.DataFrame) -> list[QualityResult]:
    if df.empty:
        return [
            QualityResult(
                check_name="price_relations",
                dataset="daily_bars",
                biz_date=_biz_date(df),
                status="PASS",
                details={"invalid_rows": 0},
            )
        ]
    mask = (df["high"] < df["low"]) | (df["close"] > df["high"]) | (df["close"] < df["low"])
    count = int(mask.sum())
    status = "PASS" if count == 0 else "FAIL"
    return [
        QualityResult(
            check_name="price_relations",
            dataset="daily_bars",
            biz_date=_biz_date(df),
            status=status,
            details={"invalid_rows": count},
        )
    ]


def check_pct_change_outliers(df: pd.DataFrame, threshold: float = 0.2) -> list[QualityResult]:
    if df.empty or "prev_close" not in df or "close" not in df:
        return [
            QualityResult(
                check_name="pct_change_outliers",
                dataset="daily_bars",
                biz_date=_biz_date(df),
                status="PASS",
                details={"outliers": 0},
            )
        ]

    pct = (df["close"] / df["prev_close"] - 1).replace([np.inf, -np.inf], np.nan)
    outliers = pct.abs() > threshold
    count = int(outliers.sum(skipna=True))
    status = "PASS" if count == 0 else "WARN"
    return [
        QualityResult(
            check_name="pct_change_outliers",
            dataset="daily_bars",
            biz_date=_biz_date(df),
            status=status,
            details={"outliers": count, "threshold": threshold},
        )
    ]


def check_amount_outliers_zscore(df: pd.DataFrame, z: float = 6.0) -> list[QualityResult]:
    if df.empty or "amount" not in df:
        return [
            QualityResult(
                check_name="amount_outliers_zscore",
                dataset="daily_bars",
                biz_date=_biz_date(df),
                status="PASS",
                details={"outliers": 0},
            )
        ]

    amount = pd.to_numeric(df["amount"], errors="coerce").dropna()
    if amount.empty or amount.std(ddof=0) == 0:
        return [
            QualityResult(
                check_name="amount_outliers_zscore",
                dataset="daily_bars",
                biz_date=_biz_date(df),
                status="PASS",
                details={"outliers": 0},
            )
        ]

    zscores = (amount - amount.mean()) / amount.std(ddof=0)
    count = int((zscores.abs() > z).sum())
    status = "PASS" if count == 0 else "WARN"
    return [
        QualityResult(
            check_name="amount_outliers_zscore",
            dataset="daily_bars",
            biz_date=_biz_date(df),
            status=status,
            details={"outliers": count, "threshold": z},
        )
    ]
