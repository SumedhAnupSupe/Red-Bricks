"""Add Drive photo metadata and submission references."""

from alembic import op
import sqlalchemy as sa

revision = "0007_photo_assets"
down_revision = "0006_admin_review_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "photo_assets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("idempotency_key", sa.Uuid(), nullable=False),
        sa.Column("submission_type", sa.String(16), nullable=False),
        sa.Column("drive_file_id", sa.String(200), nullable=False),
        sa.Column("mime_type", sa.String(80), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("drive_file_id", name="uq_photo_assets_drive_file_id"),
        sa.CheckConstraint("file_size > 0 AND file_size <= 3000000", name="ck_photo_asset_size"),
    )
    op.create_index("ix_photo_assets_idempotency_key", "photo_assets", ["idempotency_key"], unique=True)
    op.create_index("ix_photo_assets_created_by", "photo_assets", ["created_by"])

    for table in ("sale_records", "production_records"):
        op.add_column(table, sa.Column("photo_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(
            f"fk_{table}_photo_id_photo_assets", table, "photo_assets", ["photo_id"], ["id"], ondelete="RESTRICT"
        )
        op.create_index(f"ix_{table}_photo_id", table, ["photo_id"])


def downgrade() -> None:
    for table in ("production_records", "sale_records"):
        op.drop_index(f"ix_{table}_photo_id", table_name=table)
        op.drop_constraint(f"fk_{table}_photo_id_photo_assets", table, type_="foreignkey")
        op.drop_column(table, "photo_id")
    op.drop_index("ix_photo_assets_created_by", table_name="photo_assets")
    op.drop_index("ix_photo_assets_idempotency_key", table_name="photo_assets")
    op.drop_table("photo_assets")
