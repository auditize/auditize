"""Add user and apikey roles

Revision ID: 4031f3acaad4
Revises: 51496d22ec2a
Create Date: 2026-11-24 19:46:50.326412

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4031f3acaad4"
down_revision: Union[str, None] = "51496d22ec2a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_roles_id_column(table: str) -> None:
    # The column is first added as nullable so that a (empty) roles container
    # can be created for each existing row
    op.add_column(table, sa.Column("roles_id", sa.Integer(), nullable=True))
    conn = op.get_bind()
    row_ids = conn.execute(sa.text(f'SELECT id FROM "{table}"')).scalars().all()
    for row_id in row_ids:
        roles_id = conn.execute(
            sa.text("INSERT INTO roles DEFAULT VALUES RETURNING id")
        ).scalar_one()
        conn.execute(
            sa.text(f'UPDATE "{table}" SET roles_id = :roles_id WHERE id = :id'),
            {"roles_id": roles_id, "id": row_id},
        )
    op.alter_column(table, "roles_id", nullable=False)
    op.create_unique_constraint(op.f(f"uq_{table}_roles_id"), table, ["roles_id"])
    op.create_foreign_key(
        op.f(f"fk_{table}_roles_id"), table, "roles", ["roles_id"], ["id"]
    )


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
    )
    op.create_table(
        "roles_global",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("roles_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["roles_id"],
            ["roles.id"],
            name=op.f("fk_roles_global_roles_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles_global")),
        sa.UniqueConstraint("roles_id", "role", name=op.f("uq_roles_global_roles_id")),
    )
    op.create_table(
        "roles_repo",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("roles_id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["repo_id"],
            ["repo.id"],
            name=op.f("fk_roles_repo_repo_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["roles_id"],
            ["roles.id"],
            name=op.f("fk_roles_repo_roles_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles_repo")),
        sa.UniqueConstraint(
            "roles_id", "repo_id", "role", name=op.f("uq_roles_repo_roles_id")
        ),
    )
    op.create_index(
        op.f("ix_roles_repo_repo_id"), "roles_repo", ["repo_id"], unique=False
    )
    op.create_table(
        "roles_repo_readable_entity",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_role_id", sa.Integer(), nullable=False),
        sa.Column("ref", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["repo_role_id"],
            ["roles_repo.id"],
            name=op.f("fk_roles_repo_readable_entity_repo_role_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles_repo_readable_entity")),
        sa.UniqueConstraint(
            "repo_role_id",
            "ref",
            name=op.f("uq_roles_repo_readable_entity_repo_role_id"),
        ),
    )
    _add_roles_id_column("user")
    _add_roles_id_column("apikey")


def downgrade() -> None:
    op.drop_constraint(op.f("fk_user_roles_id"), "user", type_="foreignkey")
    op.drop_column("user", "roles_id")
    op.drop_constraint(op.f("fk_apikey_roles_id"), "apikey", type_="foreignkey")
    op.drop_column("apikey", "roles_id")
    op.drop_table("roles_repo_readable_entity")
    op.drop_index(op.f("ix_roles_repo_repo_id"), table_name="roles_repo")
    op.drop_table("roles_repo")
    op.drop_table("roles_global")
    op.drop_table("roles")
