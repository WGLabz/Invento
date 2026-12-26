"""add secondary indexes and check constraints

Revision ID: 0002_indexes_and_constraints
Revises: 0001_initial_schema
Create Date: 2026-12-26 16:20:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_indexes_and_constraints"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_components_category_id", "components", ["category_id"])
    op.create_index("ix_components_box_id", "components", ["box_id"])
    op.create_index("ix_components_name", "components", ["name"])
    op.create_index("ix_components_date_added", "components", ["date_added"])

    op.create_index("ix_order_parts_order_id", "order_parts", ["order_id"])
    op.create_index("ix_order_parts_component_id", "order_parts", ["component_id"])

    op.create_index("ix_general_usage_component_id", "general_usage", ["component_id"])
    op.create_index("ix_general_usage_usage_date", "general_usage", ["usage_date"])

    op.create_index("ix_orders_vendor_id", "orders", ["vendor_id"])
    op.create_index("ix_orders_status", "orders", ["status"])
    op.create_index("ix_orders_order_date", "orders", ["order_date"])

    op.create_index("ix_project_components_component_id", "project_components", ["component_id"])
    op.create_index("ix_boxes_box_code", "boxes", ["box_code"])
    op.create_index("ix_categories_category_name", "categories", ["category_name"])

    # Use NOT VALID on PostgreSQL so legacy rows never block migration; new writes are checked.
    checks = [
        ("ck_order_parts_qty_pos", "order_parts", "quantity_ordered > 0"),
        ("ck_order_parts_unit_cost_nonneg", "order_parts", "unit_cost >= 0"),
        ("ck_general_usage_qty_pos", "general_usage", "quantity_used > 0"),
        ("ck_orders_total_cost_nonneg", "orders", "total_cost >= 0"),
        ("ck_project_components_qty_pos", "project_components", "quantity_used > 0"),
    ]
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for name, table, expr in checks:
            op.execute(f"ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({expr}) NOT VALID")
    else:
        for name, table, expr in checks:
            op.create_check_constraint(name, table, expr)


def downgrade() -> None:
    op.drop_constraint("ck_project_components_qty_pos", "project_components", type_="check")
    op.drop_constraint("ck_orders_total_cost_nonneg", "orders", type_="check")
    op.drop_constraint("ck_general_usage_qty_pos", "general_usage", type_="check")
    op.drop_constraint("ck_order_parts_unit_cost_nonneg", "order_parts", type_="check")
    op.drop_constraint("ck_order_parts_qty_pos", "order_parts", type_="check")

    op.drop_index("ix_categories_category_name", table_name="categories")
    op.drop_index("ix_boxes_box_code", table_name="boxes")
    op.drop_index("ix_project_components_component_id", table_name="project_components")
    op.drop_index("ix_orders_order_date", table_name="orders")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_index("ix_orders_vendor_id", table_name="orders")
    op.drop_index("ix_general_usage_usage_date", table_name="general_usage")
    op.drop_index("ix_general_usage_component_id", table_name="general_usage")
    op.drop_index("ix_order_parts_component_id", table_name="order_parts")
    op.drop_index("ix_order_parts_order_id", table_name="order_parts")
    op.drop_index("ix_components_date_added", table_name="components")
    op.drop_index("ix_components_name", table_name="components")
    op.drop_index("ix_components_box_id", table_name="components")
    op.drop_index("ix_components_category_id", table_name="components")
