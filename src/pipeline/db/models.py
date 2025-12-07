from __future__ import annotations

import datetime as dt

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class DimSymbol(Base):
    __tablename__ = "dim_symbol"

    symbol = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    exchange = Column(String, nullable=False)
    list_date = Column(Date, nullable=True)


class DimIndustry(Base):
    __tablename__ = "dim_industry"

    industry_id = Column(String, primary_key=True)
    industry_name = Column(String, nullable=False)
    industry_level = Column(String, nullable=True)


class BridgeSymbolIndustry(Base):
    __tablename__ = "bridge_symbol_industry"

    symbol = Column(String, ForeignKey("dim_symbol.symbol"), primary_key=True)
    industry_id = Column(String, ForeignKey("dim_industry.industry_id"), primary_key=True)
    as_of_date = Column(Date, primary_key=True)


class FactDailyBar(Base):
    __tablename__ = "fact_daily_bar"

    symbol = Column(String, ForeignKey("dim_symbol.symbol"), primary_key=True)
    trade_date = Column(Date, primary_key=True)
    open = Column(Float, nullable=True)
    high = Column(Float, nullable=True)
    low = Column(Float, nullable=True)
    close = Column(Float, nullable=True)
    prev_close = Column(Float, nullable=True)
    volume = Column(Float, nullable=True)
    amount = Column(Float, nullable=True)


class QualityReport(Base):
    __tablename__ = "quality_report"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset = Column(String, nullable=False)
    check_name = Column(String, nullable=False)
    biz_date = Column(Date, nullable=False)
    status = Column(String, nullable=False)
    details_json = Column(String, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
