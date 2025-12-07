"""initial tables

Revision ID: 0001_init
Revises: 
Create Date: 2025-12-07
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dim_symbol",
        sa.Column("symbol", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("exchange", sa.String(), nullable=False),
        sa.Column("list_date", sa.Date(), nullable=True),
    )

    op.create_table(
        "dim_industry",
        sa.Column("industry_id", sa.String(), primary_key=True),
        sa.Column("industry_name", sa.String(), nullable=False),
        sa.Column("industry_level", sa.String(), nullable=True),
    )

    op.create_table(
        "bridge_symbol_industry",
        sa.Column("symbol", sa.String(), sa.ForeignKey("dim_symbol.symbol"), primary_key=True),
        sa.Column("industry_id", sa.String(), sa.ForeignKey("dim_industry.industry_id"), primary_key=True),
        sa.Column("as_of_date", sa.Date(), primary_key=True),
    )

    op.create_table(
        "fact_daily_bar",
        sa.Column("symbol", sa.String(), sa.ForeignKey("dim_symbol.symbol"), primary_key=True),
        sa.Column("trade_date", sa.Date(), primary_key=True),
        sa.Column("open", sa.Float(), nullable=True),
        sa.Column("high", sa.Float(), nullable=True),
        sa.Column("low", sa.Float(), nullable=True),
        sa.Column("close", sa.Float(), nullable=True),
        sa.Column("prev_close", sa.Float(), nullable=True),
        sa.Column("volume", sa.Float(), nullable=True),
        sa.Column("amount", sa.Float(), nullable=True),
    )

    op.create_table(
        "quality_report",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("dataset", sa.String(), nullable=False),
        sa.Column("check_name", sa.String(), nullable=False),
        sa.Column("biz_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("details_json", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("quality_report")
    op.drop_table("fact_daily_bar")
    op.drop_table("bridge_symbol_industry")
    op.drop_table("dim_industry")
    op.drop_table("dim_symbol")
