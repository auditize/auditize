from typing import NamedTuple
from uuid import UUID

from auditize.exceptions import PermissionDenied
from auditize.roles.models import (
    GlobalPermission,
    GlobalRole,
    Permissions,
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


def _normalize_repo_roles(
    repo_roles: RepoRolesInput, excluded_roles: set[RepoRole]
) -> RepoRolesInput | None:
    roles = set(repo_roles.roles) - excluded_roles
    readable_entities = set(repo_roles.readable_entities or [])
    if RepoRole.LOG_READER in roles or not readable_entities:
        roles.discard(RepoRole.LOG_READER_PARTIAL)
    if not roles:
        return None
    return RepoRolesInput(
        repo_id=repo_roles.repo_id,
        roles=list(roles),
        readable_entities=(
            list(readable_entities) if RepoRole.LOG_READER_PARTIAL in roles else None
        ),
    )


def normalize_roles(roles: RolesInput) -> RolesInput:
    # The normalization rules are documented in the OpenAPI description of the
    # roles input fields (see _ROLES_NORMALIZATION_DESCRIPTION in roles/models.py)
    global_roles = set(roles.global_roles or [])
    if GlobalRole.ADMIN in global_roles:
        return RolesInput(global_roles=[GlobalRole.ADMIN], repo_roles=[])

    excluded_repo_roles = set()
    if GlobalRole.LOG_READER in global_roles:
        excluded_repo_roles |= {RepoRole.LOG_READER, RepoRole.LOG_READER_PARTIAL}
    if GlobalRole.LOG_WRITER in global_roles:
        excluded_repo_roles.add(RepoRole.LOG_WRITER)

    repo_roles_as_dict = {
        repo_roles.repo_id: repo_roles for repo_roles in roles.repo_roles or []
    }
    repo_roles = [
        normalized
        for repo_roles_input in repo_roles_as_dict.values()
        if (normalized := _normalize_repo_roles(repo_roles_input, excluded_repo_roles))
    ]

    return RolesInput(global_roles=list(global_roles), repo_roles=repo_roles)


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


def _build_target_roles(current: Roles, update: RolesInput) -> RolesInput:
    # Each field fully replaces the current one (no merge), a None field
    # is left unchanged; the normalization applies to the resulting roles
    current_input = _build_roles_input_from_roles(current)
    return normalize_roles(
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
    )


def update_roles(current: Roles, update: RolesInput):
    _update_roles(current, _build_target_roles(current, update))


def build_roles(input: RolesInput) -> Roles:
    roles = Roles(global_roles=[], repo_roles=[])
    _update_roles(roles, normalize_roles(input))
    return roles


def build_repo_roles_grant(
    roles: Roles, repo_id: UUID, repo_roles: list[RepoRole]
) -> RolesInput:
    """
    Build a roles update (to be applied with update_roles) granting repo_roles
    on repo_id in addition to the given roles.
    """
    current = _build_roles_input_from_roles(roles)
    for repo_roles_input in current.repo_roles:
        if repo_roles_input.repo_id == repo_id:
            repo_roles_input.roles = list(set(repo_roles_input.roles) | set(repo_roles))
            break
    else:
        current.repo_roles.append(RepoRolesInput(repo_id=repo_id, roles=repo_roles))
    # NB: global roles are left unchanged
    return RolesInput(repo_roles=current.repo_roles)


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


class _GlobalRoleGrant(NamedTuple):
    role: GlobalRole


class _RepoRoleGrant(NamedTuple):
    repo_id: UUID
    role: RepoRole
    # Only relevant to the log_reader_partial role (empty otherwise)
    readable_entities: frozenset[str]


def _flatten_roles(roles: RolesInput) -> set[_GlobalRoleGrant | _RepoRoleGrant]:
    """
    Flatten the roles into a set of role grants.
    """
    grants: set[_GlobalRoleGrant | _RepoRoleGrant] = {
        _GlobalRoleGrant(role) for role in roles.global_roles or []
    }
    for repo_roles in roles.repo_roles or []:
        for role in repo_roles.roles:
            grants.add(
                _RepoRoleGrant(
                    repo_id=repo_roles.repo_id,
                    role=role,
                    readable_entities=frozenset(
                        repo_roles.readable_entities or []
                        if role == RepoRole.LOG_READER_PARTIAL
                        else []
                    ),
                )
            )
    return grants


def _has_repo_role(grantor: RolesInput, repo_id: UUID, role: RepoRole) -> bool:
    return any(
        repo_roles.repo_id == repo_id and role in repo_roles.roles
        for repo_roles in grantor.repo_roles
    )


def _is_grantable(
    grantor: RolesInput, grant: _GlobalRoleGrant | _RepoRoleGrant
) -> bool:
    if GlobalRole.ADMIN in grantor.global_roles:
        return True

    if isinstance(grant, _GlobalRoleGrant):
        return grant.role in grantor.global_roles

    if grant.role in (RepoRole.LOG_READER, RepoRole.LOG_READER_PARTIAL):
        # NB: the log_reader_partial role does not allow to grant any log
        # reading role
        if GlobalRole.LOG_READER in grantor.global_roles:
            return True
        return _has_repo_role(grantor, grant.repo_id, RepoRole.LOG_READER)
    else:  # RepoRole.LOG_WRITER
        if GlobalRole.LOG_WRITER in grantor.global_roles:
            return True
        return _has_repo_role(grantor, grant.repo_id, RepoRole.LOG_WRITER)


def get_grantable_repo_roles(grantor_roles: Roles, repo_id: UUID) -> list[RepoRole]:
    """
    Return the roles that can be granted (or revoked) on repo_id with grantor_roles.
    """
    grantor = _build_roles_input_from_roles(grantor_roles)
    return [
        role
        for role in RepoRole
        if _is_grantable(
            grantor,
            _RepoRoleGrant(repo_id=repo_id, role=role, readable_entities=frozenset()),
        )
    ]


def _authorize_grants(
    grantor_roles: Roles, grants: set[_GlobalRoleGrant | _RepoRoleGrant]
):
    grantor = _build_roles_input_from_roles(grantor_roles)
    if not all(_is_grantable(grantor, grant) for grant in grants):
        raise PermissionDenied(("error.cannot_grant_roles",))


def authorize_roles_grant(
    grantor_roles: Roles, current: Roles | None, update: RolesInput | None
):
    """
    Raise PermissionDenied if applying update to current (the roles of the
    assignee, None on creation) grants or revokes a role that cannot be granted
    with grantor_roles.
    """
    if update is None or (update.global_roles is None and update.repo_roles is None):
        return

    if current is None:
        current = Roles(global_roles=[], repo_roles=[])
    current_grants = _flatten_roles(_build_roles_input_from_roles(current))
    target_grants = _flatten_roles(_build_target_roles(current, update))
    updated_grants = current_grants ^ target_grants
    _authorize_grants(grantor_roles, updated_grants)


def authorize_no_higher_roles(roles: Roles, target_roles: Roles | RolesInput):
    """
    Raise PermissionDenied if target_roles contains any role that cannot be
    granted with roles.
    """
    if isinstance(target_roles, Roles):
        target_roles = _build_roles_input_from_roles(target_roles)
    _authorize_grants(roles, _flatten_roles(target_roles))


_GLOBAL_ROLE_PERMISSIONS: dict[GlobalRole, set[GlobalPermission]] = {
    GlobalRole.ADMIN: set(GlobalPermission)
    - {GlobalPermission.LOG_READ_PARTIAL, GlobalPermission.LOG_WRITE_PARTIAL},
    GlobalRole.CONFIG_VIEWER: {
        GlobalPermission.REPO_READ,
        GlobalPermission.USER_READ,
        GlobalPermission.APIKEY_READ,
    },
    GlobalRole.REPO_MANAGER: {GlobalPermission.REPO_READ, GlobalPermission.REPO_WRITE},
    GlobalRole.USER_MANAGER: {GlobalPermission.USER_READ, GlobalPermission.USER_WRITE},
    GlobalRole.APIKEY_MANAGER: {
        GlobalPermission.APIKEY_READ,
        GlobalPermission.APIKEY_WRITE,
    },
    GlobalRole.LOG_READER: {GlobalPermission.LOG_READ},
    GlobalRole.LOG_WRITER: {GlobalPermission.LOG_WRITE},
}

# A repo role gives the "partial" counterpart of the global log permission
_REPO_ROLE_PERMISSIONS: dict[RepoRole, GlobalPermission] = {
    RepoRole.LOG_READER: GlobalPermission.LOG_READ_PARTIAL,
    RepoRole.LOG_READER_PARTIAL: GlobalPermission.LOG_READ_PARTIAL,
    RepoRole.LOG_WRITER: GlobalPermission.LOG_WRITE_PARTIAL,
}


def build_permissions(roles: Roles) -> Permissions:
    # NB: the roles are expected to be normalized (see normalize_roles), a global
    # log role and its repo counterparts therefore never coexist (log:read and
    # log:read_partial for instance)
    permissions: set[GlobalPermission] = set()
    for assignment in roles.global_roles:
        permissions |= _GLOBAL_ROLE_PERMISSIONS[assignment.role]
    for assignment in roles.repo_roles:
        permissions.add(_REPO_ROLE_PERMISSIONS[assignment.role])
    return Permissions(global_permissions=list(permissions))
