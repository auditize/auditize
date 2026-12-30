from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from auditize.api.models.common import IdField
from auditize.api.models.page_pagination import PagePaginatedResponse
from auditize.repo.sql_models import Repo


class GlobalRole(StrEnum):
    ADMIN = "admin"
    CONFIG_VIEWER = "config_viewer"
    REPO_MANAGER = "repo_manager"
    USER_MANAGER = "user_manager"
    APIKEY_MANAGER = "apikey_manager"
    LOG_READER = "log_reader"
    LOG_WRITER = "log_writer"


class RepoRole(StrEnum):
    LOG_READER = "log_reader"
    LOG_READER_PARTIAL = "log_reader_partial"
    LOG_WRITER = "log_writer"


_ROLES_EXAMPLE = {
    "global_roles": ["config_viewer", "log_writer"],
    "repo_roles": [
        {
            "repo_id": "DCFB6049-3BB7-49C5-94A9-64FC9226AE30",
            "roles": ["log_reader"],
        },
        {
            "repo_id": "E3D38457-670B-42EE-AF1B-10FA90597E68",
            "roles": ["log_reader_partial"],
            "readable_entities": ["customer:123", "customer:456"],
        },
    ],
}


def _GlobalRolesField(**kwargs):  # noqa
    return Field(
        description="Roles applying across the whole Auditize instance; "
        "log_reader and log_writer give access to the logs of all repositories",
        **kwargs,
    )


def _RepoRolesField(**kwargs):  # noqa
    return Field(description="Roles scoped to specific repositories", **kwargs)


def _RepoRolesRolesField(**kwargs):  # noqa
    return Field(description="Roles applying to the repository", **kwargs)


def _ReadableEntitiesField(**kwargs):  # noqa
    return Field(
        description="Refs of the log entities readable with the `log_reader_partial` "
        "role (only relevant to this role)",
        **kwargs,
    )


_ROLES_NORMALIZATION_DESCRIPTION = """
The roles are normalized before being saved, the most encompassing role always
removing the roles it includes:
- the global `admin` role removes all other roles (global and repo roles)
- the global `log_reader` role removes the `log_reader` and `log_reader_partial` repo roles
- the global `log_writer` role removes the `log_writer` repo roles
- the `log_reader` repo role removes the `log_reader_partial` role on the same repository

Besides:
- duplicated roles and readable entities are removed
- when a repository appears several times in `repo_roles`, the last entry wins
- the `log_reader_partial` role without readable entities is removed
- `readable_entities` is ignored without the `log_reader_partial` role
- repositories ending up without roles are removed
"""

_ROLES_UPDATE_DESCRIPTION = """
On update, `global_roles` and `repo_roles` fully replace the current ones (no merge),
an omitted or null field is left unchanged; the normalization applies to the resulting roles.
"""


def build_roles_input_description(description: str, *, update: bool = False) -> str:
    """
    Build the description of a roles input field (`description` being the
    description of the field itself), documenting how the roles are normalized.
    """
    return (
        description
        + ".\n"
        + _ROLES_NORMALIZATION_DESCRIPTION
        + (_ROLES_UPDATE_DESCRIPTION if update else "")
    )


class RepoRolesInput(BaseModel):
    repo_id: UUID
    roles: list[RepoRole] = _RepoRolesRolesField()
    readable_entities: list[str] | None = _ReadableEntitiesField(default=None)


class RolesInput(BaseModel):
    global_roles: list[GlobalRole] | None = _GlobalRolesField(default=None)
    repo_roles: list[RepoRolesInput] | None = _RepoRolesField(default=None)

    model_config = ConfigDict(json_schema_extra={"example": _ROLES_EXAMPLE})


# NB: roles, readable entities and repo roles are sets, they are sorted in
# responses to get a stable output


class RepoRolesOutput(BaseModel):
    repo_id: UUID
    roles: list[RepoRole] = _RepoRolesRolesField()
    readable_entities: list[str] | None = _ReadableEntitiesField()

    @field_validator("roles")
    def sort_roles(cls, roles: list[RepoRole]) -> list[RepoRole]:
        return sorted(roles)

    @field_validator("readable_entities")
    def sort_readable_entities(cls, entities: list[str] | None) -> list[str] | None:
        return sorted(entities) if entities is not None else None


class RolesOutput(BaseModel):
    global_roles: list[GlobalRole] = _GlobalRolesField()
    repo_roles: list[RepoRolesOutput] = _RepoRolesField()

    @field_validator("global_roles")
    def sort_global_roles(cls, roles: list[GlobalRole]) -> list[GlobalRole]:
        return sorted(roles)

    @field_validator("repo_roles")
    def sort_repo_roles(
        cls, repo_roles: list[RepoRolesOutput]
    ) -> list[RepoRolesOutput]:
        return sorted(repo_roles, key=lambda repo_roles: repo_roles.repo_id)

    model_config = ConfigDict(json_schema_extra={"example": _ROLES_EXAMPLE})


class GlobalPermission(StrEnum):
    REPO_READ = "repo:read"
    REPO_WRITE = "repo:write"
    USER_READ = "user:read"
    USER_WRITE = "user:write"
    APIKEY_READ = "apikey:read"
    APIKEY_WRITE = "apikey:write"
    LOG_READ = "log:read"
    LOG_READ_PARTIAL = "log:read_partial"
    LOG_WRITE = "log:write"
    LOG_WRITE_PARTIAL = "log:write_partial"


_PERMISSIONS_EXAMPLE = {
    "global_permissions": [
        "apikey:read",
        "log:read_partial",
        "log:write",
        "repo:read",
        "user:read",
    ],
}


def _GlobalPermissionsField(**kwargs):  # noqa
    return Field(
        description="Permissions applying across the whole Auditize instance: "
        "`log:read` and `log:write` apply to the logs of all repositories, "
        "`log:read_partial` and `log:write_partial` mean that logs can be read "
        "(respectively written) on at least one repository",
        **kwargs,
    )


class Permissions(BaseModel):
    global_permissions: list[GlobalPermission] = _GlobalPermissionsField()

    # NB: permissions are a set, they are sorted to get a stable output
    @field_validator("global_permissions")
    def sort_global_permissions(
        cls, permissions: list[GlobalPermission]
    ) -> list[GlobalPermission]:
        return sorted(permissions)

    model_config = ConfigDict(json_schema_extra={"example": _PERMISSIONS_EXAMPLE})


class RoleRepoResponse(BaseModel):
    id: UUID = IdField(description="Repository ID")
    name: str = Field(description="The repository name")
    grantable_roles: list[RepoRole] = Field(
        description="The roles that the authenticated user can grant (or revoke) on "
        "the repository according to their own roles (may be empty). "
        "NB: actually granting them also requires the `user:write` or "
        "`apikey:write` permission."
    )

    # NB: roles are a set, they are sorted to get a stable output
    @field_validator("grantable_roles")
    def sort_grantable_roles(cls, roles: list[RepoRole]) -> list[RepoRole]:
        return sorted(roles)


class RoleRepoListResponse(
    PagePaginatedResponse[tuple[Repo, list[RepoRole]], RoleRepoResponse]
):
    @classmethod
    def build_item(cls, item: tuple[Repo, list[RepoRole]]) -> RoleRepoResponse:
        repo, grantable_roles = item
        return RoleRepoResponse(
            id=repo.id, name=repo.name, grantable_roles=grantable_roles
        )
