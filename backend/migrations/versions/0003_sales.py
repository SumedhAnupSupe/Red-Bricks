"""Add durable sales records and immutable rate snapshots."""

from alembic import op
import sqlalchemy as sa

revision = "0003_sales"
down_revision = "0002_customers_rates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    uuid_type = sa.Uuid()
    op.create_table(
        "sale_records",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("idempotency_key", uuid_type, nullable=False),
        sa.Column("challan_number", sa.String(80), nullable=False),
        sa.Column("sale_date", sa.Date(), nullable=False),
        sa.Column("vehicle_number", sa.String(40), nullable=False),
        sa.Column("brick_size", sa.String(16), nullable=False),
        sa.Column("has_additional_4_inch", sa.Boolean(), nullable=True),
        sa.Column("customer_id", uuid_type, sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity_4_inch", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("kiln_4_inch", sa.String(100), nullable=True),
        sa.Column("quantity_6_inch", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("kiln_6_inch", sa.String(100), nullable=True),
        sa.Column("rate_4_inch_snapshot", sa.Numeric(12, 2), nullable=True),
        sa.Column("rate_6_inch_snapshot", sa.Numeric(12, 2), nullable=True),
        sa.Column("created_by", uuid_type, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sale_records_idempotency_key", "sale_records", ["idempotency_key"], unique=True)
    op.create_index("ix_sale_records_challan_number", "sale_records", ["challan_number"])
    op.create_index("ix_sale_records_sale_date", "sale_records", ["sale_date"])
    op.create_index("ix_sale_records_customer_id", "sale_records", ["customer_id"])
    op.create_index("ix_sale_records_created_by", "sale_records", ["created_by"])


def downgrade() -> None:
    op.drop_index("ix_sale_records_created_by", table_name="sale_records")
    op.drop_index("ix_sale_records_customer_id", table_name="sale_records")
    op.drop_index("ix_sale_records_sale_date", table_name="sale_records")
    op.drop_index("ix_sale_records_challan_number", table_name="sale_records")
    op.drop_index("ix_sale_records_idempotency_key", table_name="sale_records")
    op.drop_table("sale_records")
