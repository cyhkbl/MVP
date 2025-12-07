from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

from common import get_settings
from pipeline.db import engine
from pipeline.metrics import aggregate_by_industry, calc_log_return, calc_rolling_volatility

st.set_page_config(page_title="Market Data Dashboard", layout="wide")
st.title("Market Data Dashboard")


def _db_exists() -> bool:
    settings = get_settings()
    if settings.DB_URL.startswith("sqlite:///"):
        db_path = Path(settings.DB_URL.replace("sqlite:///", ""))
        return db_path.exists()
    return True


def _query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine.begin() as conn:
        return pd.read_sql(text(sql), conn, params=params)


@st.cache_data(ttl=300)
def list_available_dates() -> list[dt.date]:
    if not _db_exists():
        return []
    df = _query("SELECT DISTINCT trade_date FROM fact_daily_bar ORDER BY trade_date DESC")
    return [d.date() for d in pd.to_datetime(df["trade_date"]).tolist()]


@st.cache_data(ttl=300)
def load_daily(date: dt.date) -> pd.DataFrame:
    if not _db_exists():
        return pd.DataFrame()
    return _query(
        """
        SELECT symbol, trade_date, open, high, low, close, prev_close, volume, amount
        FROM fact_daily_bar
        WHERE trade_date = :d
        """,
        params={"d": str(date)},
    )


@st.cache_data(ttl=300)
def load_symbol_history(symbol: str, days: int) -> pd.DataFrame:
    if not _db_exists():
        return pd.DataFrame()
    return _query(
        """
        SELECT symbol, trade_date, close, prev_close, volume, amount
        FROM fact_daily_bar
        WHERE symbol = :s
        ORDER BY trade_date DESC
        LIMIT :limit
        """,
        params={"s": symbol, "limit": days},
    ).sort_values("trade_date")


@st.cache_data(ttl=300)
def load_quality_reports(limit: int = 50) -> pd.DataFrame:
    if not _db_exists():
        return pd.DataFrame()
    try:
        return _query(
            """
            SELECT dataset, check_name, biz_date, status, details_json, created_at
            FROM quality_report
            ORDER BY created_at DESC
            LIMIT :limit
            """,
            params={"limit": limit},
        )
    except Exception:
        return pd.DataFrame()


if not _db_exists():
    st.warning("数据库未初始化或为空，请先运行补数脚本：`python -m src.jobs.run_daily --init-db --date <YYYY-MM-DD>`")
    st.stop()


tab_overview, tab_industry, tab_symbol, tab_quality = st.tabs(["市场概览", "行业/分组", "个股详情", "数据质量"])

with tab_overview:
    dates = list_available_dates()
    if not dates:
        st.info("暂无数据，请先跑批。")
    else:
        selected_date = st.selectbox("选择交易日", options=dates, index=0, format_func=lambda d: d.strftime("%Y-%m-%d"))
        daily_df = load_daily(selected_date)
        if daily_df.empty:
            st.warning("所选日期无数据。")
        else:
            daily_df["pct_chg"] = (daily_df["close"] / daily_df["prev_close"] - 1).replace([pd.NA, pd.NaT], 0)
            up = int((daily_df["pct_chg"] > 0).sum())
            down = int((daily_df["pct_chg"] < 0).sum())
            col1, col2, col3 = st.columns(3)
            col1.metric("上涨家数", up)
            col2.metric("下跌家数", down)
            col3.metric("样本数", len(daily_df))

            st.subheader("Top 20 涨幅")
            st.dataframe(daily_df.sort_values("pct_chg", ascending=False).head(20))
            st.subheader("Top 20 跌幅")
            st.dataframe(daily_df.sort_values("pct_chg", ascending=True).head(20))
            st.subheader("Top 20 成交额")
            st.dataframe(daily_df.sort_values("amount", ascending=False).head(20))

with tab_industry:
    dates = list_available_dates()
    if not dates:
        st.info("暂无数据。")
    else:
        selected_date = st.selectbox("选择交易日（行业）", options=dates, index=0, key="industry_date")
        daily_df = load_daily(selected_date)
        industry_df = pd.DataFrame(columns=["symbol", "industry_id"])
        agg = aggregate_by_industry(daily_df, industry_df)
        if agg.empty:
            st.info("缺少行业映射，已按交易所占位分组。")
        fig = px.bar(agg, x=agg.columns[0], y="avg_pct_chg", title="分组平均涨跌幅")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(agg.rename(columns={agg.columns[0]: "group"}))

with tab_symbol:
    symbol = st.text_input("输入 symbol（如 000001.SZ）", value="000001.SZ")
    days = st.slider("回看天数", min_value=30, max_value=180, value=90, step=10)
    hist_df = load_symbol_history(symbol, days)
    if hist_df.empty:
        st.info("暂无该标的数据。")
    else:
        hist_df["trade_date"] = pd.to_datetime(hist_df["trade_date"])
        fig_price = px.line(hist_df, x="trade_date", y="close", title="收盘价")
        st.plotly_chart(fig_price, use_container_width=True)

        hist_df["log_ret"] = calc_log_return(hist_df)
        hist_df["volatility"] = calc_rolling_volatility(hist_df["log_ret"], window=20, ann_factor=252)
        fig_vol = px.line(hist_df, x="trade_date", y="volatility", title="20日年化波动率")
        st.plotly_chart(fig_vol, use_container_width=True)

with tab_quality:
    qdf = load_quality_reports(limit=50)
    if qdf.empty:
        st.info("暂无质量结果，待跑批后查看。")
    else:
        st.dataframe(qdf)
