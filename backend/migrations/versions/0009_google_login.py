"""Add optional unique Google identity to existing employee accounts."""
import sqlalchemy as sa
from alembic import op

revision = "0009_google_login"
down_revision = "0008_customer_sites"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("google_subject", sa.String(255), nullable=True))
        batch.create_unique_constraint("uq_users_google_subject", ["google_subject"])


def downgrade():
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("uq_users_google_subject", type_="unique")
        batch.drop_column("google_subject")
