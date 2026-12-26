"""Officer issue decisions and opt-in, label-only research."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "complaints",
        sa.Column("research_consent", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "issue_reviews",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("complaint_id", sa.String(36), sa.ForeignKey("complaints.id"), nullable=False),
        sa.Column("reviewer_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("outcomes", sa.Text(), nullable=False),
        sa.Column("rationale", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("complaint_id", "revision"),
    )


def downgrade():
    op.drop_table("issue_reviews")
    op.drop_column("complaints", "research_consent")
