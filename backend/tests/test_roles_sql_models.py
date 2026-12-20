# NB: the roles management is covered by the users and API keys API tests,
# these tests check the deletion cascades at the SQL level and the Roles methods.

from uuid import UUID

import pytest
from sqlalchemy import func, select

from auditize.apikey.service import delete_apikey
from auditize.database.dbm import open_db_session
from auditize.roles.models import RolesInput
from auditize.roles.service import build_roles
from auditize.roles.sql_models import (
    GlobalRoleAssignment,
    RepoRoleAssignment,
    RepoRoleAssignmentReadableEntity,
    Roles,
)
from auditize.user.service import delete_user
from helpers.apikey import PreparedApikey
from helpers.http import HttpTestHelper
from helpers.repo import PreparedRepo
from helpers.roles.utils import build_expected_roles
from helpers.user import PreparedUser

_ROLE_MODELS = (
    Roles,
    GlobalRoleAssignment,
    RepoRoleAssignment,
    RepoRoleAssignmentReadableEntity,
)


def _build_roles(repo_id: str) -> dict:
    return {
        "global_roles": ["config_viewer"],
        "repo_roles": [
            {
                "repo_id": repo_id,
                "roles": ["log_reader_partial"],
                "readable_entities": ["entity"],
            }
        ],
    }


async def _count(model) -> int:
    async with open_db_session() as session:
        return await session.scalar(select(func.count()).select_from(model))


async def test_user_deletion_deletes_roles(repo: PreparedRepo):
    user = await PreparedUser.inject_into_db(
        PreparedUser.prepare_model(roles=_build_roles(repo.id))
    )
    for model in _ROLE_MODELS:
        assert await _count(model) == 1, model

    async with open_db_session() as session:
        await delete_user(session, UUID(user.id))

    for model in _ROLE_MODELS:
        assert await _count(model) == 0, model


async def test_apikey_deletion_deletes_roles(repo: PreparedRepo):
    apikey = await PreparedApikey.inject_into_db(
        PreparedApikey.prepare_model(roles=_build_roles(repo.id))
    )
    for model in _ROLE_MODELS:
        assert await _count(model) == 1, model

    async with open_db_session() as session:
        await delete_apikey(session, UUID(apikey.id))

    for model in _ROLE_MODELS:
        assert await _count(model) == 0, model


async def test_repo_deletion_deletes_repo_roles(superadmin_client: HttpTestHelper):
    # NB: the repo is created through the API (and not with the repo fixture) since
    # its deletion also deletes its log index
    resp = await superadmin_client.assert_post_created("/repos", json={"name": "repo"})
    repo_id = resp.json()["id"]
    user = await PreparedUser.inject_into_db(
        PreparedUser.prepare_model(roles=_build_roles(repo_id))
    )

    await superadmin_client.assert_delete(f"/repos/{repo_id}")

    await superadmin_client.assert_get_ok(
        f"/users/{user.id}",
        expected_json=user.expected_api_response(
            {
                "roles": build_expected_roles(
                    {"global_roles": ["config_viewer"], "repo_roles": []}
                )
            }
        ),
    )
    assert await _count(RepoRoleAssignment) == 0
    assert await _count(RepoRoleAssignmentReadableEntity) == 0


_REPO_1 = UUID("8276de01-c6f2-4174-bbbf-cadb8e9832e6")
_REPO_2 = UUID("4b3a4f91-8131-4d06-8edb-7d9d1353217b")


@pytest.mark.parametrize(
    "roles,expected",
    [
        ({}, set()),
        ({"global_roles": ["config_viewer"]}, set()),
        ({"global_roles": ["log_writer"]}, set()),
        ({"global_roles": ["admin"]}, None),
        ({"global_roles": ["log_reader"]}, None),
        ({"repo_roles": [{"repo_id": _REPO_1, "roles": ["log_reader"]}]}, None),
        ({"repo_roles": [{"repo_id": _REPO_1, "roles": ["log_writer"]}]}, set()),
        ({"repo_roles": [{"repo_id": _REPO_2, "roles": ["log_reader"]}]}, set()),
        (
            {
                "repo_roles": [
                    {
                        "repo_id": _REPO_1,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["entity_A", "entity_B"],
                    }
                ]
            },
            {"entity_A", "entity_B"},
        ),
        (
            {
                "repo_roles": [
                    {
                        "repo_id": _REPO_1,
                        "roles": ["log_reader_partial", "log_writer"],
                        "readable_entities": ["entity_A"],
                    }
                ]
            },
            {"entity_A"},
        ),
        (
            {
                "repo_roles": [
                    {
                        "repo_id": _REPO_2,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["entity_A"],
                    }
                ]
            },
            set(),
        ),
    ],
)
def test_get_repo_readable_entities(roles: dict, expected: set[str] | None):
    roles = build_roles(RolesInput.model_validate(roles))
    assert roles.get_repo_readable_entities(_REPO_1) == expected
