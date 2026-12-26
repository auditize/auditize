from datetime import datetime

import pytest
from dirty_equals import IsInt
from icecream import ic

from conftest import ApikeyBuilder, RepoBuilder, UserBuilder
from helpers.apikey import PreparedApikey
from helpers.http import HttpTestHelper
from helpers.log import UNKNOWN_UUID, PreparedLog
from helpers.log_i18n_profile import PreparedLogI18nProfile
from helpers.pagination import do_test_page_pagination_common_scenarios
from helpers.repo import PreparedRepo
from helpers.user import PreparedUser
from helpers.utils import strip_dict_keys


async def test_repo_create_as_apikey(
    apikey_builder: ApikeyBuilder, superadmin_client: HttpTestHelper
):
    apikey = await apikey_builder({"global_roles": ["repo_manager"]})

    async with apikey.client() as client:
        data = {"name": "myrepo"}
        resp = await client.assert_post_created(
            "/repos",
            json=data,
            expected_json=PreparedRepo.build_expected_api_response(data),
        )
        repo_id = resp.json()["id"]

        # check that the API key can read & write the logs of the new repo
        await client.assert_get_ok(f"/repos/{repo_id}/logs")

    # check that the API key has been granted the log_reader and log_writer
    # roles on the new repo
    resp = await superadmin_client.assert_get_ok(f"/apikeys/{apikey.id}")
    assert resp.json()["roles"] == {
        "global_roles": ["repo_manager"],
        "repo_roles": [
            {
                "repo_id": repo_id,
                "roles": ["log_reader", "log_writer"],
                "readable_entities": None,
            }
        ],
    }


async def test_repo_create_as_user(
    user_builder: UserBuilder, superadmin_client: HttpTestHelper
):
    user = await user_builder({"global_roles": ["repo_manager"]})

    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        data = {"name": "myrepo"}
        resp = await client.assert_post_created(
            "/repos",
            json=data,
            expected_json=PreparedRepo.build_expected_api_response(data),
        )
        repo_id = resp.json()["id"]

        # check that the user can read & write the logs of the new repo
        await client.assert_get_ok(f"/repos/{repo_id}/logs")

    # check that the user has been granted the log_reader and log_writer
    # roles on the new repo
    resp = await superadmin_client.assert_get_ok(f"/users/{user.id}")
    assert resp.json()["roles"] == {
        "global_roles": ["repo_manager"],
        "repo_roles": [
            {
                "repo_id": repo_id,
                "roles": ["log_reader", "log_writer"],
                "readable_entities": None,
            }
        ],
    }


async def test_repo_create_as_global_log_reader_and_writer(
    apikey_builder: ApikeyBuilder, superadmin_client: HttpTestHelper
):
    # No repo role is granted when the logs of all repos can already be read & written
    roles = {"global_roles": ["log_reader", "log_writer", "repo_manager"]}
    apikey = await apikey_builder(roles)

    async with apikey.client() as client:
        await client.assert_post_created("/repos", json={"name": "myrepo"})

    resp = await superadmin_client.assert_get_ok(f"/apikeys/{apikey.id}")
    assert resp.json()["roles"] == {**roles, "repo_roles": []}


@pytest.mark.parametrize(
    "global_log_role, granted_repo_role",
    [("log_reader", "log_writer"), ("log_writer", "log_reader")],
)
async def test_repo_create_as_global_log_reader_or_writer(
    apikey_builder: ApikeyBuilder,
    superadmin_client: HttpTestHelper,
    global_log_role: str,
    granted_repo_role: str,
):
    # Only the repo role not already covered by the global log role is granted
    roles = {"global_roles": [global_log_role, "repo_manager"]}
    apikey = await apikey_builder(roles)

    async with apikey.client() as client:
        resp = await client.assert_post_created("/repos", json={"name": "myrepo"})
        repo_id = resp.json()["id"]

        # check that the API key can read & write the logs of the new repo
        await client.assert_post_created(
            f"/repos/{repo_id}/logs", json=PreparedLog.prepare_data()
        )
        await client.assert_get_ok(f"/repos/{repo_id}/logs")

    # check that the API key has been granted the missing repo role only
    resp = await superadmin_client.assert_get_ok(f"/apikeys/{apikey.id}")
    assert resp.json()["roles"] == {
        **roles,
        "repo_roles": [
            {
                "repo_id": repo_id,
                "roles": [granted_repo_role],
                "readable_entities": None,
            }
        ],
    }


@pytest.mark.parametrize("status", ["enabled", "readonly", "disabled"])
async def test_repo_create_with_explicit_status(
    superadmin_client: HttpTestHelper, status: str
):
    data = {"name": "myrepo", "status": status}

    await superadmin_client.assert_post_created(
        "/repos",
        json=data,
        expected_json=PreparedRepo.build_expected_api_response(data),
    )


async def test_repo_create_with_log_i18n_profile(
    superadmin_client: HttpTestHelper,
    log_i18n_profile: PreparedLogI18nProfile,
):
    data = {"name": "myrepo", "log_i18n_profile_id": log_i18n_profile.id}

    await superadmin_client.assert_post_created(
        "/repos",
        json=data,
        expected_json=PreparedRepo.build_expected_api_response(data),
    )


async def test_repo_create_with_retention_period(superadmin_client: HttpTestHelper):
    data = {
        "name": "myrepo",
        "retention_period": 30,
    }

    await superadmin_client.assert_post_created(
        "/repos",
        json=data,
        expected_json=PreparedRepo.build_expected_api_response(data),
    )


async def test_repo_create_missing_name(repo_write_client: HttpTestHelper):
    await repo_write_client.assert_post_bad_request(
        "/repos",
        json={},
        expected_json={
            "message": "Invalid request",
            "localized_message": None,
            "validation_errors": [
                {
                    "field": "name",
                    "message": "Field required",
                }
            ],
        },
    )


async def test_repo_create_already_used_name(
    repo_write_client: HttpTestHelper, repo: PreparedRepo
):
    await repo_write_client.assert_post_constraint_violation(
        "/repos", json={"name": repo.data["name"]}
    )


async def test_repo_create_unknown_log_i18n_profile_id(
    repo_write_client: HttpTestHelper,
):
    await repo_write_client.assert_post_bad_request(
        "/repos",
        json={"name": "myrepo", "log_i18n_profile_id": UNKNOWN_UUID},
    )


async def test_repo_create_forbidden(no_permission_client: HttpTestHelper):
    await no_permission_client.assert_post_forbidden("/repos", json={"name": "myrepo"})


@pytest.mark.parametrize("field,value", [("name", "myrepo"), ("status", "disabled")])
async def test_repo_update(
    repo_write_client: HttpTestHelper,
    repo: PreparedRepo,
    field: str,
    value: str,
):
    await repo_write_client.assert_patch_ok(
        f"/repos/{repo.id}",
        json={field: value},
        expected_json=repo.expected_api_response({field: value}),
    )


async def test_repo_update_set_log_i18n_profile_id(
    repo_write_client: HttpTestHelper,
    repo: PreparedRepo,
    log_i18n_profile: PreparedLogI18nProfile,
):
    await repo_write_client.assert_patch_ok(
        f"/repos/{repo.id}",
        json={"log_i18n_profile_id": log_i18n_profile.id},
        expected_json=repo.expected_api_response(
            {"log_i18n_profile_id": log_i18n_profile.id}
        ),
    )


async def test_repo_update_unset_log_i18n_profile_id(
    repo_write_client: HttpTestHelper,
    log_i18n_profile: PreparedLogI18nProfile,
    repo_builder: RepoBuilder,
):
    repo = await repo_builder({"log_i18n_profile_id": log_i18n_profile.id})
    await repo_write_client.assert_patch_ok(
        f"/repos/{repo.id}",
        json={"log_i18n_profile_id": None},
        expected_json=repo.expected_api_response({"log_i18n_profile_id": None}),
    )


async def test_repo_update_set_retention_period(
    repo_write_client: HttpTestHelper,
    repo: PreparedRepo,
):
    await repo_write_client.assert_patch_ok(
        f"/repos/{repo.id}",
        json={"retention_period": 30},
        expected_json=repo.expected_api_response({"retention_period": 30}),
    )


async def test_repo_update_unset_retention_period(
    repo_write_client: HttpTestHelper,
    repo_builder: RepoBuilder,
):
    repo = await repo_builder({"retention_period": 30})
    await repo_write_client.assert_patch_ok(
        f"/repos/{repo.id}",
        json={"retention_period": None},
        expected_json=repo.expected_api_response({"retention_period": None}),
    )


async def test_repo_update_empty_with_log_i18n_profile_id_already_set(
    repo_write_client: HttpTestHelper,
    log_i18n_profile: PreparedLogI18nProfile,
    repo_builder: RepoBuilder,
):
    repo = await repo_builder({"log_i18n_profile_id": log_i18n_profile.id})
    await repo_write_client.assert_patch_ok(
        f"/repos/{repo.id}",
        json={},
        expected_json=repo.expected_api_response(),
    )


async def test_repo_update_unknown_id(repo_write_client: HttpTestHelper):
    await repo_write_client.assert_patch_not_found(
        f"/repos/{UNKNOWN_UUID}",
        json={"name": "Repo Updated"},
    )


async def test_repo_update_already_used_name(
    repo_write_client: HttpTestHelper, repo_builder: RepoBuilder
):
    repo_1 = await repo_builder({})
    repo_2 = await repo_builder({})

    await repo_write_client.assert_patch_constraint_violation(
        f"/repos/{repo_1.id}",
        json={"name": repo_2.data["name"]},
    )


async def test_repo_update_forbidden(
    no_permission_client: HttpTestHelper, repo: PreparedRepo
):
    await no_permission_client.assert_patch_forbidden(
        f"/repos/{repo.id}", json={"name": "Repo Updated"}
    )


async def test_repo_get(repo_read_client: HttpTestHelper, repo: PreparedRepo):
    await repo_read_client.assert_get(
        f"/repos/{repo.id}",
        expected_status_code=200,
        expected_json=repo.expected_api_response({"stats": None}),
    )


async def test_repo_get_with_all_fields(
    superadmin_client: HttpTestHelper,
    log_i18n_profile: PreparedLogI18nProfile,
    repo_builder: RepoBuilder,
):
    repo = await repo_builder(
        {
            "log_i18n_profile_id": log_i18n_profile.id,
            "retention_period": 30,
            "status": "readonly",
        }
    )

    await superadmin_client.assert_get(
        f"/repos/{repo.id}",
        expected_status_code=200,
        expected_json=repo.expected_api_response({"stats": None}),
    )


async def test_repo_get_with_stats_empty(
    repo_read_client: HttpTestHelper, repo: PreparedRepo
):
    await repo_read_client.assert_get(
        f"/repos/{repo.id}?include=stats",
        expected_status_code=200,
        expected_json=repo.expected_api_response(
            {
                "stats": {
                    "last_log_date": None,
                    "log_count": 0,
                    "storage_size": IsInt(),
                }
            }
        ),
    )


async def test_repo_get_with_stats(
    superadmin_client: HttpTestHelper, repo: PreparedRepo
):
    await repo.create_log(
        superadmin_client, emitted_at=datetime.fromisoformat("2024-01-01T00:00:00Z")
    )
    await repo.create_log(
        superadmin_client, emitted_at=datetime.fromisoformat("2024-01-02T00:00:00Z")
    )

    await superadmin_client.assert_get(
        f"/repos/{repo.id}?include=stats",
        expected_status_code=200,
        expected_json=repo.expected_api_response(
            {
                "stats": {
                    "last_log_date": "2024-01-02T00:00:00.000Z",
                    "log_count": 2,
                    "storage_size": IsInt(),
                }
            }
        ),
    )


async def test_repo_get_with_stats_disabled_repo(
    superadmin_client: HttpTestHelper, repo: PreparedRepo
):
    await repo.update_status(superadmin_client, "disabled")
    await superadmin_client.assert_get_ok(f"/repos/{repo.id}?include=stats")


async def test_repo_get_unknown_id(repo_read_client: HttpTestHelper):
    await repo_read_client.assert_get_not_found(f"/repos/{UNKNOWN_UUID}")


async def test_repo_get_forbidden(
    no_permission_client: HttpTestHelper, repo: PreparedRepo
):
    await no_permission_client.assert_get_forbidden(f"/repos/{repo.id}")


async def test_repo_get_translation_for_user_not_configured(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder(
        {
            "repo_roles": [
                {
                    "repo_id": repo.id,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["entity_A"],
                }
            ]
        }
    )

    async with user.client() as client:
        client: HttpTestHelper
        await client.assert_get_ok(
            f"/repos/{repo.id}/translation",
            expected_json=PreparedLogI18nProfile.EMPTY_TRANSLATION,
        )


async def test_repo_get_translation_for_user_not_available_for_user_lang(
    user_builder: UserBuilder,
    repo_builder: RepoBuilder,
):
    profile = await PreparedLogI18nProfile.create(
        {
            "name": "i18",
            "translations": {"en": PreparedLogI18nProfile.ENGLISH_TRANSLATION},
        },
    )
    repo = await repo_builder({"log_i18n_profile_id": profile.id})
    user = await user_builder({"global_roles": ["log_reader"]}, lang="fr")

    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/repos/{repo.id}/translation",
            expected_json=PreparedLogI18nProfile.EMPTY_TRANSLATION,
        )


async def test_repo_get_translation_for_user_available_for_user_lang(
    user_builder: UserBuilder, repo_builder: RepoBuilder
):
    profile = await PreparedLogI18nProfile.create(
        {
            "name": "i18",
            "translations": {"fr": PreparedLogI18nProfile.FRENCH_TRANSLATION},
        },
    )
    repo = await repo_builder({"log_i18n_profile_id": profile.id})
    user = await user_builder({"global_roles": ["log_reader"]}, lang="fr")

    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            f"/repos/{repo.id}/translation",
            expected_json=PreparedLogI18nProfile.FRENCH_TRANSLATION,
        )


async def test_repo_get_translation_for_user_unknown_id(
    log_read_user_client: HttpTestHelper,
):
    await log_read_user_client.assert_get_not_found(
        f"/repos/{UNKNOWN_UUID}/translation"
    )


async def test_repo_get_translation_for_user_forbidden(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({})  # a user without permissions
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/repos/{repo.id}/translation")


async def test_repo_get_translation_for_user_as_apikey(
    apikey_builder: ApikeyBuilder, repo: PreparedRepo
):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/repos/{repo.id}/translation")


async def test_repo_get_translation_not_configured(
    log_read_client: HttpTestHelper, repo: PreparedRepo
):
    await log_read_client.assert_get_ok(
        f"/repos/{repo.id}/translations/fr",
        expected_json=PreparedLogI18nProfile.EMPTY_TRANSLATION,
    )


async def test_repo_get_translation_not_available_for_lang(
    log_read_client: HttpTestHelper, repo_builder: RepoBuilder
):
    profile = await PreparedLogI18nProfile.create(
        {
            "name": "i18",
            "translations": {"en": PreparedLogI18nProfile.ENGLISH_TRANSLATION},
        },
    )
    repo = await repo_builder({"log_i18n_profile_id": profile.id})
    await log_read_client.assert_get_ok(
        f"/repos/{repo.id}/translations/fr",
        expected_json=PreparedLogI18nProfile.EMPTY_TRANSLATION,
    )


async def test_repo_get_translation_for_user_available_for_lang(
    log_read_client: HttpTestHelper,
    repo_builder: RepoBuilder,
):
    profile = await PreparedLogI18nProfile.create(
        {
            "name": "i18",
            "translations": {"fr": PreparedLogI18nProfile.FRENCH_TRANSLATION},
        },
    )
    repo = await repo_builder({"log_i18n_profile_id": profile.id})

    await log_read_client.assert_get_ok(
        f"/repos/{repo.id}/translations/fr",
        expected_json=PreparedLogI18nProfile.FRENCH_TRANSLATION,
    )


async def test_repo_get_translation_unknown_id(log_read_user_client: HttpTestHelper):
    await log_read_user_client.assert_get_not_found(
        f"/repos/{UNKNOWN_UUID}/translations/en"
    )


async def test_repo_get_translation_unknown_lang(
    log_read_user_client: HttpTestHelper, repo: PreparedRepo
):
    await log_read_user_client.assert_get_bad_request(
        f"/repos/{repo.id}/translations/it"
    )


async def test_repo_get_translation_forbidden(
    no_permission_client: HttpTestHelper, repo: PreparedRepo
):
    await no_permission_client.assert_get_forbidden(f"/repos/{repo.id}/translations/fr")


async def test_repo_get_translation_template_empty(
    repo_read_client: HttpTestHelper, repo: PreparedRepo
):
    await repo_read_client.assert_get_ok(
        f"/repos/{repo.id}/translations/template",
        expected_json=PreparedLogI18nProfile.EMPTY_TRANSLATION,
    )


async def test_repo_get_translation_template(
    superadmin_client: HttpTestHelper,
    repo_read_client: HttpTestHelper,
    repo: PreparedRepo,
):
    await repo.create_log(
        superadmin_client,
        {
            "action": {
                "type": "user_login",
                "category": "authentication",
            },
            "entity_path": [{"ref": "entity", "name": "Entity"}],
            "source": [
                {"name": "ip", "value": "1.1.1.1"},
                {"name": "user_agent", "value": "Mozilla/5.0"},
                {"name": "enum_key", "value": "enum_value", "type": "enum"},
            ],
            "actor": {
                "type": "user",
                "ref": "user:123",
                "name": "User 123",
                "extra": [
                    {"name": "role", "value": "admin"},
                    {"name": "enum_key", "value": "enum_value", "type": "enum"},
                ],
            },
            "resource": {
                "ref": "core",
                "type": "module",
                "name": "Core Module",
                "extra": [
                    {"name": "creator", "value": "xyz"},
                    {"name": "enum_key", "value": "enum_value", "type": "enum"},
                ],
            },
            "details": [
                {"name": "some_key", "value": "some_value"},
                {"name": "other_key", "value": "other_value"},
                {"name": "enum_key", "value": "enum_value", "type": "enum"},
            ],
            "tags": [
                {
                    "type": "simple_tag",
                },
                {"ref": "rich_tag:1", "type": "rich_tag", "name": "Rich tag"},
            ],
        },
    )

    await repo_read_client.assert_get_ok(
        f"/repos/{repo.id}/translations/template",
        expected_json={
            "action_type": {
                "user_login": "",
            },
            "action_category": {
                "authentication": "",
            },
            "actor_type": {
                "user": "",
            },
            "actor_extra_field_name": {
                "role": "",
                "enum_key": "",
            },
            "actor_extra_field_value_enum": {
                "enum_key": {
                    "enum_value": "",
                },
            },
            "detail_field_name": {
                "some_key": "",
                "other_key": "",
                "enum_key": "",
            },
            "detail_field_value_enum": {
                "enum_key": {
                    "enum_value": "",
                },
            },
            "resource_extra_field_name": {
                "creator": "",
                "enum_key": "",
            },
            "resource_extra_field_value_enum": {
                "enum_key": {
                    "enum_value": "",
                },
            },
            "resource_type": {
                "module": "",
            },
            "source_field_name": {
                "ip": "",
                "user_agent": "",
                "enum_key": "",
            },
            "source_field_value_enum": {
                "enum_key": {
                    "enum_value": "",
                },
            },
            "tag_type": {
                "simple_tag": "",
                "rich_tag": "",
            },
            "attachment_type": {},
        },
    )


async def test_repo_get_translation_template_forbidden(
    no_permission_client: HttpTestHelper, repo: PreparedRepo
):
    await no_permission_client.assert_get_forbidden(
        f"/repos/{repo.id}/translations/template"
    )


async def test_repo_get_translation_template_unknown_id(
    repo_read_client: HttpTestHelper,
):
    await repo_read_client.assert_get_not_found(
        f"/repos/{UNKNOWN_UUID}/translations/template"
    )


async def test_repo_list(repo_read_client: HttpTestHelper, repo_builder: RepoBuilder):
    repos = [await repo_builder({}) for _ in range(5)]

    await do_test_page_pagination_common_scenarios(
        repo_read_client,
        "/repos",
        [
            repo.expected_api_response({"stats": None})
            for repo in sorted(repos, key=lambda r: r.data["name"])
        ],
    )


async def test_repo_list_with_search(
    repo_read_client: HttpTestHelper, repo_builder: RepoBuilder
):
    repos = [await repo_builder({"name": f"repo_{i}"}) for i in range(2)]

    await repo_read_client.assert_get_ok(
        "/repos?q=repo_1",
        expected_json={
            "items": [repos[1].expected_api_response({"stats": None})],
            "pagination": {"page": 1, "page_size": 10, "total": 1, "total_pages": 1},
        },
    )


async def test_repo_list_with_stats(
    superadmin_client: HttpTestHelper, repo: PreparedRepo
):
    await repo.create_log(
        superadmin_client,
        emitted_at=datetime.fromisoformat("2024-01-01T00:00:00.123Z"),
    )

    await superadmin_client.assert_get(
        f"/repos?include=stats",
        expected_status_code=200,
        expected_json={
            "items": [
                repo.expected_api_response(
                    {
                        "stats": {
                            "last_log_date": "2024-01-01T00:00:00.123Z",
                            "log_count": 1,
                            "storage_size": IsInt(),
                        }
                    }
                )
            ],
            "pagination": {"page": 1, "page_size": 10, "total": 1, "total_pages": 1},
        },
    )


async def test_repo_list_all_statuses(
    superadmin_client: HttpTestHelper, repo_builder: RepoBuilder
):
    repos = []
    for i, status in enumerate(("enabled", "readonly", "disabled")):
        repo = await repo_builder({"name": f"repo_{i}", "status": status})
        repos.append(repo)

    await superadmin_client.assert_get_ok(
        "/repos",
        expected_json={
            "items": [repo.expected_api_response({"stats": None}) for repo in repos],
            "pagination": {"page": 1, "page_size": 10, "total": 3, "total_pages": 1},
        },
    )


async def test_repo_list_forbidden(no_permission_client: HttpTestHelper):
    await no_permission_client.assert_get_forbidden("/repos")


async def test_repo_list_user_repos_simple(
    user_builder: UserBuilder, repo: PreparedRepo
):
    # some very basic test to ensure that the response is properly shaped
    # we'll test the permissions in a separate test

    user = await user_builder({"global_roles": ["admin"]})

    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            "/users/me/repos",
            expected_json={
                "items": [
                    strip_dict_keys(
                        repo.expected_api_response(
                            {
                                "permissions": {
                                    "read": True,
                                    "write": True,
                                    "readable_entities": [],
                                }
                            }
                        ),
                        "status",
                        "created_at",
                        "updated_at",
                        "retention_period",
                        "stats",
                        "log_i18n_profile_id",
                    )
                ],
                "pagination": {
                    "page": 1,
                    "page_size": 10,
                    "total": 1,
                    "total_pages": 1,
                },
            },
        )


async def _test_repo_list_user_repos(
    client: HttpTestHelper, params: dict, expected: dict[str, dict]
):
    resp = await client.assert_get_ok(
        "/users/me/repos",
        params=params,
    )
    items = resp.json()["items"]
    assert len(items) == len(expected)
    for expected_repo, expected_repo_perms in expected.items():
        ic(expected_repo, expected_repo_perms)
        assert any(
            repo["id"] == expected_repo and repo["permissions"] == expected_repo_perms
            for repo in items
        )


async def test_repo_list_user_repos_with_permissions(
    user_builder: UserBuilder, repo_builder: RepoBuilder
):
    repo_1 = await repo_builder({"name": "repo_1"})
    repo_2 = await repo_builder({"name": "repo_2"})
    repo_3 = await repo_builder({"name": "repo_3"})
    repo_readonly = await repo_builder({"name": "repo_readonly", "status": "readonly"})
    repo_disabled = await repo_builder({"name": "repo_disabled", "status": "disabled"})

    # Test #1 with user having read&write permissions on all repos
    user = await user_builder({"global_roles": ["log_reader", "log_writer"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos(
            client,
            {},
            {
                repo_1.id: {
                    "read": True,
                    "write": True,
                    "readable_entities": [],
                },
                repo_2.id: {
                    "read": True,
                    "write": True,
                    "readable_entities": [],
                },
                repo_3.id: {
                    "read": True,
                    "write": True,
                    "readable_entities": [],
                },
                repo_readonly.id: {
                    "read": True,
                    "write": False,
                    "readable_entities": [],
                },
            },
        )

    # Test #2 with user having specific permissions on various repos
    user = await user_builder(
        {
            "repo_roles": [
                {"repo_id": repo_1.id, "roles": ["log_reader"]},
                {"repo_id": repo_2.id, "roles": ["log_writer"]},
                {
                    "repo_id": repo_3.id,
                    "roles": ["log_reader_partial", "log_writer"],
                    "readable_entities": ["entity1"],
                },
                {"repo_id": repo_readonly.id, "roles": ["log_reader", "log_writer"]},
                {"repo_id": repo_disabled.id, "roles": ["log_reader", "log_writer"]},
            ]
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos(
            client,
            {},
            {
                repo_1.id: {
                    "read": True,
                    "write": False,
                    "readable_entities": [],
                },
                repo_2.id: {
                    "read": False,
                    "write": True,
                    "readable_entities": [],
                },
                repo_3.id: {
                    "read": False,
                    "write": True,
                    "readable_entities": ["entity1"],
                },
                repo_readonly.id: {
                    "read": True,
                    "write": False,
                    "readable_entities": [],
                },
            },
        )
        await _test_repo_list_user_repos(
            client,
            {"has_read_permission": True},
            {
                repo_1.id: {
                    "read": True,
                    "write": False,
                    "readable_entities": [],
                },
                repo_3.id: {
                    "read": False,
                    "write": True,
                    "readable_entities": ["entity1"],
                },
                repo_readonly.id: {
                    "read": True,
                    "write": False,
                    "readable_entities": [],
                },
            },
        )
        await _test_repo_list_user_repos(
            client,
            {"has_write_permission": True},
            {
                repo_2.id: {
                    "read": False,
                    "write": True,
                    "readable_entities": [],
                },
                repo_3.id: {
                    "read": False,
                    "write": True,
                    "readable_entities": ["entity1"],
                },
            },
        )
        await _test_repo_list_user_repos(
            client,
            {"has_read_permission": True, "has_write_permission": True},
            {
                repo_3.id: {
                    "read": False,
                    "write": True,
                    "readable_entities": ["entity1"],
                }
            },
        )

    # Test #3 with user having no log permissions (but can manage repos)
    user = await user_builder({"global_roles": ["repo_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos(
            client,
            {},
            {},  # no repo should be returned
        )
        await _test_repo_list_user_repos(
            client,
            {"has_read_permission": True},
            {},  # no repo should be returned
        )


async def test_repo_list_user_repos_unauthorized(anon_client: HttpTestHelper):
    # /users/me/repos does not require any permission (as its job is to
    # return authorized repos for log access)
    # but the user must be authenticated
    await anon_client.assert_get_unauthorized("/users/me/repos")


async def test_repo_list_user_repos_as_apikey(apikey_builder: ApikeyBuilder):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        await client.assert_get_forbidden("/users/me/repos")


# TODO: tests of the "2" endpoints: once the frontend is migrated to roles,
# they replace the tests of the legacy endpoints and lose their "2" suffix


async def test_repo_list_user_repos2_simple(
    user_builder: UserBuilder, repo: PreparedRepo
):
    # some very basic test to ensure that the response is properly shaped
    # we'll test the permissions in a separate test

    user = await user_builder({"global_roles": ["admin"]})

    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_ok(
            "/users/me/repos2",
            expected_json={
                "items": [
                    strip_dict_keys(
                        repo.expected_api_response(
                            {
                                "permissions": {
                                    "permissions": ["log:read", "log:write"],
                                    "readable_entities": None,
                                }
                            }
                        ),
                        "status",
                        "created_at",
                        "updated_at",
                        "retention_period",
                        "stats",
                        "log_i18n_profile_id",
                    )
                ],
                "pagination": {
                    "page": 1,
                    "page_size": 10,
                    "total": 1,
                    "total_pages": 1,
                },
            },
        )


async def _test_repo_list_user_repos2(
    client: HttpTestHelper, params: dict, expected: dict[str, dict]
):
    resp = await client.assert_get_ok(
        "/users/me/repos2",
        params=params,
    )
    items = resp.json()["items"]
    assert len(items) == len(expected)
    for expected_repo, expected_repo_perms in expected.items():
        ic(expected_repo, expected_repo_perms)
        assert any(
            repo["id"] == expected_repo and repo["permissions"] == expected_repo_perms
            for repo in items
        )


async def test_repo_list_user_repos2_with_permissions(
    user_builder: UserBuilder, repo_builder: RepoBuilder
):
    repo_1 = await repo_builder({"name": "repo_1"})
    repo_2 = await repo_builder({"name": "repo_2"})
    repo_3 = await repo_builder({"name": "repo_3"})
    repo_readonly = await repo_builder({"name": "repo_readonly", "status": "readonly"})
    repo_disabled = await repo_builder({"name": "repo_disabled", "status": "disabled"})

    # Test #1 with user having read&write permissions on all repos
    user = await user_builder({"global_roles": ["log_reader", "log_writer"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            {},
            {
                repo_1.id: {
                    "permissions": ["log:read", "log:write"],
                    "readable_entities": None,
                },
                repo_2.id: {
                    "permissions": ["log:read", "log:write"],
                    "readable_entities": None,
                },
                repo_3.id: {
                    "permissions": ["log:read", "log:write"],
                    "readable_entities": None,
                },
                repo_readonly.id: {
                    "permissions": ["log:read"],
                    "readable_entities": None,
                },
            },
        )

    # Test #2 with user having specific permissions on various repos
    user = await user_builder(
        {
            "repo_roles": [
                {"repo_id": repo_1.id, "roles": ["log_reader"]},
                {"repo_id": repo_2.id, "roles": ["log_writer"]},
                {
                    "repo_id": repo_3.id,
                    "roles": ["log_reader_partial", "log_writer"],
                    "readable_entities": ["entity1"],
                },
                {"repo_id": repo_readonly.id, "roles": ["log_reader", "log_writer"]},
                {"repo_id": repo_disabled.id, "roles": ["log_reader", "log_writer"]},
            ]
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            {},
            {
                repo_1.id: {"permissions": ["log:read"], "readable_entities": None},
                repo_2.id: {"permissions": ["log:write"], "readable_entities": None},
                repo_3.id: {
                    "permissions": ["log:read_partial", "log:write"],
                    "readable_entities": ["entity1"],
                },
                repo_readonly.id: {
                    "permissions": ["log:read"],
                    "readable_entities": None,
                },
            },
        )
        await _test_repo_list_user_repos2(
            client,
            {"has_read_permission": True},
            {
                repo_1.id: {"permissions": ["log:read"], "readable_entities": None},
                repo_3.id: {
                    "permissions": ["log:read_partial", "log:write"],
                    "readable_entities": ["entity1"],
                },
                repo_readonly.id: {
                    "permissions": ["log:read"],
                    "readable_entities": None,
                },
            },
        )
        await _test_repo_list_user_repos2(
            client,
            {"has_write_permission": True},
            {
                repo_2.id: {"permissions": ["log:write"], "readable_entities": None},
                repo_3.id: {
                    "permissions": ["log:read_partial", "log:write"],
                    "readable_entities": ["entity1"],
                },
            },
        )
        await _test_repo_list_user_repos2(
            client,
            {"has_read_permission": True, "has_write_permission": True},
            {
                repo_3.id: {
                    "permissions": ["log:read_partial", "log:write"],
                    "readable_entities": ["entity1"],
                },
            },
        )

    # Test #3 with user having no log permissions (but can manage repos)
    user = await user_builder({"global_roles": ["repo_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            {},
            {},  # no repo should be returned
        )
        await _test_repo_list_user_repos2(
            client,
            {"has_read_permission": True},
            {},  # no repo should be returned
        )


@pytest.mark.parametrize(
    "global_role,repo_role",
    [("log_reader", "log_writer"), ("log_writer", "log_reader")],
)
async def test_repo_list_user_repos2_read_and_write_from_global_and_repo_roles(
    user_builder: UserBuilder,
    repo_builder: RepoBuilder,
    global_role: str,
    repo_role: str,
):
    # The read (or write) permission comes from a global role and the other
    # one from a repo role: the repo must be returned when both are requested
    repo_1 = await repo_builder({"name": "repo_1"})
    await repo_builder({"name": "repo_2"})
    user = await user_builder(
        {
            "global_roles": [global_role],
            "repo_roles": [{"repo_id": repo_1.id, "roles": [repo_role]}],
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            {"has_read_permission": True, "has_write_permission": True},
            {
                repo_1.id: {
                    "permissions": ["log:read", "log:write"],
                    "readable_entities": None,
                }
            },
        )


@pytest.mark.parametrize(
    "global_role,expected_permissions",
    [("log_reader", ["log:read"]), ("log_writer", ["log:write"])],
)
async def test_repo_list_user_repos2_global_role_without_filter(
    user_builder: UserBuilder,
    repo_builder: RepoBuilder,
    global_role: str,
    expected_permissions: list[str],
):
    # A global log role gives access to all repos, they must be returned
    # when no permission filter is requested
    repo_1 = await repo_builder({"name": "repo_1"})
    repo_2 = await repo_builder({"name": "repo_2"})
    user = await user_builder({"global_roles": [global_role]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            {},
            {
                repo_1.id: {
                    "permissions": expected_permissions,
                    "readable_entities": None,
                },
                repo_2.id: {
                    "permissions": expected_permissions,
                    "readable_entities": None,
                },
            },
        )


@pytest.mark.parametrize(
    "global_role", ["user_manager", "apikey_manager", "config_viewer"]
)
async def test_repo_list_user_repos2_as_user_or_apikey_reader_without_filter(
    user_builder: UserBuilder, repo_builder: RepoBuilder, global_role: str
):
    # Users being able to read users or API keys get all the repos (whatever
    # their status and the user permissions on them) when no permission
    # filter is requested
    repo_enabled = await repo_builder({"name": "repo_enabled"})
    repo_readonly = await repo_builder({"name": "repo_readonly", "status": "readonly"})
    repo_disabled = await repo_builder({"name": "repo_disabled", "status": "disabled"})
    repo_with_role = await repo_builder({"name": "repo_with_role"})
    user = await user_builder(
        {
            "global_roles": [global_role],
            "repo_roles": [{"repo_id": repo_with_role.id, "roles": ["log_reader"]}],
        }
    )
    no_permissions = {"permissions": [], "readable_entities": None}
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            {},
            {
                repo_enabled.id: no_permissions,
                repo_readonly.id: no_permissions,
                repo_disabled.id: no_permissions,
                repo_with_role.id: {
                    "permissions": ["log:read"],
                    "readable_entities": None,
                },
            },
        )


@pytest.mark.parametrize(
    "params", [{"has_read_permission": True}, {"has_write_permission": True}]
)
async def test_repo_list_user_repos2_as_user_or_apikey_reader_with_filter(
    user_builder: UserBuilder, repo_builder: RepoBuilder, params: dict
):
    # With a permission filter, only the repos on which the user has the
    # requested permissions are returned
    await repo_builder({"name": "repo_without_role"})
    repo_with_role = await repo_builder({"name": "repo_with_role"})
    user = await user_builder(
        {
            "global_roles": ["user_manager", "apikey_manager"],
            "repo_roles": [
                {"repo_id": repo_with_role.id, "roles": ["log_reader", "log_writer"]}
            ],
        }
    )
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await _test_repo_list_user_repos2(
            client,
            params,
            {
                repo_with_role.id: {
                    "permissions": ["log:read", "log:write"],
                    "readable_entities": None,
                },
            },
        )


async def test_repo_list_user_repos2_unauthorized(anon_client: HttpTestHelper):
    # /users/me/repos2 does not require any permission (as its job is to
    # return authorized repos for log access)
    # but the user must be authenticated
    await anon_client.assert_get_unauthorized("/users/me/repos2")


async def test_repo_list_user_repos2_as_apikey(apikey_builder: ApikeyBuilder):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        await client.assert_get_forbidden("/users/me/repos2")


@pytest.mark.parametrize(
    "global_role", ["user_manager", "apikey_manager", "config_viewer"]
)
async def test_repo_list_user_repo_entities(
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
            f"/users/me/repos/{repo.id}/entities",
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
            f"/users/me/repos/{repo.id}/entities",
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
            f"/users/me/repos/{repo.id}/entities",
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


async def test_repo_list_user_repo_entities_not_restricted_by_user_entities(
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
            f"/users/me/repos/{repo.id}/entities",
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


async def test_repo_list_user_repo_entities_disabled_repo(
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
            f"/users/me/repos/{repo.id}/entities",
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


async def test_repo_list_user_repo_entities_both_root_and_parent_entity_ref(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_bad_request(
            f"/users/me/repos/{repo.id}/entities",
            params={"root": True, "parent_entity_ref": "A"},
        )


async def test_repo_list_user_repo_entities_unknown_repo(user_builder: UserBuilder):
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_not_found(f"/users/me/repos/{UNKNOWN_UUID}/entities")


async def test_repo_list_user_repo_entities_forbidden(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["log_reader"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/users/me/repos/{repo.id}/entities")


async def test_repo_list_user_repo_entities_as_apikey(
    apikey_builder: ApikeyBuilder, repo: PreparedRepo
):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/users/me/repos/{repo.id}/entities")


async def test_repo_list_user_repo_entities_unauthorized(
    anon_client: HttpTestHelper, repo: PreparedRepo
):
    await anon_client.assert_get_unauthorized(f"/users/me/repos/{repo.id}/entities")


@pytest.mark.parametrize(
    "global_role", ["user_manager", "apikey_manager", "config_viewer"]
)
async def test_repo_get_user_repo_entity(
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
            f"/users/me/repos/{repo.id}/entities/A",
            expected_json={
                "ref": "A",
                "name": "A",
                "parent_entity_ref": None,
                "has_children": True,
            },
        )
        await client.assert_get_ok(
            f"/users/me/repos/{repo.id}/entities/AA",
            expected_json={
                "ref": "AA",
                "name": "AA",
                "parent_entity_ref": "A",
                "has_children": False,
            },
        )


async def test_repo_get_user_repo_entity_not_restricted_by_user_entities(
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
            f"/users/me/repos/{repo.id}/entities/AA",
            expected_json={
                "ref": "AA",
                "name": "AA",
                "parent_entity_ref": "A",
                "has_children": False,
            },
        )


async def test_repo_get_user_repo_entity_disabled_repo(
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
            f"/users/me/repos/{repo.id}/entities/A",
            expected_json={
                "ref": "A",
                "name": "A",
                "parent_entity_ref": None,
                "has_children": True,
            },
        )


async def test_repo_get_user_repo_entity_not_found(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["user_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_not_found(f"/users/me/repos/{repo.id}/entities/A")
        await client.assert_get_not_found(f"/users/me/repos/{UNKNOWN_UUID}/entities/A")


async def test_repo_get_user_repo_entity_forbidden(
    user_builder: UserBuilder, repo: PreparedRepo
):
    user = await user_builder({"global_roles": ["log_reader"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/users/me/repos/{repo.id}/entities/A")


async def test_repo_get_user_repo_entity_as_apikey(
    apikey_builder: ApikeyBuilder, repo: PreparedRepo
):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_get_forbidden(f"/users/me/repos/{repo.id}/entities/A")


async def test_repo_get_user_repo_entity_unauthorized(
    anon_client: HttpTestHelper, repo: PreparedRepo
):
    await anon_client.assert_get_unauthorized(f"/users/me/repos/{repo.id}/entities/A")


async def test_repo_delete(repo_write_client: HttpTestHelper, superadmin_client):
    resp = await repo_write_client.assert_post_created("/repos", json={"name": "repo"})
    repo_id = resp.json()["id"]
    await repo_write_client.assert_delete_no_content(f"/repos/{repo_id}")
    await superadmin_client.assert_get_not_found(f"/repos/{repo_id}")


async def test_repo_delete_with_related_resources(
    user_builder: UserBuilder, repo: PreparedRepo
):
    remaining_repo = repo  # repo that will not be deleted
    superadmin = await user_builder({"global_roles": ["admin"]})

    async with superadmin.client() as client:
        client: HttpTestHelper  # make pycharm happy

        resp = await client.assert_post_created("/repos", json={"name": "repo"})
        to_be_deleted_repo_id = resp.json()["id"]

        # Create an API key and a user with roles on the to_be_deleted_repo + another repo
        roles = {
            "repo_roles": [
                {"repo_id": to_be_deleted_repo_id, "roles": ["log_reader"]},
                {
                    "repo_id": remaining_repo.id,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["entity_A"],
                },
            ]
        }
        apikey = await PreparedApikey.create(
            client, PreparedApikey.prepare_data({"roles": roles})
        )
        user = await PreparedUser.create(
            client, PreparedUser.prepare_data({"roles": roles})
        )

        # Create a log filter with the to_be_deleted_repo and another filter with another repo
        await superadmin.create_log_filter(
            {
                "name": "filter_to_be_deleted",
                "repo_id": to_be_deleted_repo_id,
                "search_params": {},
                "columns": [],
            }
        )
        log_filter = await superadmin.create_log_filter(
            {
                "name": "filter_to_keep",
                "repo_id": remaining_repo.id,
                "search_params": {},
                "columns": [],
            },
        )

        # Delete the repo
        await client.assert_delete_no_content(f"/repos/{to_be_deleted_repo_id}")

    ###
    # Check that the related resources have been deleted
    ###

    expected_roles = {
        "global_roles": [],
        "repo_roles": [
            {
                "repo_id": remaining_repo.id,
                "roles": ["log_reader_partial"],
                "readable_entities": ["entity_A"],
            }
        ],
    }
    async with superadmin.client() as client:
        client: HttpTestHelper
        await client.assert_get_ok(
            f"/apikeys/{apikey.id}",
            expected_json=apikey.expected_api_response({"roles": expected_roles}),
        )
        await client.assert_get_ok(
            f"/users/{user.id}",
            expected_json=user.expected_api_response({"roles": expected_roles}),
        )

    async with superadmin.client() as client:
        client: HttpTestHelper
        await client.assert_get_ok(
            f"/users/me/logs/filters",
            expected_json={
                "items": [log_filter.expected_api_response()],
                "pagination": {
                    "page": 1,
                    "page_size": 10,
                    "total": 1,
                    "total_pages": 1,
                },
            },
        )


async def test_repo_delete_unknown_id(repo_write_client: HttpTestHelper):
    await repo_write_client.assert_delete_not_found(f"/repos/{UNKNOWN_UUID}")


async def test_repo_delete_forbidden(
    no_permission_client: HttpTestHelper, repo: PreparedRepo
):
    await no_permission_client.assert_delete_forbidden(f"/repos/{repo.id}")
