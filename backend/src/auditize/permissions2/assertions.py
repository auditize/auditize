from typing import Callable
from uuid import UUID

from auditize.permissions2.models import (
    GlobalPermission,
    Permissions,
    RepoPermission,
    RepoPermissions,
)

__all__ = (
    "PermissionAssertion",
    "can_read_logs_from_repo",
    "can_read_logs_from_all_repos",
    "can_read_logs_from_any_repo",
    "can_write_logs_to_repo",
    "can_write_logs_to_all_repos",
    "can_read_repo",
    "can_write_repo",
    "can_read_user",
    "can_write_user",
    "can_read_apikey",
    "can_write_apikey",
    "permissions_and",
    "permissions_or",
)

PermissionAssertion = Callable[[Permissions], bool]

_REPO_LOG_READ_PERMISSIONS = (RepoPermission.LOG_READ, RepoPermission.LOG_READ_PARTIAL)


def _get_repo_permissions(perms: Permissions, repo_id: UUID) -> RepoPermissions | None:
    return next(
        (
            repo_perms
            for repo_perms in perms.repo_permissions
            if repo_perms.repo_id == repo_id
        ),
        None,
    )


def _has_global_permission(permission: GlobalPermission) -> PermissionAssertion:
    def func(perms: Permissions) -> bool:
        return permission in perms.global_permissions

    return func


def can_read_logs_from_all_repos() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.LOG_READ)


def can_read_logs_from_repo(
    repo_id: UUID, *, on_all_entities=False
) -> PermissionAssertion:
    def func(perms: Permissions) -> bool:
        if GlobalPermission.LOG_READ in perms.global_permissions:
            return True

        repo_perms = _get_repo_permissions(perms, repo_id)
        if not repo_perms:
            return False

        if on_all_entities:
            return RepoPermission.LOG_READ in repo_perms.permissions
        else:
            return any(
                perm in repo_perms.permissions for perm in _REPO_LOG_READ_PERMISSIONS
            )

    return func


def can_read_logs_from_any_repo() -> PermissionAssertion:
    def func(perms: Permissions) -> bool:
        if GlobalPermission.LOG_READ in perms.global_permissions:
            return True

        return any(
            perm in repo_perms.permissions
            for repo_perms in perms.repo_permissions
            for perm in _REPO_LOG_READ_PERMISSIONS
        )

    return func


def can_write_logs_to_all_repos() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.LOG_WRITE)


def can_write_logs_to_repo(repo_id: UUID) -> PermissionAssertion:
    def func(perms: Permissions) -> bool:
        if GlobalPermission.LOG_WRITE in perms.global_permissions:
            return True

        repo_perms = _get_repo_permissions(perms, repo_id)
        return bool(repo_perms and RepoPermission.LOG_WRITE in repo_perms.permissions)

    return func


def can_read_repo() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.REPO_READ)


def can_write_repo() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.REPO_WRITE)


def can_read_user() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.USER_READ)


def can_write_user() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.USER_WRITE)


def can_read_apikey() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.APIKEY_READ)


def can_write_apikey() -> PermissionAssertion:
    return _has_global_permission(GlobalPermission.APIKEY_WRITE)


def permissions_and(*assertions: PermissionAssertion) -> PermissionAssertion:
    def func(perms: Permissions) -> bool:
        return all(assertion(perms) for assertion in assertions)

    return func


def permissions_or(*assertions: PermissionAssertion) -> PermissionAssertion:
    def func(perms: Permissions) -> bool:
        return any(assertion(perms) for assertion in assertions)

    return func
