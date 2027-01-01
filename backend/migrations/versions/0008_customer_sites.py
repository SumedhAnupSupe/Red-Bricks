"""Add customer sites, site rate history and immutable sale site names.

Legacy customer rates and sales are preserved without inventing a site assignment.
"""
import sqlalchemy as sa
from alembic import op

revision = "0008_customer_sites"
down_revision = "0007_photo_assets"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("customer_sites",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("customer_id", sa.Uuid(), sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("customer_id", "name", name="uq_customer_site_name"))
    op.create_index("ix_customer_sites_customer_id", "customer_sites", ["customer_id"])
    op.create_table("site_rates",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("site_id", sa.Uuid(), sa.ForeignKey("customer_sites.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("brick_size", sa.Enum("4_inch", "6_inch", name="site_brick_size", native_enum=False, length=16), nullable=False),
        sa.Column("rate_per_1000", sa.Numeric(12, 2), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("site_id", "brick_size", "effective_from", name="uq_site_rate_effective_date"),
        sa.CheckConstraint("rate_per_1000 >= 0", name="ck_site_rate_non_negative"))
    op.create_index("ix_site_rates_site_id", "site_rates", ["site_id"])
    with op.batch_alter_table("sale_records") as batch:
        batch.add_column(sa.Column("site_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("site_name_snapshot", sa.String(160), nullable=True))
        batch.create_foreign_key("fk_sale_records_site_id", "customer_sites", ["site_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_sale_records_site_id", ["site_id"])


def downgrade():
    with op.batch_alter_table("sale_records") as batch:
        batch.drop_index("ix_sale_records_site_id")
        batch.drop_constraint("fk_sale_records_site_id", type_="foreignkey")
        batch.drop_column("site_name_snapshot")
        batch.drop_column("site_id")
    op.drop_table("site_rates")
    op.drop_table("customer_sites")
