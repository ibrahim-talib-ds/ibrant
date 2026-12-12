"""Add missing marketplace product instructions and license fields."""

from alembic import op
import sqlalchemy as sa

revision = "20261212_marketplace_product_details"
down_revision = "20261212_merge_migration_heads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "marketplace_products",
        sa.Column("instructions", sa.Text(), nullable=True),
    )
    op.add_column(
        "marketplace_products",
        sa.Column("license", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("marketplace_products", "license")
    op.drop_column("marketplace_products", "instructions")
