"""Add review state and immutable admin audit history."""

import sqlalchemy as sa
from alembic import op

revision = "0006_admin_review_audit"
down_revision = "0005_spreadsheet_outbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("sale_records", "production_records", "worker_payment_records"):
        op.add_column(table, sa.Column("review_status", sa.String(16), nullable=False, server_default="pending"))
        op.add_column(table, sa.Column("review_note", sa.String(1000), nullable=True))
        op.add_column(table, sa.Column("reviewed_by", sa.Uuid(), nullable=True))
        op.add_column(table, sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
        op.create_foreign_key(
            f"fk_{table}_reviewed_by_users", table, "users", ["reviewed_by"], ["id"], ondelete="RESTRICT"
        )
        op.create_check_constraint(
            f"ck_{table}_review_status", table, "review_status IN ('pending', 'approved', 'rejected')"
        )

    op.create_table(
        "admin_audit_logs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("actor_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("submission_type", sa.String(32), nullable=False),
        sa.Column("submission_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("reason", sa.String(1000), nullable=False),
        sa.Column("before_state", sa.JSON(), nullable=False),
        sa.Column("after_state", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_admin_audit_logs_actor_id", "admin_audit_logs", ["actor_id"])
    op.create_index("ix_admin_audit_logs_submission_type", "admin_audit_logs", ["submission_type"])
    op.create_index("ix_admin_audit_logs_submission_id", "admin_audit_logs", ["submission_id"])


def downgrade() -> None:
    op.drop_index("ix_admin_audit_logs_submission_id", table_name="admin_audit_logs")
    op.drop_index("ix_admin_audit_logs_submission_type", table_name="admin_audit_logs")
    op.drop_index("ix_admin_audit_logs_actor_id", table_name="admin_audit_logs")
    op.drop_table("admin_audit_logs")
    for table in ("worker_payment_records", "production_records", "sale_records"):
        op.drop_constraint(f"ck_{table}_review_status", table, type_="check")
        op.drop_constraint(f"fk_{table}_reviewed_by_users", table, type_="foreignkey")
        op.drop_column(table, "reviewed_at")
        op.drop_column(table, "reviewed_by")
        op.drop_column(table, "review_note")
        op.drop_column(table, "review_status")
