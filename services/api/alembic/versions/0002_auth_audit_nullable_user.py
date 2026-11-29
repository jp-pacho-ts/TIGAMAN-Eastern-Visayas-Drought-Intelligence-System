"""Allow unauthenticated login failures to be audited."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("activity_logs", "user_id", nullable=True)


def downgrade() -> None:
    # PostgreSQL rejects the downgrade if anonymous audit rows still exist.
    op.alter_column("activity_logs", "user_id", nullable=False)
