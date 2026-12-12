"""Merge the course media and platform feature migration branches."""

from typing import Sequence, Union

revision: str = "20261212_merge_migration_heads"
down_revision: Union[str, Sequence[str], None] = (
    "20261212_course_cover_image_url",
    "20261130_course_ai_jobs",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
