"""Add the course cover image URL used by the course model."""
from alembic import op
import sqlalchemy as sa

revision = "20261212_course_cover_image_url"
down_revision = "20261125_notification_receipts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("courses", sa.Column("cover_image_url", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("courses", "cover_image_url")
