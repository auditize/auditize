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

    def get_repo_readable_entities(self, repo_id: UUID) -> set[str] | None:
        """
        Return the log entities readable on the given repository:
        - None if all entities are readable (no restriction),
        - an empty set if no entity is readable,
        - the set of readable entity refs otherwise.
        """
        # NB: the roles are expected to be normalized (see roles.service.normalize_roles)
        if any(
            assignment.role in (GlobalRole.ADMIN, GlobalRole.LOG_READER)
            for assignment in self.global_roles
        ):
            return None
        readable_entities = set()
        for assignment in self.repo_roles:
            if assignment.repo_id != repo_id:
                continue
            if assignment.role == RepoRole.LOG_READER:
                return None
            if assignment.role == RepoRole.LOG_READER_PARTIAL:
                readable_entities = {
                    entity.ref for entity in assignment.readable_entities
                }
        return readable_entities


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
