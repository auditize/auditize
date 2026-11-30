from typing import TYPE_CHECKING
from uuid import UUID

from auditize.exceptions import PermissionDenied
from auditize.roles.models import (
    GlobalRole,
    RepoRole,
    RepoRolesInput,
    RepoRolesOutput,
    RolesInput,
    RolesOutput,
)
from auditize.roles.sql_models import (
    GlobalRoleAssignment,
    RepoRoleAssignment,
    RepoRoleAssignmentReadableEntity,
    Roles,
)

if TYPE_CHECKING:  # pragma: no cover
    from auditize.auth.authorizer import Authenticated


def _build_repo_roles(
    repo_id: UUID, roles: list[RepoRole], readable_entities: list[str] | None
) -> RepoRolesInput:
    return RepoRolesInput(
        repo_id=repo_id,
        roles=roles,
        readable_entities=(
            readable_entities if RepoRole.LOG_READER_PARTIAL in roles else None
        ),
    )


def _build_roles_input_from_roles(roles: Roles) -> RolesInput:
    # Group the repo role assignments by repository
    repo_roles: dict[UUID, list[RepoRole]] = {}
    repo_readable_entities: dict[UUID, list[str]] = {}
    for assignment in roles.repo_roles:
        repo_roles.setdefault(assignment.repo_id, []).append(assignment.role)
        if assignment.role == RepoRole.LOG_READER_PARTIAL:
            repo_readable_entities[assignment.repo_id] = [
                entity.ref for entity in assignment.readable_entities
            ]

    return RolesInput(
        global_roles=[assignment.role for assignment in roles.global_roles],
        repo_roles=[
            RepoRolesInput(
                repo_id=repo_id,
                roles=roles,
                readable_entities=repo_readable_entities.get(repo_id),
            )
            for repo_id, roles in repo_roles.items()
        ],
    )


def normalize_roles(roles: RolesInput) -> RolesInput:
    # What kind of normalization do we do:
    # - global admin removes all other roles (global and repo roles)
    # - global log_reader removes log_reader and log_reader_partial repo roles
    # - global log_writer removes log_writer repo roles
    # - (as a consequence, global log_reader + log_writer remove all repo roles)
    # - repo roles ending up empty are removed
    global_roles = list(roles.global_roles or [])
    if GlobalRole.ADMIN in global_roles:
        return RolesInput(global_roles=[GlobalRole.ADMIN], repo_roles=[])

    excluded_repo_roles = set()
    if GlobalRole.LOG_READER in global_roles:
        excluded_repo_roles |= {RepoRole.LOG_READER, RepoRole.LOG_READER_PARTIAL}
    if GlobalRole.LOG_WRITER in global_roles:
        excluded_repo_roles.add(RepoRole.LOG_WRITER)

    repo_roles = []
    for repo_roles_input in roles.repo_roles or []:
        kept_roles = [
            role for role in repo_roles_input.roles if role not in excluded_repo_roles
        ]
        if kept_roles:
            repo_roles.append(
                _build_repo_roles(
                    repo_roles_input.repo_id,
                    kept_roles,
                    repo_roles_input.readable_entities,
                )
            )

    return RolesInput(global_roles=global_roles, repo_roles=repo_roles)


def _update_repo_readable_entities(assignment: RepoRoleAssignment, refs: list[str]):
    for entity in list(assignment.readable_entities):
        if entity.ref not in refs:
            assignment.readable_entities.remove(entity)
    current_refs = {entity.ref for entity in assignment.readable_entities}
    for ref in refs:
        if ref not in current_refs:
            assignment.readable_entities.append(
                RepoRoleAssignmentReadableEntity(ref=ref)
            )


def _update_roles(current: Roles, target: RolesInput):
    # NB: we update the existing assignments instead of replacing them, otherwise
    # SQLAlchemy would insert the new rows before deleting the old ones and
    # unique constraints would be violated when an assignment is kept

    # Global roles
    for assignment in list(current.global_roles):
        if assignment.role not in target.global_roles:
            current.global_roles.remove(assignment)
    current_global_roles = {assignment.role for assignment in current.global_roles}
    for role in target.global_roles:
        if role not in current_global_roles:
            current.global_roles.append(GlobalRoleAssignment(role=role))

    # Repo roles
    target_repo_roles = {
        (repo_roles.repo_id, role): repo_roles
        for repo_roles in target.repo_roles
        for role in repo_roles.roles
    }
    for assignment in list(current.repo_roles):
        if (assignment.repo_id, assignment.role) not in target_repo_roles:
            current.repo_roles.remove(assignment)
    current_repo_roles = {
        (assignment.repo_id, assignment.role): assignment
        for assignment in current.repo_roles
    }
    for (repo_id, role), repo_roles in target_repo_roles.items():
        assignment = current_repo_roles.get((repo_id, role))
        if not assignment:
            assignment = RepoRoleAssignment(repo_id=repo_id, role=role)
            current.repo_roles.append(assignment)
        if role == RepoRole.LOG_READER_PARTIAL:
            _update_repo_readable_entities(assignment, repo_roles.readable_entities)


def update_roles(current: Roles, update: RolesInput):
    # Each field fully replaces the current one (no merge), a None field
    # is left unchanged; the normalization applies to the resulting roles
    current_input = _build_roles_input_from_roles(current)
    _update_roles(
        current,
        normalize_roles(
            RolesInput(
                global_roles=(
                    update.global_roles
                    if update.global_roles is not None
                    else current_input.global_roles
                ),
                repo_roles=(
                    update.repo_roles
                    if update.repo_roles is not None
                    else current_input.repo_roles
                ),
            )
        ),
    )


def build_roles(input: RolesInput) -> Roles:
    roles = Roles(global_roles=[], repo_roles=[])
    _update_roles(roles, normalize_roles(input))
    return roles


def build_roles_output(roles: Roles) -> RolesOutput:
    roles_input = _build_roles_input_from_roles(roles)
    return RolesOutput(
        global_roles=roles_input.global_roles,
        repo_roles=[
            RepoRolesOutput(
                repo_id=repo_roles.repo_id,
                roles=repo_roles.roles,
                readable_entities=repo_roles.readable_entities,
            )
            for repo_roles in roles_input.repo_roles
        ],
    )


def authorize_roles_grant(authorized: "Authenticated", input: RolesInput | None):
    # NB: until the authorization relies on roles, only global admins and
    # superadmins (by permissions) can grant roles
    if input is None or (input.global_roles is None and input.repo_roles is None):
        return

    grantor = authorized.user or authorized.apikey
    if not (
        grantor
        and (
            grantor.has_global_role(GlobalRole.ADMIN)
            or grantor.permissions.is_superadmin
        )
    ):
        raise PermissionDenied(("error.cannot_grant_roles",))
