from uuid import UUID

from sqlalchemy import Enum as SqlEnum
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import (
    Mapped,
    declared_attr,
    mapped_column,
    relationship,
)

from auditize.database.sql.models import SqlModel
from auditize.roles.models import GlobalRole, RepoRole


class GlobalRoleAssignment(SqlModel):
    __tablename__ = "roles_global"
    __table_args__ = (UniqueConstraint("roles_id", "role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    roles_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))
    role: Mapped[GlobalRole] = mapped_column(SqlEnum(GlobalRole, native_enum=False))


class RepoRoleAssignmentReadableEntity(SqlModel):
    __tablename__ = "roles_repo_readable_entity"
    __table_args__ = (UniqueConstraint("repo_role_id", "ref"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    repo_role_id: Mapped[int] = mapped_column(
        ForeignKey("roles_repo.id", ondelete="CASCADE")
    )
    # NB: since a log entity can appear and disappear depending on log expiration,
    # we don't want to make a foreign key to the log entity table
    ref: Mapped[str] = mapped_column()


class RepoRoleAssignment(SqlModel):
    __tablename__ = "roles_repo"
    __table_args__ = (UniqueConstraint("roles_id", "repo_id", "role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    roles_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))
    repo_id: Mapped[UUID] = mapped_column(
        ForeignKey("repo.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[RepoRole] = mapped_column(SqlEnum(RepoRole, native_enum=False))
    # Only relevant for the RepoRole.LOG_READER_PARTIAL role
    readable_entities: Mapped[list[RepoRoleAssignmentReadableEntity]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )


class Roles(SqlModel):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    global_roles: Mapped[list[GlobalRoleAssignment]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )
    repo_roles: Mapped[list[RepoRoleAssignment]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )


class HasRoles:
    @declared_attr
    def roles_id(self) -> Mapped[int]:
        # NB: a roles container belongs to a single user / API key
        return mapped_column(ForeignKey("roles.id"), unique=True)

    @declared_attr
    def roles(self) -> Mapped[Roles]:
        return relationship("Roles", lazy="selectin")

    def has_global_role(self, role: GlobalRole) -> bool:
        return any(assignment.role == role for assignment in self.roles.global_roles)
