import time
from unittest.mock import patch

from dirty_equals import AnyThing, IsStr
from icecream import ic

from conftest import ApikeyBuilder, UserBuilder
from helpers.apikey import PreparedApikey
from helpers.http import HttpTestHelper, get_cookie_by_name
from helpers.log import UNKNOWN_UUID
from helpers.repo import PreparedRepo
from helpers.user import PreparedUser
from helpers.utils import DATETIME_FORMAT


def _assert_cookie(resp, now, expected_secure=False):
    cookie = get_cookie_by_name(resp, "session")
    assert cookie.name == "session"
    assert cookie.expires > now
    assert cookie.path == "/"
    assert cookie.secure == expected_secure
    assert cookie.value
    assert cookie.has_nonstandard_attr("HttpOnly")
    assert cookie.get_nonstandard_attr("SameSite") == "strict"


async def test_user_login(anon_client: HttpTestHelper):
    user = await PreparedUser.inject_into_db()
    now = int(time.time())
    resp = await anon_client.assert_post_ok(
        "/auth/user/login",
        json={"email": user.email, "password": user.password},
        expected_json={
            "id": user.id,
            "first_name": user.data["first_name"],
            "last_name": user.data["last_name"],
            "email": user.data["email"],
            "lang": "en",
            "permissions": AnyThing,
        },
    )
    ic(resp.cookies)
    _assert_cookie(resp, now)

    # test that the cookie auth actually works
    await anon_client.assert_get_ok("/users/me")


async def test_user_login_cookie_secure(anon_client: HttpTestHelper):
    user = await PreparedUser.inject_into_db()
    now = int(time.time())
    with patch("auditize.auth.api.get_config") as mock:
        mock.return_value.cookie_secure = True
        resp = await anon_client.assert_post_ok(
            "/auth/user/login",
            json={"email": user.email, "password": user.password},
        )
    ic(resp.cookies)
    _assert_cookie(resp, now, expected_secure=True)

    # test that the cookie auth actually works
    await anon_client.assert_get_ok("/users/me")


async def test_user_login_unknown_email(anon_client: HttpTestHelper):
    await anon_client.assert_post_unauthorized(
        "/auth/user/login",
        json={"email": "unknown.guy@example.net", "password": "somepassword"},
    )


async def test_user_login_wrong_password(user_builder: UserBuilder):
    user = await user_builder({})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_post_unauthorized(
            "/auth/user/login",
            json={"email": user.email, "password": "wrongpassword"},
        )


# TODO: tests of the "2" endpoints: once the frontend is migrated to roles,
# they replace the tests of the legacy endpoints and lose their "2" suffix


async def test_user_login2(anon_client: HttpTestHelper, repo: PreparedRepo):
    user = await PreparedUser.inject_into_db(
        PreparedUser.prepare_model(
            roles={
                "global_roles": ["user_manager"],
                "repo_roles": [{"repo_id": repo.id, "roles": ["log_reader"]}],
            }
        )
    )
    now = int(time.time())
    resp = await anon_client.assert_post_ok(
        "/auth/user/login2",
        json={"email": user.email, "password": user.password},
        expected_json={
            "id": user.id,
            "first_name": user.data["first_name"],
            "last_name": user.data["last_name"],
            "email": user.data["email"],
            "lang": "en",
            "roles": {
                "global_roles": ["user_manager"],
                "repo_roles": [
                    {
                        "repo_id": repo.id,
                        "roles": ["log_reader"],
                        "readable_entities": None,
                    }
                ],
            },
            "permissions": {
                "global_permissions": ["user:read", "user:write"],
                "repo_permissions": [
                    {
                        "repo_id": repo.id,
                        "permissions": ["log:read"],
                        "readable_entities": None,
                    }
                ],
            },
        },
    )
    ic(resp.cookies)
    _assert_cookie(resp, now)

    # test that the cookie auth actually works
    await anon_client.assert_get_ok("/users/me2")


async def test_user_login2_cookie_secure(anon_client: HttpTestHelper):
    user = await PreparedUser.inject_into_db()
    now = int(time.time())
    with patch("auditize.auth.api.get_config") as mock:
        mock.return_value.cookie_secure = True
        resp = await anon_client.assert_post_ok(
            "/auth/user/login2",
            json={"email": user.email, "password": user.password},
        )
    ic(resp.cookies)
    _assert_cookie(resp, now, expected_secure=True)

    # test that the cookie auth actually works
    await anon_client.assert_get_ok("/users/me2")


async def test_user_login2_unknown_email(anon_client: HttpTestHelper):
    await anon_client.assert_post_unauthorized(
        "/auth/user/login2",
        json={"email": "unknown.guy@example.net", "password": "somepassword"},
    )


async def test_user_login2_wrong_password(user_builder: UserBuilder):
    user = await user_builder({})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        await client.assert_post_unauthorized(
            "/auth/user/login2",
            json={"email": user.email, "password": "wrongpassword"},
        )


async def test_user_logout(user_builder: UserBuilder):
    user = await user_builder({})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        resp = await client.assert_post_no_content("/auth/user/logout")
        assert "Secure" not in resp.headers["set-cookie"]
        await client.assert_get_unauthorized("/users/me")


async def test_user_logout_cookie_secure(user_builder: UserBuilder):
    user = await user_builder({})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        with patch("auditize.auth.api.get_config") as mock:
            mock.return_value.cookie_secure = True
            resp = await client.assert_post_no_content("/auth/user/logout")
            assert "Secure" in resp.headers["set-cookie"]
            await client.assert_get_unauthorized("/users/me")


async def test_access_token_without_roles(apikey_builder: ApikeyBuilder):
    apikey = await apikey_builder({})
    async with apikey.client() as client:
        await client.assert_post_ok(
            "/auth/access-token",
            json={"permissions": {}},
            expected_json={
                "access_token": IsStr(),
                "expires_at": DATETIME_FORMAT,
            },
        )


async def test_access_token_as_user(user_builder: ApikeyBuilder):
    user = await user_builder({})
    async with user.client() as client:
        await client.assert_post_forbidden(
            "/auth/access-token",
            json={"permissions": {}},
        )


async def test_access_token_authorized_roles(repo: PreparedRepo):
    apikey = await PreparedApikey.inject_into_db(
        PreparedApikey.prepare_model(
            roles={"global_roles": ["log_reader"]},
        )
    )
    async with apikey.client() as client:
        resp = await client.assert_post_ok(
            "/auth/access-token",
            json={
                "permissions": {},
                "roles": {
                    "repo_roles": [{"repo_id": repo.id, "roles": ["log_reader"]}]
                },
            },
            expected_json={
                "access_token": IsStr(),
                "expires_at": DATETIME_FORMAT,
            },
        )

    access_token = resp.json()["access_token"]

    # test that the access token actually works
    client = HttpTestHelper.spawn()
    await client.assert_get_ok(
        f"/repos/{repo.id}/logs",
        headers={"Authorization": f"Bearer {access_token}"},
    )


async def test_access_token_unauthorized_roles(apikey_builder: ApikeyBuilder):
    apikey = await apikey_builder({})
    async with apikey.client() as client:
        await client.assert_post_forbidden(
            "/auth/access-token",
            json={"permissions": {}, "roles": {"global_roles": ["log_reader"]}},
        )


async def test_access_token_with_invalid_repo_id_in_roles():
    apikey = await PreparedApikey.inject_into_db(
        PreparedApikey.prepare_model(roles={"global_roles": ["admin"]})
    )
    async with apikey.client() as client:
        await client.assert_post_bad_request(
            "/auth/access-token",
            json={
                "permissions": {},
                "roles": {
                    "repo_roles": [{"repo_id": UNKNOWN_UUID, "roles": ["log_reader"]}]
                },
            },
        )
