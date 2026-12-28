"""Remove legacy permissions

Revision ID: c7d2e85b1f36
Revises: 9349ce4a3025
Create Date: 2026-12-28 10:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7d2e85b1f36"
down_revision: Union[str, None] = "9349ce4a3025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for table in ("user", "apikey"):
        op.drop_constraint(
            op.f(f"fk_{table}_permissions_id"), table, type_="foreignkey"
        )
        op.drop_column(table, "permissions_id")
    op.drop_table("permissions_readable_log_entity")
    op.drop_table("permissions_repo_log")
    op.drop_table("permissions")


def _add_permissions_id_column(table: str) -> None:
    # The column is first added as nullable so that a permissions row can be
    # created for each existing row
    op.add_column(table, sa.Column("permissions_id", sa.Integer(), nullable=True))
    conn = op.get_bind()
    # The former permissions are lost, only superadmin can be restored (from the
    # admin role)
    rows = conn.execute(
        sa.text(f"""
            SELECT principal.id, EXISTS (
                SELECT 1 FROM roles_global
                WHERE roles_global.roles_id = principal.roles_id
                AND roles_global.role = 'ADMIN'
            ) AS is_superadmin
            FROM "{table}" AS principal
        """)
    ).all()
    for row in rows:
        permissions_id = conn.execute(
            sa.text("""
                INSERT INTO permissions (
                    is_superadmin,
                    repos_read, repos_write,
                    users_read, users_write,
                    apikeys_read, apikeys_write,
                    logs_read, logs_write
                )
                VALUES (
                    :is_superadmin,
                    false, false, false, false, false, false, false, false
                )
                RETURNING id
            """),
            {"is_superadmin": row.is_superadmin},
        ).scalar_one()
        conn.execute(
            sa.text(
                f'UPDATE "{table}" SET permissions_id = :permissions_id WHERE id = :id'
            ),
            {"permissions_id": permissions_id, "id": row.id},
        )
    op.alter_column(table, "permissions_id", nullable=False)
    op.create_foreign_key(
        op.f(f"fk_{table}_permissions_id"),
        table,
        "permissions",
        ["permissions_id"],
        ["id"],
    )


def downgrade() -> None:
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("is_superadmin", sa.Boolean(), nullable=False),
        sa.Column("repos_read", sa.Boolean(), nullable=False),
        sa.Column("repos_write", sa.Boolean(), nullable=False),
        sa.Column("users_read", sa.Boolean(), nullable=False),
        sa.Column("users_write", sa.Boolean(), nullable=False),
        sa.Column("apikeys_read", sa.Boolean(), nullable=False),
        sa.Column("apikeys_write", sa.Boolean(), nullable=False),
        sa.Column("logs_read", sa.Boolean(), nullable=False),
        sa.Column("logs_write", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permissions")),
    )
    op.create_table(
        "permissions_repo_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Uuid(), nullable=False),
        sa.Column("read", sa.Boolean(), nullable=False),
        sa.Column("write", sa.Boolean(), nullable=False),
        sa.Column("permissions_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["permissions_id"],
            ["permissions.id"],
            name=op.f("fk_permissions_repo_log_permissions_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["repo_id"],
            ["repo.id"],
            name=op.f("fk_permissions_repo_log_repo_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permissions_repo_log")),
    )
    op.create_table(
        "permissions_readable_log_entity",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ref", sa.String(), nullable=False),
        sa.Column("repo_log_permissions_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["repo_log_permissions_id"],
            ["permissions_repo_log.id"],
            name=op.f("fk_permissions_readable_log_entity_repo_log_permissions_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permissions_readable_log_entity")),
    )
    _add_permissions_id_column("user")
    _add_permissions_id_column("apikey")
