"""Track consecutive account login failures across API processes."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users", sa.Column("login_failures", sa.Integer(), nullable=False, server_default="0")
    )
    op.add_column("users", sa.Column("failed_at", sa.DateTime(timezone=True)))


def downgrade():
    op.drop_column("users", "failed_at")
    op.drop_column("users", "login_failures")
