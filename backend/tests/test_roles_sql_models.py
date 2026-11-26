# NB: these tests are temporary, they exercise the role SQL models directly since
# roles cannot be managed through the API yet. They must be removed once the
# users and API keys endpoints tests cover the role related fields.

from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from auditize.apikey.service import delete_apikey, get_apikey
from auditize.database.dbm import open_db_session
from auditize.roles.models import GlobalRole, RepoRole
from auditize.roles.sql_models import (
    GlobalRoleAssignment,
    RepoRoleAssignment,
    RepoRoleAssignmentReadableEntity,
    Roles,
)
from auditize.user.service import delete_user, get_user
from helpers.apikey import PreparedApikey
from helpers.http import HttpTestHelper
from helpers.repo import PreparedRepo
from helpers.user import PreparedUser


async def _count(model) -> int:
    async with open_db_session() as session:
        return await session.scalar(select(func.count()).select_from(model))


async def _set_user_roles(user_id: str, roles: Roles):
    async with open_db_session() as session:
        user = await get_user(session, UUID(user_id))
        user.roles.global_roles = roles.global_roles
        user.roles.repo_roles = roles.repo_roles
        await session.commit()


async def _get_user_roles(user_id: str) -> Roles:
    async with open_db_session() as session:
        user = await get_user(session, UUID(user_id))
        return user.roles


async def test_user_roles_created_empty():
    user = await PreparedUser.inject_into_db()
    roles = await _get_user_roles(user.id)
    assert roles.id is not None
    assert roles.global_roles == []
    assert roles.repo_roles == []


async def test_apikey_roles_created_empty():
    apikey = await PreparedApikey.inject_into_db()
    async with open_db_session() as session:
        apikey_model = await get_apikey(session, UUID(apikey.id))
        assert apikey_model.roles.id is not None
        assert apikey_model.roles.global_roles == []
        assert apikey_model.roles.repo_roles == []


async def test_user_roles_set_and_get(repo: PreparedRepo):
    user = await PreparedUser.inject_into_db()
    await _set_user_roles(
        user.id,
        Roles(
            global_roles=[GlobalRoleAssignment(role=GlobalRole.CONFIG_VIEWER)],
            repo_roles=[
                RepoRoleAssignment(repo_id=UUID(repo.id), role=RepoRole.LOG_WRITER),
                RepoRoleAssignment(
                    repo_id=UUID(repo.id),
                    role=RepoRole.LOG_READER_PARTIAL,
                    readable_entities=[
                        RepoRoleAssignmentReadableEntity(ref="entity1"),
                        RepoRoleAssignmentReadableEntity(ref="entity2"),
                    ],
                ),
            ],
        ),
    )

    roles = await _get_user_roles(user.id)
    assert [r.role for r in roles.global_roles] == [GlobalRole.CONFIG_VIEWER]
    assert sorted(
        (str(r.repo_id), r.role, sorted(e.ref for e in r.readable_entities))
        for r in roles.repo_roles
    ) == [
        (repo.id, RepoRole.LOG_READER_PARTIAL, ["entity1", "entity2"]),
        (repo.id, RepoRole.LOG_WRITER, []),
    ]


async def test_global_role_duplicate():
    user = await PreparedUser.inject_into_db()
    with pytest.raises(IntegrityError):
        await _set_user_roles(
            user.id,
            Roles(
                global_roles=[
                    GlobalRoleAssignment(role=GlobalRole.ADMIN),
                    GlobalRoleAssignment(role=GlobalRole.ADMIN),
                ]
            ),
        )


async def test_repo_role_duplicate(repo: PreparedRepo):
    user = await PreparedUser.inject_into_db()
    with pytest.raises(IntegrityError):
        await _set_user_roles(
            user.id,
            Roles(
                repo_roles=[
                    RepoRoleAssignment(repo_id=UUID(repo.id), role=RepoRole.LOG_READER),
                    RepoRoleAssignment(repo_id=UUID(repo.id), role=RepoRole.LOG_READER),
                ]
            ),
        )


async def test_repo_role_readable_entity_duplicate(repo: PreparedRepo):
    user = await PreparedUser.inject_into_db()
    with pytest.raises(IntegrityError):
        await _set_user_roles(
            user.id,
            Roles(
                repo_roles=[
                    RepoRoleAssignment(
                        repo_id=UUID(repo.id),
                        role=RepoRole.LOG_READER_PARTIAL,
                        readable_entities=[
                            RepoRoleAssignmentReadableEntity(ref="entity"),
                            RepoRoleAssignmentReadableEntity(ref="entity"),
                        ],
                    ),
                ]
            ),
        )


async def test_same_role_on_different_repos(repo_builder):
    repo_1 = await repo_builder({})
    repo_2 = await repo_builder({})
    user = await PreparedUser.inject_into_db()
    await _set_user_roles(
        user.id,
        Roles(
            repo_roles=[
                RepoRoleAssignment(repo_id=UUID(repo_1.id), role=RepoRole.LOG_READER),
                RepoRoleAssignment(repo_id=UUID(repo_2.id), role=RepoRole.LOG_READER),
            ]
        ),
    )
    roles = await _get_user_roles(user.id)
    assert len(roles.repo_roles) == 2


async def test_user_deletion_deletes_roles(repo: PreparedRepo):
    user = await PreparedUser.inject_into_db()
    await _set_user_roles(
        user.id,
        Roles(
            global_roles=[GlobalRoleAssignment(role=GlobalRole.LOG_WRITER)],
            repo_roles=[
                RepoRoleAssignment(
                    repo_id=UUID(repo.id),
                    role=RepoRole.LOG_READER_PARTIAL,
                    readable_entities=[RepoRoleAssignmentReadableEntity(ref="entity")],
                )
            ],
        ),
    )

    async with open_db_session() as session:
        await delete_user(session, UUID(user.id))

    for model in (
        Roles,
        GlobalRoleAssignment,
        RepoRoleAssignment,
        RepoRoleAssignmentReadableEntity,
    ):
        assert await _count(model) == 0, model


async def test_apikey_deletion_deletes_roles():
    apikey = await PreparedApikey.inject_into_db()
    async with open_db_session() as session:
        apikey_model = await get_apikey(session, UUID(apikey.id))
        apikey_model.roles.global_roles = [
            GlobalRoleAssignment(role=GlobalRole.LOG_WRITER)
        ]
        await session.commit()

    async with open_db_session() as session:
        await delete_apikey(session, UUID(apikey.id))

    assert await _count(Roles) == 0
    assert await _count(GlobalRoleAssignment) == 0


async def test_repo_deletion_deletes_repo_roles(superadmin_client: HttpTestHelper):
    # NB: the repo is created through the API (and not with the repo fixture) since
    # its deletion also deletes its log index
    resp = await superadmin_client.assert_post_created("/repos", json={"name": "repo"})
    repo_id = resp.json()["id"]
    user = await PreparedUser.inject_into_db()
    await _set_user_roles(
        user.id,
        Roles(
            global_roles=[GlobalRoleAssignment(role=GlobalRole.LOG_READER)],
            repo_roles=[
                RepoRoleAssignment(
                    repo_id=UUID(repo_id),
                    role=RepoRole.LOG_READER_PARTIAL,
                    readable_entities=[RepoRoleAssignmentReadableEntity(ref="entity")],
                )
            ],
        ),
    )

    await superadmin_client.assert_delete(f"/repos/{repo_id}")

    roles = await _get_user_roles(user.id)
    assert [r.role for r in roles.global_roles] == [GlobalRole.LOG_READER]
    assert roles.repo_roles == []
    assert await _count(RepoRoleAssignmentReadableEntity) == 0
