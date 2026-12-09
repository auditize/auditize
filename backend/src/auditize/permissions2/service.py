from collections import defaultdict
from uuid import UUID

from auditize.permissions2.models import (
    GlobalPermission,
    Permissions,
    RepoPermission,
    RepoPermissions,
)
from auditize.roles.models import GlobalRole, RepoRole
from auditize.roles.sql_models import Roles

_GLOBAL_ROLE_PERMISSIONS: dict[GlobalRole, set[GlobalPermission]] = {
    GlobalRole.ADMIN: set(GlobalPermission),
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

_REPO_ROLE_PERMISSIONS: dict[RepoRole, set[RepoPermission]] = {
    RepoRole.LOG_READER: {RepoPermission.LOG_READ},
    RepoRole.LOG_READER_PARTIAL: {RepoPermission.LOG_READ_PARTIAL},
    RepoRole.LOG_WRITER: {RepoPermission.LOG_WRITE},
}


def build_permissions(roles: Roles) -> Permissions:
    # NB: the roles are expected to be normalized (see roles.service.normalize_roles),
    # the permissions are therefore a plain translation of the roles
    global_permissions: set[GlobalPermission] = set()
    for assignment in roles.global_roles:
        global_permissions |= _GLOBAL_ROLE_PERMISSIONS[assignment.role]

    repo_permissions: defaultdict[UUID, set[RepoPermission]] = defaultdict(set)
    repo_readable_entities: dict[UUID, list[str]] = {}
    for assignment in roles.repo_roles:
        repo_permissions[assignment.repo_id] |= _REPO_ROLE_PERMISSIONS[assignment.role]
        if assignment.role == RepoRole.LOG_READER_PARTIAL:
            repo_readable_entities[assignment.repo_id] = [
                entity.ref for entity in assignment.readable_entities
            ]

    return Permissions(
        global_permissions=list(global_permissions),
        repo_permissions=[
            RepoPermissions(
                repo_id=repo_id,
                permissions=list(permissions),
                readable_entities=repo_readable_entities.get(repo_id),
            )
            for repo_id, permissions in repo_permissions.items()
        ],
    )
