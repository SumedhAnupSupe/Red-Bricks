"""Add production and worker-payment records."""

import sqlalchemy as sa
from alembic import op

revision = "0004_employee_records"
down_revision = "0003_sales"
branch_labels = None
depends_on = None


def upgrade() -> None:
    uuid_type = sa.Uuid()
    op.create_table(
        "production_records",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("idempotency_key", uuid_type, nullable=False),
        sa.Column("challan_number", sa.String(80), nullable=False),
        sa.Column("production_date", sa.Date(), nullable=False),
        sa.Column("worker_name", sa.String(120), nullable=False),
        sa.Column("brick_size", sa.String(16), nullable=False),
        sa.Column("quantity_bricks", sa.Integer(), nullable=False),
        sa.Column("cage_count", sa.Integer(), nullable=False),
        sa.Column("kiln_number", sa.String(100), nullable=False),
        sa.Column("created_by", uuid_type, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("quantity_bricks >= 0", name="ck_production_quantity_non_negative"),
        sa.CheckConstraint("cage_count >= 0", name="ck_production_cage_count_non_negative"),
    )
    op.create_index("ix_production_records_idempotency_key", "production_records", ["idempotency_key"], unique=True)
    op.create_index("ix_production_records_challan_number", "production_records", ["challan_number"])
    op.create_index("ix_production_records_production_date", "production_records", ["production_date"])
    op.create_index("ix_production_records_created_by", "production_records", ["created_by"])

    op.create_table(
        "worker_payment_records",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("idempotency_key", uuid_type, nullable=False),
        sa.Column("payment_date", sa.Date(), nullable=False),
        sa.Column("worker_name", sa.String(120), nullable=False),
        sa.Column("payment_type", sa.String(24), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_info", sa.String(500), nullable=True),
        sa.Column("created_by", uuid_type, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_worker_payment_amount_positive"),
    )
    op.create_index("ix_worker_payment_records_idempotency_key", "worker_payment_records", ["idempotency_key"], unique=True)
    op.create_index("ix_worker_payment_records_payment_date", "worker_payment_records", ["payment_date"])
    op.create_index("ix_worker_payment_records_created_by", "worker_payment_records", ["created_by"])


def downgrade() -> None:
    op.drop_index("ix_worker_payment_records_created_by", table_name="worker_payment_records")
    op.drop_index("ix_worker_payment_records_payment_date", table_name="worker_payment_records")
    op.drop_index("ix_worker_payment_records_idempotency_key", table_name="worker_payment_records")
    op.drop_table("worker_payment_records")
    op.drop_index("ix_production_records_created_by", table_name="production_records")
    op.drop_index("ix_production_records_production_date", table_name="production_records")
    op.drop_index("ix_production_records_challan_number", table_name="production_records")
    op.drop_index("ix_production_records_idempotency_key", table_name="production_records")
    op.drop_table("production_records")
