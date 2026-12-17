"""Store monthly currency imports without duplicate pairs."""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "exchange_rates",
        sa.Column("period", sa.String(7), primary_key=True),
        sa.Column("pair", sa.String(7), primary_key=True),
        sa.Column("rate", sa.String(64), nullable=False),
    )


def downgrade():
    op.drop_table("exchange_rates")
