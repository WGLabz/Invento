"""add min_stock_level to components

Revision ID: 0003_component_min_stock_level
Revises: 0002_indexes_and_constraints
Create Date: 2026-12-29 19:16:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_component_min_stock_level"
down_revision: str | None = "0002_indexes_and_constraints"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "components",
        sa.Column("min_stock_level", sa.Integer(), nullable=False, server_default="1"),
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "ALTER TABLE components "
            "ADD CONSTRAINT ck_components_min_stock_nonneg CHECK (min_stock_level >= 0) NOT VALID"
        )
    else:
        op.create_check_constraint(
            "ck_components_min_stock_nonneg", "components", "min_stock_level >= 0"
        )


def downgrade() -> None:
    op.drop_constraint("ck_components_min_stock_nonneg", "components", type_="check")
    op.drop_column("components", "min_stock_level")
