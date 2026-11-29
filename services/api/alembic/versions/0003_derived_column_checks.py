"""Check that stored derived columns match their source values."""

from alembic import op

from app.db.models import DERIVED_CHECKS

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table, checks in DERIVED_CHECKS.items():
        for name, sql in checks.items():
            op.create_check_constraint(name, table, sql)


def downgrade() -> None:
    for table, checks in DERIVED_CHECKS.items():
        for name in checks:
            op.drop_constraint(name, table, type_="check")
