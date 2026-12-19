from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GlobalPermission(StrEnum):
    REPO_READ = "repo:read"
    REPO_WRITE = "repo:write"
    USER_READ = "user:read"
    USER_WRITE = "user:write"
    APIKEY_READ = "apikey:read"
    APIKEY_WRITE = "apikey:write"
    LOG_READ = "log:read"
    LOG_WRITE = "log:write"


class RepoPermission(StrEnum):
    LOG_READ = "log:read"
    LOG_READ_PARTIAL = "log:read_partial"
    LOG_WRITE = "log:write"


_PERMISSIONS_EXAMPLE = {
    "global_permissions": ["apikey:read", "log:write", "repo:read", "user:read"],
    "repo_permissions": [
        {
            "repo_id": "DCFB6049-3BB7-49C5-94A9-64FC9226AE30",
            "permissions": ["log:read"],
            "readable_entities": None,
        },
        {
            "repo_id": "E3D38457-670B-42EE-AF1B-10FA90597E68",
            "permissions": ["log:read_partial"],
            "readable_entities": ["customer:123", "customer:456"],
        },
    ],
}


def _GlobalPermissionsField(**kwargs):  # noqa
    return Field(
        description="Permissions applying across the whole Auditize instance; "
        "log:read and log:write apply to the logs of all repositories",
        **kwargs,
    )


def _RepoPermissionsField(**kwargs):  # noqa
    return Field(description="Permissions scoped to specific repositories", **kwargs)


def _RepoPermissionsPermissionsField(**kwargs):  # noqa
    return Field(description="Permissions applying to the repository", **kwargs)


def _ReadableEntitiesField(**kwargs):  # noqa
    return Field(
        description="Refs of the log entities readable with the `log:read_partial` "
        "permission (only relevant to this permission)",
        **kwargs,
    )


# NB: permissions, readable entities and repo permissions are sets, they are
# sorted to get a stable output


class RepoPermissions(BaseModel):
    repo_id: UUID
    permissions: list[RepoPermission] = _RepoPermissionsPermissionsField()
    readable_entities: list[str] | None = _ReadableEntitiesField()

    @field_validator("permissions")
    def sort_permissions(
        cls, permissions: list[RepoPermission]
    ) -> list[RepoPermission]:
        return sorted(permissions)

    @field_validator("readable_entities")
    def sort_readable_entities(cls, entities: list[str] | None) -> list[str] | None:
        return sorted(entities) if entities is not None else None


class Permissions(BaseModel):
    global_permissions: list[GlobalPermission] = _GlobalPermissionsField()
    repo_permissions: list[RepoPermissions] = _RepoPermissionsField()

    @field_validator("global_permissions")
    def sort_global_permissions(
        cls, permissions: list[GlobalPermission]
    ) -> list[GlobalPermission]:
        return sorted(permissions)

    @field_validator("repo_permissions")
    def sort_repo_permissions(
        cls, repo_permissions: list[RepoPermissions]
    ) -> list[RepoPermissions]:
        return sorted(repo_permissions, key=lambda perms: perms.repo_id)

    def get_repo_permissions(self, repo_id: UUID) -> RepoPermissions | None:
        return next(
            (
                repo_perms
                for repo_perms in self.repo_permissions
                if repo_perms.repo_id == repo_id
            ),
            None,
        )

    def get_repo_readable_entities(self, repo_id: UUID) -> set[str] | None:
        """
        Return the log entities readable on the given repository:
        - None if all entities are readable (no restriction),
        - an empty set if no entity is readable,
        - the set of readable entity refs otherwise.
        """
        if GlobalPermission.LOG_READ in self.global_permissions:
            return None
        repo_perms = self.get_repo_permissions(repo_id)
        if not repo_perms:
            return set()
        if RepoPermission.LOG_READ in repo_perms.permissions:
            return None
        if RepoPermission.LOG_READ_PARTIAL in repo_perms.permissions:
            return set(repo_perms.readable_entities or [])
        return set()

    model_config = ConfigDict(json_schema_extra={"example": _PERMISSIONS_EXAMPLE})
