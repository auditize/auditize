import pytest

from conftest import ApikeyBuilder, RepoBuilder, UserBuilder
from helpers.http import HttpTestHelper
from helpers.log import UNKNOWN_UUID
from helpers.repo import PreparedRepo


@pytest.mark.parametrize(
    "global_roles,expected_roles",
    [
        (["admin"], ["log_reader", "log_reader_partial", "log_writer"]),
        (["user_manager"], []),
        (["apikey_manager"], []),
        (["config_viewer"], []),
        (["user_manager", "log_reader"], ["log_reader", "log_reader_partial"]),
        (["user_manager", "log_writer"], ["log_writer"]),
        # NB: the grantable roles only depend on the roles held by the user, not on
        # their ability to update users or API keys
        (["config_viewer", "log_reader"], ["log_reader", "log_reader_partial"]),
    ],
)
async def test_role_repos(
    user_builder: UserBuilder,
    repo_builder: RepoBuilder,
    global_roles: list[str],
    expected_roles: list[str],
):
    # All repos are returned, whatever their status and the roles of the user
    repos = [
        await repo_builder({"name": f"repo_{status}", "status": status})
        for status in ("disabled", "enabled", "readonly")
    ]
    user = await user_builder({"global_roles": global_roles})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            "/roles/repos",
            expected_json={
                "items": [
                    {
                        "id": repo.id,
                        "name": repo.data["name"],
                        "grantable_roles": expected_roles,
                    }
                    for repo in repos
                ],
                "pagination": {
                    "page": 1,
                    "page_size": 10,
                    "total": 3,
                    "total_pages": 1,
                },
            },
        )


async def test_role_repos_grantable_roles_per_repo(
    user_builder: UserBuilder, repo_builder: RepoBuilder
):
    repo_1 = await repo_builder({"name": "repo_1"})
    repo_2 = await repo_builder({"name": "repo_2"})
    repo_3 = await repo_builder({"name": "repo_3"})
    await repo_builder({"name": "repo_4"})
    user = await user_builder(
        {
            "global_roles": ["user_manager"],
            "repo_roles": [
                {"repo_id": repo_1.id, "roles": ["log_reader"]},
                {"repo_id": repo_2.id, "roles": ["log_writer"]},
                {
                    "repo_id": repo_3.id,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["entity1"],
                },
            ],
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        resp = await client.assert_get_ok("/roles/repos")
    assert [
        (repo["name"], repo["grantable_roles"]) for repo in resp.json()["items"]
    ] == [
        ("repo_1", ["log_reader", "log_reader_partial"]),
        ("repo_2", ["log_writer"]),
        ("repo_3", []),
        ("repo_4", []),
    ]


async def test_role_repos_pagination(
    user_builder: UserBuilder, repo_builder: RepoBuilder
):
    for i in range(3):
        await repo_builder({"name": f"repo_{i}"})
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        resp = await client.assert_get_ok(
            "/roles/repos", params={"page": 2, "page_size": 2}
        )
    assert [repo["name"] for repo in resp.json()["items"]] == ["repo_2"]
    assert resp.json()["pagination"] == {
        "page": 2,
        "page_size": 2,
        "total": 3,
        "total_pages": 2,
    }


async def test_role_repos_forbidden(user_builder: UserBuilder):
    user = await user_builder({"global_roles": ["log_reader", "repo_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden("/roles/repos")


async def test_role_repos_as_apikey(apikey_builder: ApikeyBuilder):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden("/roles/repos")


async def test_role_repos_unauthorized(anon_client: HttpTestHelper):
    await anon_client.assert_get_unauthorized("/roles/repos")


@pytest.mark.parametrize(
    "global_role", ["user_manager", "apikey_manager", "config_viewer"]
)
async def test_role_repo_entities(
    user_builder: UserBuilder,
    superadmin_client: HttpTestHelper,
    repo: PreparedRepo,
    global_role: str,
):
    await repo.create_log_with_entity_path(superadmin_client, ["A", "AA"])
    await repo.create_log_with_entity_path(superadmin_client, ["B"])
    user = await user_builder({"global_roles": [global_role]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities",
            expected_json={
                "items": [
                    {
                        "ref": "A",
                        "name": "A",
                        "parent_entity_ref": None,
                        "has_children": True,
                    },
                    {
                        "ref": "AA",
                        "name": "AA",
                        "parent_entity_ref": "A",
                        "has_children": False,
                    },
                    {
                        "ref": "B",
                        "name": "B",
                        "parent_entity_ref": None,
                        "has_children": False,
                    },
                ],
                "pagination": {"next_cursor": None},
            },
        )
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities",
            params={"root": True},
            expected_json={
                "items": [
                    {
                        "ref": "A",
                        "name": "A",
                        "parent_entity_ref": None,
                        "has_children": True,
                    },
                    {
                        "ref": "B",
                        "name": "B",
                        "parent_entity_ref": None,
                        "has_children": False,
                    },
                ],
                "pagination": {"next_cursor": None},
            },
        )
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities",
            params={"parent_entity_ref": "A"},
            expected_json={
                "items": [
                    {
                        "ref": "AA",
                        "name": "AA",
                        "parent_entity_ref": "A",
                        "has_children": False,
                    }
                ],
                "pagination": {"next_cursor": None},
            },
        )


async def test_role_repo_entities_not_restricted_by_user_entities(
    user_builder: UserBuilder,
    superadmin_client: HttpTestHelper,
    repo: PreparedRepo,
):
    # The entities readable by the user on the repo do not restrict the
    # returned entities
    await repo.create_log_with_entity_path(superadmin_client, ["A", "AA"])
    await repo.create_log_with_entity_path(superadmin_client, ["B"])
    user = await user_builder(
        {
            "global_roles": ["user_manager"],
            "repo_roles": [
                {
                    "repo_id": repo.id,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["B"],
                }
            ],
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities",
            params={"root": True},
            expected_json={
                "items": [
                    {
                        "ref": "A",
                        "name": "A",
                        "parent_entity_ref": None,
                        "has_children": True,
                    },
                    {
                        "ref": "B",
                        "name": "B",
                        "parent_entity_ref": None,
                        "has_children": False,
                    },
                ],
                "pagination": {"next_cursor": None},
            },
        )


async def test_role_repo_entities_disabled_repo(
    user_builder: UserBuilder,
    superadmin_client: HttpTestHelper,
    repo: PreparedRepo,
):
    await repo.create_log_with_entity_path(superadmin_client, ["A", "AA"])
    await repo.create_log_with_entity_path(superadmin_client, ["B"])
    await repo.update_status(superadmin_client, "disabled")
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities",
            params={"root": True},
            expected_json={
                "items": [
                    {
                        "ref": "A",
                        "name": "A",
                        "parent_entity_ref": None,
                        "has_children": True,
                    },
                    {
                        "ref": "B",
                        "name": "B",
                        "parent_entity_ref": None,
                        "has_children": False,
                    },
                ],
                "pagination": {"next_cursor": None},
            },
        )


async def test_role_repo_entities_both_root_and_parent_entity_ref(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_bad_request(
            f"/roles/repos/{repo.id}/entities",
            params={"root": True, "parent_entity_ref": "A"},
        )


async def test_role_repo_entities_unknown_repo(user_builder: UserBuilder):
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_not_found(f"/roles/repos/{UNKNOWN_UUID}/entities")


async def test_role_repo_entities_forbidden(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["log_reader"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/roles/repos/{repo.id}/entities")


async def test_role_repo_entities_as_apikey(
    apikey_builder: ApikeyBuilder, repo: PreparedRepo
):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/roles/repos/{repo.id}/entities")


async def test_role_repo_entities_unauthorized(
    anon_client: HttpTestHelper, repo: PreparedRepo
):
    await anon_client.assert_get_unauthorized(f"/roles/repos/{repo.id}/entities")


@pytest.mark.parametrize(
    "global_role", ["user_manager", "apikey_manager", "config_viewer"]
)
async def test_role_repo_entity(
    user_builder: UserBuilder,
    superadmin_client: HttpTestHelper,
    repo: PreparedRepo,
    global_role: str,
):
    await repo.create_log_with_entity_path(superadmin_client, ["A", "AA"])
    await repo.create_log_with_entity_path(superadmin_client, ["B"])
    user = await user_builder({"global_roles": [global_role]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities/A",
            expected_json={
                "ref": "A",
                "name": "A",
                "parent_entity_ref": None,
                "has_children": True,
            },
        )
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities/AA",
            expected_json={
                "ref": "AA",
                "name": "AA",
                "parent_entity_ref": "A",
                "has_children": False,
            },
        )


async def test_role_repo_entity_not_restricted_by_user_entities(
    user_builder: UserBuilder,
    superadmin_client: HttpTestHelper,
    repo: PreparedRepo,
):
    # The entities readable by the user on the repo do not restrict the
    # entities that can be fetched
    await repo.create_log_with_entity_path(superadmin_client, ["A", "AA"])
    await repo.create_log_with_entity_path(superadmin_client, ["B"])
    user = await user_builder(
        {
            "global_roles": ["user_manager"],
            "repo_roles": [
                {
                    "repo_id": repo.id,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["B"],
                }
            ],
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities/AA",
            expected_json={
                "ref": "AA",
                "name": "AA",
                "parent_entity_ref": "A",
                "has_children": False,
            },
        )


async def test_role_repo_entity_disabled_repo(
    user_builder: UserBuilder,
    superadmin_client: HttpTestHelper,
    repo: PreparedRepo,
):
    await repo.create_log_with_entity_path(superadmin_client, ["A", "AA"])
    await repo.create_log_with_entity_path(superadmin_client, ["B"])
    await repo.update_status(superadmin_client, "disabled")
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/roles/repos/{repo.id}/entities/A",
            expected_json={
                "ref": "A",
                "name": "A",
                "parent_entity_ref": None,
                "has_children": True,
            },
        )


async def test_role_repo_entity_not_found(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_not_found(f"/roles/repos/{repo.id}/entities/A")
        await client.assert_get_not_found(f"/roles/repos/{UNKNOWN_UUID}/entities/A")


async def test_role_repo_entity_forbidden(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["log_reader"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/roles/repos/{repo.id}/entities/A")


async def test_role_repo_entity_as_apikey(
    apikey_builder: ApikeyBuilder, repo: PreparedRepo
):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/roles/repos/{repo.id}/entities/A")


async def test_role_repo_entity_unauthorized(
    anon_client: HttpTestHelper, repo: PreparedRepo
):
    await anon_client.assert_get_unauthorized(f"/roles/repos/{repo.id}/entities/A")
