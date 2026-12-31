"""Appeal records and initial category catalog. Preserve existing settings."""

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "appeals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "complaint_id",
            sa.String(36),
            sa.ForeignKey("complaints.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("filed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("outcome", sa.String(16), nullable=False),
        sa.Column("decision", sa.Text()),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("decided_by", sa.String(36), sa.ForeignKey("users.id")),
    )
    op.create_index("ix_appeals_queue", "appeals", ["outcome", "filed_at"])
    db = op.get_bind()
    catalog = sa.Table("categories", sa.MetaData(), autoload_with=db)
    existing = set(db.scalars(sa.select(catalog.c.code)))
    for i, (code, label, hours, description) in enumerate(
        [
            ("road_damage", "Road damage", 168, "Potholes, cracks and broken road edges"),
            ("garbage", "Garbage", 48, "Dumped waste and overflowing bins"),
            ("waterlogging", "Waterlogging", 24, "Standing water on public roads"),
            ("open_drain", "Manhole or open drain", 24, "Missing covers or exposed openings"),
            ("street_light", "Street lighting", 72, "Broken or unlit street lights"),
            ("water_supply", "Water supply", 48, "Leaks, low pressure or interrupted supply"),
            ("drainage", "Drainage", 48, "Blocked drains and sewage overflow"),
            ("damaged_property", "Public property", 72, "Damaged public facilities or equipment"),
        ]
    ):
        if code not in existing:
            db.execute(
                catalog.insert().values(
                    id=str(uuid.uuid4()),
                    code=code,
                    label=label,
                    description=description,
                    target_hours=hours,
                    fix_hours=hours,
                    sort_order=i,
                    created_at=datetime.now(timezone.utc),
                    photo_rule="recommended",
                )
            )


def downgrade():
    # Catalog rows can already be referenced by submitted complaints.
    op.drop_table("appeals")
