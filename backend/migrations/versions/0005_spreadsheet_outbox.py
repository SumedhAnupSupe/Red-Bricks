"""Add durable spreadsheet synchronization outbox."""

from alembic import op
import sqlalchemy as sa

revision = "0005_spreadsheet_outbox"
down_revision = "0004_employee_records"
branch_labels = None
depends_on = None


def upgrade() -> None:
    uuid_type = sa.Uuid()
    op.create_table(
        "spreadsheet_outbox",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("submission_type", sa.String(32), nullable=False),
        sa.Column("submission_id", uuid_type, nullable=False),
        sa.Column("idempotency_key", uuid_type, nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(1000), nullable=True),
        sa.Column("spreadsheet_row", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("submission_type", "submission_id", name="uq_outbox_submission"),
        sa.CheckConstraint("attempt_count >= 0", name="ck_outbox_attempt_count_non_negative"),
    )
    op.create_index("ix_spreadsheet_outbox_idempotency_key", "spreadsheet_outbox", ["idempotency_key"], unique=True)
    op.create_index("ix_spreadsheet_outbox_status", "spreadsheet_outbox", ["status", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_spreadsheet_outbox_status", table_name="spreadsheet_outbox")
    op.drop_index("ix_spreadsheet_outbox_idempotency_key", table_name="spreadsheet_outbox")
    op.drop_table("spreadsheet_outbox")
