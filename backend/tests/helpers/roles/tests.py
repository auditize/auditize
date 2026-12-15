import pytest
from httpx import Response

from conftest import RepoBuilder

from ..apikey import PreparedApikey
from ..http import HttpTestHelper
from ..log import UNKNOWN_UUID
from ..repo import PreparedRepo
from ..user import PreparedUser
from .utils import build_expected_roles

# NB: role management still requires the users / API keys write permissions
GRANTOR_PERMISSIONS = {
    "management": {
        "users": {"read": True, "write": True},
        "apikeys": {"read": True, "write": True},
    }
}


def _global_roles(*roles: str) -> dict:
    return {"global_roles": list(roles)}


class BaseRoleTests:
    """
    Common tests related to roles for users and apikeys.
    """

    @property
    def base_path(self):
        raise NotImplementedError()

    async def inject_grantor(
        self, permissions=None, roles=None
    ) -> PreparedUser | PreparedApikey:
        raise NotImplementedError()

    async def inject_assignee(
        self, permissions=None, roles=None
    ) -> PreparedUser | PreparedApikey:
        raise NotImplementedError()

    def prepare_assignee_data(self, extra=None) -> dict:
        raise NotImplementedError()

    async def create_assignee(
        self, client: HttpTestHelper, data: dict = None
    ) -> PreparedUser | PreparedApikey:
        raise NotImplementedError()

    def rebuild_assignee_from_response(
        self, resp: Response, data: dict
    ) -> PreparedUser | PreparedApikey:
        raise NotImplementedError()

    async def inject_admin_grantor(self) -> PreparedUser | PreparedApikey:
        return await self.inject_grantor(GRANTOR_PERMISSIONS, _global_roles("admin"))

    async def _create_assignee_with_roles(
        self, client: HttpTestHelper, roles: dict
    ) -> PreparedUser | PreparedApikey:
        return await self.create_assignee(
            client, self.prepare_assignee_data({"roles": roles})
        )

    async def _assert_create_roles(self, roles: dict, expected_roles: dict):
        grantor = await self.inject_admin_grantor()
        assignee_data = self.prepare_assignee_data({"roles": roles})
        async with grantor.client() as client:
            resp = await client.assert_post_created(self.base_path, json=assignee_data)
            assert resp.json()["roles"] == build_expected_roles(expected_roles)

            assignee = self.rebuild_assignee_from_response(resp, assignee_data)
            await client.assert_get_ok(
                f"{self.base_path}/{assignee.id}",
                expected_json=assignee.expected_api_response(
                    {"roles": build_expected_roles(expected_roles)}
                ),
            )

    async def _assert_update_roles(
        self, initial_roles: dict, update: dict, expected_roles: dict
    ):
        grantor = await self.inject_admin_grantor()
        async with grantor.client() as client:
            assignee = await self._create_assignee_with_roles(client, initial_roles)
            await client.assert_patch_ok(
                f"{self.base_path}/{assignee.id}",
                json={"roles": update},
                expected_json=assignee.expected_api_response(
                    {"roles": build_expected_roles(expected_roles)}
                ),
            )
            await client.assert_get_ok(
                f"{self.base_path}/{assignee.id}",
                expected_json=assignee.expected_api_response(
                    {"roles": build_expected_roles(expected_roles)}
                ),
            )

    async def test_create_custom_roles(self, repo_builder: RepoBuilder):
        repo_1 = await repo_builder({})
        repo_2 = await repo_builder({})

        await self._assert_create_roles(
            {
                "global_roles": ["user_manager", "config_viewer"],
                "repo_roles": [
                    {
                        "repo_id": repo_1.id,
                        "roles": ["log_writer", "log_reader"],
                    },
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["customer:2", "customer:1"],
                    },
                ],
            },
            {
                "global_roles": ["config_viewer", "user_manager"],
                "repo_roles": [
                    {
                        "repo_id": repo_1.id,
                        "roles": ["log_reader", "log_writer"],
                        "readable_entities": None,
                    },
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["customer:1", "customer:2"],
                    },
                ],
            },
        )

    async def test_create_default_roles(self):
        grantor = await self.inject_admin_grantor()
        async with grantor.client() as client:
            resp = await client.assert_post_created(
                self.base_path, json=self.prepare_assignee_data()
            )
        assert resp.json()["roles"] == {"global_roles": [], "repo_roles": []}

    async def test_create_roles_normalization(self, repo_builder: RepoBuilder):
        # NB: the normalization rules are tested in test_roles_service.py
        repo_1 = await repo_builder({})
        repo_2 = await repo_builder({})
        repo_3 = await repo_builder({})
        await self._assert_create_roles(
            {
                "global_roles": ["log_reader"],
                "repo_roles": [
                    {"repo_id": repo_1.id, "roles": ["log_reader", "log_writer"]},
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["customer:1"],
                    },
                    {"repo_id": repo_3.id, "roles": []},
                ],
            },
            {
                "global_roles": ["log_reader"],
                "repo_roles": [
                    {
                        "repo_id": repo_1.id,
                        "roles": ["log_writer"],
                        "readable_entities": None,
                    },
                ],
            },
        )

    async def test_create_roles_unknown_repo(self):
        grantor = await self.inject_admin_grantor()
        async with grantor.client() as client:
            await client.assert_post_bad_request(
                self.base_path,
                json=self.prepare_assignee_data(
                    {
                        "roles": {
                            "repo_roles": [
                                {"repo_id": UNKNOWN_UUID, "roles": ["log_reader"]}
                            ]
                        }
                    }
                ),
                expected_json={
                    "message": "One or more repositories in the roles do not exist",
                    "localized_message": "One or more repositories in the roles do not exist",
                    "validation_errors": [],
                },
            )

    @pytest.mark.parametrize(
        "roles",
        [
            # unknown global role
            {"global_roles": ["unknown"]},
            # repo role used as a global role
            {"global_roles": ["log_reader_partial"]},
            # unknown repo role
            {"repo_roles": [{"repo_id": UNKNOWN_UUID, "roles": ["unknown"]}]},
            # global role used as a repo role
            {"repo_roles": [{"repo_id": UNKNOWN_UUID, "roles": ["config_viewer"]}]},
        ],
    )
    async def test_create_and_update_invalid_roles(self, roles: dict):
        grantor = await self.inject_admin_grantor()
        async with grantor.client() as client:
            await client.assert_post_bad_request(
                self.base_path,
                json=self.prepare_assignee_data({"roles": roles}),
            )
            assignee = await self.create_assignee(client)
            await client.assert_patch_bad_request(
                f"{self.base_path}/{assignee.id}",
                json={"roles": roles},
            )

    async def test_update_roles(self, repo_builder: RepoBuilder):
        repo_1 = await repo_builder({})
        repo_2 = await repo_builder({})
        repo_3 = await repo_builder({})

        await self._assert_update_roles(
            {
                "global_roles": ["config_viewer", "repo_manager"],
                "repo_roles": [
                    {"repo_id": repo_1.id, "roles": ["log_reader"]},
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial", "log_writer"],
                        "readable_entities": ["customer:1", "customer:2"],
                    },
                ],
            },
            # NB: no merge, the new roles replace the previous ones; some roles
            # are kept between the two versions to make sure that they are
            # properly updated in place
            {
                "global_roles": ["repo_manager", "apikey_manager"],
                "repo_roles": [
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["customer:2", "customer:3"],
                    },
                    {"repo_id": repo_3.id, "roles": ["log_writer"]},
                ],
            },
            {
                "global_roles": ["apikey_manager", "repo_manager"],
                "repo_roles": [
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["customer:2", "customer:3"],
                    },
                    {
                        "repo_id": repo_3.id,
                        "roles": ["log_writer"],
                        "readable_entities": None,
                    },
                ],
            },
        )

    async def test_update_roles_global_only(self, repo: PreparedRepo):
        await self._assert_update_roles(
            {
                "global_roles": ["config_viewer"],
                "repo_roles": [{"repo_id": repo.id, "roles": ["log_writer"]}],
            },
            {"global_roles": ["user_manager"]},
            {
                "global_roles": ["user_manager"],
                "repo_roles": [
                    {
                        "repo_id": repo.id,
                        "roles": ["log_writer"],
                        "readable_entities": None,
                    }
                ],
            },
        )

    async def test_update_roles_repo_only(self, repo: PreparedRepo):
        await self._assert_update_roles(
            {
                "global_roles": ["config_viewer"],
                "repo_roles": [{"repo_id": repo.id, "roles": ["log_writer"]}],
            },
            {"global_roles": None, "repo_roles": []},
            {"global_roles": ["config_viewer"], "repo_roles": []},
        )

    @pytest.mark.parametrize(
        "update",
        [{}, {"global_roles": None}, {"global_roles": None, "repo_roles": None}],
    )
    async def test_update_roles_unchanged(self, repo: PreparedRepo, update: dict):
        roles = {
            "global_roles": ["config_viewer"],
            "repo_roles": [{"repo_id": repo.id, "roles": ["log_writer"]}],
        }
        await self._assert_update_roles(
            roles,
            update,
            {
                "global_roles": ["config_viewer"],
                "repo_roles": [
                    {
                        "repo_id": repo.id,
                        "roles": ["log_writer"],
                        "readable_entities": None,
                    }
                ],
            },
        )

    async def test_update_without_roles_keeps_roles(self, repo: PreparedRepo):
        roles = {
            "global_roles": ["config_viewer"],
            "repo_roles": [
                {
                    "repo_id": repo.id,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                }
            ],
        }
        grantor = await self.inject_admin_grantor()
        async with grantor.client() as client:
            assignee = await self._create_assignee_with_roles(client, roles)
            await client.assert_patch_ok(
                f"{self.base_path}/{assignee.id}",
                json={},
                expected_json=assignee.expected_api_response(
                    {"roles": build_expected_roles(roles)}
                ),
            )

    async def test_update_roles_normalization(self, repo_builder: RepoBuilder):
        repo_1 = await repo_builder({})
        repo_2 = await repo_builder({})
        # The normalization applies to the resulting roles: setting the global
        # log_reader role removes the existing log reading roles on repositories
        await self._assert_update_roles(
            {
                "repo_roles": [
                    {"repo_id": repo_1.id, "roles": ["log_reader", "log_writer"]},
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_reader_partial"],
                        "readable_entities": ["customer:1"],
                    },
                ],
            },
            {
                "global_roles": ["log_reader"],
            },
            {
                "global_roles": ["log_reader"],
                "repo_roles": [
                    {
                        "repo_id": repo_1.id,
                        "roles": ["log_writer"],
                        "readable_entities": None,
                    },
                ],
            },
        )

    async def test_update_roles_unknown_repo(self):
        grantor = await self.inject_admin_grantor()
        async with grantor.client() as client:
            assignee = await self.create_assignee(client)
            await client.assert_patch_bad_request(
                f"{self.base_path}/{assignee.id}",
                json={
                    "roles": {
                        "repo_roles": [
                            {"repo_id": UNKNOWN_UUID, "roles": ["log_reader"]}
                        ]
                    }
                },
                expected_json={
                    "message": "One or more repositories in the roles do not exist",
                    "localized_message": "One or more repositories in the roles do not exist",
                    "validation_errors": [],
                },
            )

    @pytest.mark.parametrize(
        "roles",
        [{}, {"global_roles": None}, {"global_roles": None, "repo_roles": None}],
    )
    async def test_create_and_update_without_roles_as_non_admin(self, roles: dict):
        grantor = await self.inject_grantor(GRANTOR_PERMISSIONS)
        async with grantor.client() as client:
            resp = await client.assert_post_created(
                self.base_path,
                json=self.prepare_assignee_data({"roles": roles}),
            )
            assert resp.json()["roles"] == {"global_roles": [], "repo_roles": []}
            await client.assert_patch_ok(
                f"{self.base_path}/{resp.json()['id']}",
                json={"roles": roles},
            )

    # NB: the grant rules are tested in test_roles_service.py, the tests below
    # make sure that they are applied by the endpoints

    async def _inject_grantor_with_repo_log_reader(
        self, repo: PreparedRepo
    ) -> PreparedUser | PreparedApikey:
        return await self.inject_grantor(
            GRANTOR_PERMISSIONS,
            {
                "global_roles": ["user_manager"],
                "repo_roles": [{"repo_id": repo.id, "roles": ["log_reader"]}],
            },
        )

    async def test_create_grant_roles(self, repo: PreparedRepo):
        grantor = await self._inject_grantor_with_repo_log_reader(repo)
        roles = {
            "global_roles": ["user_manager"],
            "repo_roles": [{"repo_id": repo.id, "roles": ["log_reader"]}],
        }
        async with grantor.client() as client:
            resp = await client.assert_post_created(
                self.base_path, json=self.prepare_assignee_data({"roles": roles})
            )
        assert resp.json()["roles"] == {
            "global_roles": ["user_manager"],
            "repo_roles": [
                {"repo_id": repo.id, "roles": ["log_reader"], "readable_entities": None}
            ],
        }

    async def test_create_grant_roles_forbidden(self, repo: PreparedRepo):
        grantor = await self._inject_grantor_with_repo_log_reader(repo)
        roles = {"repo_roles": [{"repo_id": repo.id, "roles": ["log_writer"]}]}
        async with grantor.client() as client:
            await client.assert_post_forbidden(
                self.base_path, json=self.prepare_assignee_data({"roles": roles})
            )

    async def test_update_grant_roles(self, repo: PreparedRepo):
        grantor = await self._inject_grantor_with_repo_log_reader(repo)
        assignee = await self.inject_assignee()
        roles = {
            "global_roles": ["user_manager"],
            "repo_roles": [{"repo_id": repo.id, "roles": ["log_reader"]}],
        }
        async with grantor.client() as client:
            await client.assert_patch_ok(
                f"{self.base_path}/{assignee.id}",
                json={"roles": roles},
                expected_json=assignee.expected_api_response(
                    {
                        "roles": {
                            "global_roles": ["user_manager"],
                            "repo_roles": [
                                {
                                    "repo_id": repo.id,
                                    "roles": ["log_reader"],
                                    "readable_entities": None,
                                }
                            ],
                        }
                    }
                ),
            )

    async def test_update_grant_roles_forbidden(self, repo: PreparedRepo):
        grantor = await self._inject_grantor_with_repo_log_reader(repo)
        assignee = await self.inject_assignee()
        async with grantor.client() as client:
            await client.assert_patch_forbidden(
                f"{self.base_path}/{assignee.id}",
                json={
                    "roles": {
                        "repo_roles": [{"repo_id": repo.id, "roles": ["log_writer"]}]
                    }
                },
            )

    async def test_update_revoke_roles(self):
        grantor = await self.inject_grantor(
            GRANTOR_PERMISSIONS, _global_roles("user_manager")
        )
        assignee = await self.inject_assignee(roles=_global_roles("user_manager"))
        async with grantor.client() as client:
            await client.assert_patch_ok(
                f"{self.base_path}/{assignee.id}",
                json={"roles": {"global_roles": []}},
                expected_json=assignee.expected_api_response(
                    {"roles": {"global_roles": [], "repo_roles": []}}
                ),
            )

    async def test_update_revoke_roles_forbidden(self):
        # The current roles of the assignee are taken into account: revoking
        # a role requires to be able to grant it
        grantor = await self.inject_grantor(
            GRANTOR_PERMISSIONS, _global_roles("user_manager")
        )
        assignee = await self.inject_assignee(roles=_global_roles("admin"))
        async with grantor.client() as client:
            await client.assert_patch_forbidden(
                f"{self.base_path}/{assignee.id}",
                json={"roles": {"global_roles": []}},
            )

    async def test_update_roles_keeping_non_grantable_roles(
        self, repo_builder: RepoBuilder
    ):
        repo_1 = await repo_builder({})
        repo_2 = await repo_builder({})
        grantor = await self.inject_grantor(
            GRANTOR_PERMISSIONS,
            {
                "global_roles": ["user_manager"],
                "repo_roles": [{"repo_id": repo_1.id, "roles": ["log_reader"]}],
            },
        )
        assignee = await self.inject_assignee(
            roles={
                "global_roles": ["config_viewer"],
                "repo_roles": [{"repo_id": repo_2.id, "roles": ["log_writer"]}],
            }
        )
        # The roles of the assignee that the grantor cannot grant are kept as is
        update = {
            "global_roles": ["config_viewer", "user_manager"],
            "repo_roles": [
                {"repo_id": repo_1.id, "roles": ["log_reader"]},
                {"repo_id": repo_2.id, "roles": ["log_writer"]},
            ],
        }
        async with grantor.client() as client:
            resp = await client.assert_patch_ok(
                f"{self.base_path}/{assignee.id}", json={"roles": update}
            )
        assert resp.json()["roles"] == build_expected_roles(
            {
                "global_roles": ["config_viewer", "user_manager"],
                "repo_roles": [
                    {
                        "repo_id": repo_1.id,
                        "roles": ["log_reader"],
                        "readable_entities": None,
                    },
                    {
                        "repo_id": repo_2.id,
                        "roles": ["log_writer"],
                        "readable_entities": None,
                    },
                ],
            }
        )

    async def test_update_own_roles_forbidden(self):
        principal = await self.inject_assignee(
            GRANTOR_PERMISSIONS, _global_roles("admin")
        )
        async with principal.client() as client:
            await client.assert_patch_forbidden(
                f"{self.base_path}/{principal.id}",
                json={"roles": {"global_roles": ["config_viewer"]}},
            )
