"""Migrate superadmin to admin role

Revision ID: 9349ce4a3025
Revises: 4031f3acaad4
Create Date: 2026-11-26 22:15:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9349ce4a3025"
down_revision: Union[str, None] = "4031f3acaad4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Only the superadmin permission is migrated, other permissions must be
    # reassigned manually as roles
    for table in ("user", "apikey"):
        op.execute(f"""
            INSERT INTO roles_global (roles_id, role)
            SELECT principal.roles_id, 'ADMIN'
            FROM "{table}" AS principal
            JOIN permissions ON permissions.id = principal.permissions_id
            WHERE permissions.is_superadmin
        """)


def downgrade() -> None:
    # Roles cannot be assigned before this revision, so every admin role comes
    # from the upgrade
    op.execute("DELETE FROM roles_global WHERE role = 'ADMIN'")
