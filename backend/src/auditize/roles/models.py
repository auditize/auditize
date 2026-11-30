from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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


def _ensure_no_duplicates(values: list, name: str):
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate values in {name}")


class RepoRolesInput(BaseModel):
    repo_id: UUID
    roles: list[RepoRole] = _RepoRolesRolesField(min_length=1)
    readable_entities: list[str] | None = _ReadableEntitiesField(default=None)

    @model_validator(mode="after")
    def validate_roles(self):
        _ensure_no_duplicates(self.roles, "roles")
        if (
            RepoRole.LOG_READER in self.roles
            and RepoRole.LOG_READER_PARTIAL in self.roles
        ):
            raise ValueError(
                "Roles 'log_reader' and 'log_reader_partial' cannot be combined"
            )
        if RepoRole.LOG_READER_PARTIAL in self.roles:
            if not self.readable_entities:
                raise ValueError(
                    "readable_entities is required and must not be empty "
                    "with the 'log_reader_partial' role"
                )
            _ensure_no_duplicates(self.readable_entities, "readable_entities")
        elif self.readable_entities is not None:
            raise ValueError(
                "readable_entities is only allowed with the 'log_reader_partial' role"
            )
        return self


class RolesInput(BaseModel):
    global_roles: list[GlobalRole] | None = _GlobalRolesField(default=None)
    repo_roles: list[RepoRolesInput] | None = _RepoRolesField(default=None)

    model_config = ConfigDict(json_schema_extra={"example": _ROLES_EXAMPLE})

    @model_validator(mode="after")
    def validate_roles(self):
        if self.global_roles is not None:
            _ensure_no_duplicates(self.global_roles, "global_roles")
        if self.repo_roles is not None:
            _ensure_no_duplicates(
                [repo_roles.repo_id for repo_roles in self.repo_roles],
                "repo_roles repo_id",
            )
        return self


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
