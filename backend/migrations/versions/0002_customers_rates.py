"""Add customers and effective-dated customer rates."""

from alembic import op
import sqlalchemy as sa

revision = "0002_customers_rates"
down_revision = "0001_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    uuid_type = sa.Uuid()
    op.create_table(
        "customers",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_customers_name", "customers", ["name"], unique=True)

    op.create_table(
        "customer_rates",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("customer_id", uuid_type, sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("brick_size", sa.String(16), nullable=False),
        sa.Column("rate_per_1000", sa.Numeric(12, 2), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("customer_id", "brick_size", "effective_from", name="uq_customer_rate_effective_date"),
        sa.CheckConstraint("rate_per_1000 >= 0", name="ck_customer_rate_non_negative"),
    )
    op.create_index("ix_customer_rates_customer_id", "customer_rates", ["customer_id"])


def downgrade() -> None:
    op.drop_index("ix_customer_rates_customer_id", table_name="customer_rates")
    op.drop_table("customer_rates")
    op.drop_index("ix_customers_name", table_name="customers")
    op.drop_table("customers")
