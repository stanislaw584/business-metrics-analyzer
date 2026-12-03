"""Require positive sale revenue (BR-01)."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    count = op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM sales WHERE revenue <= 0"))
    if count:
        raise RuntimeError(f"Review {count} legacy sales with non-positive revenue before migrating")
    with op.batch_alter_table("sales") as batch:
        batch.drop_constraint("ck_sales_revenue", type_="check")
        batch.create_check_constraint("ck_sales_revenue", "revenue > 0")


def downgrade():
    with op.batch_alter_table("sales") as batch:
        batch.drop_constraint("ck_sales_revenue", type_="check")
        batch.create_check_constraint("ck_sales_revenue", "revenue >= 0")
