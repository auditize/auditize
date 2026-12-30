from typing import Callable
from uuid import UUID

from auditize.roles.models import GlobalRole, RepoRole
from auditize.roles.sql_models import Roles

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

PermissionAssertion = Callable[[Roles], bool]

# NB: the roles are expected to be normalized (see roles.service.normalize_roles):
# the admin role removes all other roles and must therefore be explicitly
# taken into account by every assertion


def _has_global_role(roles: Roles, *expected: GlobalRole) -> bool:
    return any(assignment.role in expected for assignment in roles.global_roles)


def _has_repo_role(roles: Roles, repo_id: UUID | None, *expected: RepoRole) -> bool:
    # NB: a repo_id of None means any repository
    return any(
        assignment.role in expected
        and (repo_id is None or assignment.repo_id == repo_id)
        for assignment in roles.repo_roles
    )


def _global_role_assertion(*expected: GlobalRole) -> PermissionAssertion:
    def func(roles: Roles) -> bool:
        return _has_global_role(roles, GlobalRole.ADMIN, *expected)

    return func


def can_read_logs_from_all_repos() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.LOG_READER)


def can_read_logs_from_repo(
    repo_id: UUID, *, on_all_entities=False
) -> PermissionAssertion:
    repo_roles = (
        (RepoRole.LOG_READER,)
        if on_all_entities
        else (RepoRole.LOG_READER, RepoRole.LOG_READER_PARTIAL)
    )

    def func(roles: Roles) -> bool:
        if can_read_logs_from_all_repos()(roles):
            return True
        return _has_repo_role(roles, repo_id, *repo_roles)

    return func


def can_read_logs_from_any_repo() -> PermissionAssertion:
    def func(roles: Roles) -> bool:
        if can_read_logs_from_all_repos()(roles):
            return True
        return _has_repo_role(
            roles, None, RepoRole.LOG_READER, RepoRole.LOG_READER_PARTIAL
        )

    return func


def can_write_logs_to_all_repos() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.LOG_WRITER)


def can_write_logs_to_repo(repo_id: UUID) -> PermissionAssertion:
    def func(roles: Roles) -> bool:
        if can_write_logs_to_all_repos()(roles):
            return True
        return _has_repo_role(roles, repo_id, RepoRole.LOG_WRITER)

    return func


def can_read_repo() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.CONFIG_VIEWER, GlobalRole.REPO_MANAGER)


def can_write_repo() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.REPO_MANAGER)


def can_read_user() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.CONFIG_VIEWER, GlobalRole.USER_MANAGER)


def can_write_user() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.USER_MANAGER)


def can_read_apikey() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.CONFIG_VIEWER, GlobalRole.APIKEY_MANAGER)


def can_write_apikey() -> PermissionAssertion:
    return _global_role_assertion(GlobalRole.APIKEY_MANAGER)


def permissions_and(*assertions: PermissionAssertion) -> PermissionAssertion:
    def func(roles: Roles) -> bool:
        return all(assertion(roles) for assertion in assertions)

    return func


def permissions_or(*assertions: PermissionAssertion) -> PermissionAssertion:
    def func(roles: Roles) -> bool:
        return any(assertion(roles) for assertion in assertions)

    return func
