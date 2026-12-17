"""Allow monthly KPI totals larger than an individual sale."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("kpi") as batch:
        batch.alter_column("value", type_=sa.Numeric(30, 4), existing_type=sa.Numeric(12, 4),
                           existing_nullable=False)


def downgrade():
    oversized = op.get_bind().scalar(sa.text("SELECT COUNT(*) FROM kpi WHERE abs(value) >= 100000000"))
    if oversized:
        raise RuntimeError(f"{oversized} KPI values exceed the precision of the previous schema")
    with op.batch_alter_table("kpi") as batch:
        batch.alter_column("value", type_=sa.Numeric(12, 4), existing_type=sa.Numeric(30, 4),
                           existing_nullable=False)
