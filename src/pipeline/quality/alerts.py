from __future__ import annotations

import json
import logging
from typing import Iterable

from pipeline.db import SessionLocal
from pipeline.db.models import QualityReport
from .checks import QualityResult

logger = logging.getLogger(__name__)


def emit_quality_logs(results: Iterable[QualityResult]) -> None:
    for result in results:
        level = logging.INFO if result.status.upper() == "PASS" else logging.WARNING
        logger.log(
            level,
            "%s %s %s -> %s | %s",
            result.dataset,
            result.biz_date,
            result.check_name,
            result.status,
            result.details,
        )


def write_quality_report(results: Iterable[QualityResult]) -> None:
    rows = [
        QualityReport(
            dataset=res.dataset,
            check_name=res.check_name,
            biz_date=res.biz_date,
            status=res.status,
            details_json=json.dumps(res.details, ensure_ascii=False),
        )
        for res in results
    ]
    if not rows:
        return
    with SessionLocal() as session:
        session.add_all(rows)
        session.commit()
