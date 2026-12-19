from uuid import UUID

import pytest

from auditize.permissions2.service import build_permissions
from auditize.roles.models import RolesInput
from auditize.roles.service import build_roles

REPO_1 = UUID("8276de01-c6f2-4174-bbbf-cadb8e9832e6")
REPO_2 = UUID("4b3a4f91-8131-4d06-8edb-7d9d1353217b")
REPO_3 = UUID("14f27afe-902d-4176-8612-920bc59f95cb")


def _test_permissions(roles_data: dict, expected: dict):
    roles = build_roles(RolesInput.model_validate(roles_data))
    assert build_permissions(roles).model_dump() == expected


def test_no_roles():
    _test_permissions({}, {"global_permissions": [], "repo_permissions": []})


@pytest.mark.parametrize(
    "role,expected",
    [
        (
            "admin",
            [
                "apikey:read",
                "apikey:write",
                "log:read",
                "log:write",
                "repo:read",
                "repo:write",
                "user:read",
                "user:write",
            ],
        ),
        ("config_viewer", ["apikey:read", "repo:read", "user:read"]),
        ("repo_manager", ["repo:read", "repo:write"]),
        ("user_manager", ["user:read", "user:write"]),
        ("apikey_manager", ["apikey:read", "apikey:write"]),
        ("log_reader", ["log:read"]),
        ("log_writer", ["log:write"]),
    ],
)
def test_global_role(role: str, expected: list[str]):
    _test_permissions(
        {"global_roles": [role]},
        {"global_permissions": expected, "repo_permissions": []},
    )


def test_global_roles_combination():
    _test_permissions(
        {"global_roles": ["config_viewer", "repo_manager", "log_writer"]},
        {
            "global_permissions": [
                "apikey:read",
                "log:write",
                "repo:read",
                "repo:write",
                "user:read",
            ],
            "repo_permissions": [],
        },
    )


def test_repo_role_log_reader():
    _test_permissions(
        {"repo_roles": [{"repo_id": REPO_1, "roles": ["log_reader"]}]},
        {
            "global_permissions": [],
            "repo_permissions": [
                {
                    "repo_id": REPO_1,
                    "permissions": ["log:read"],
                    "readable_entities": None,
                }
            ],
        },
    )


def test_repo_role_log_writer():
    _test_permissions(
        {"repo_roles": [{"repo_id": REPO_1, "roles": ["log_writer"]}]},
        {
            "global_permissions": [],
            "repo_permissions": [
                {
                    "repo_id": REPO_1,
                    "permissions": ["log:write"],
                    "readable_entities": None,
                }
            ],
        },
    )


def test_repo_role_log_reader_partial():
    _test_permissions(
        {
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:2", "customer:1"],
                }
            ]
        },
        {
            "global_permissions": [],
            "repo_permissions": [
                {
                    "repo_id": REPO_1,
                    "permissions": ["log:read_partial"],
                    "readable_entities": ["customer:1", "customer:2"],
                }
            ],
        },
    )


def test_repo_roles_combination():
    _test_permissions(
        {
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial", "log_writer"],
                    "readable_entities": ["customer:1"],
                }
            ]
        },
        {
            "global_permissions": [],
            "repo_permissions": [
                {
                    "repo_id": REPO_1,
                    "permissions": ["log:read_partial", "log:write"],
                    "readable_entities": ["customer:1"],
                }
            ],
        },
    )


def test_several_repos():
    _test_permissions(
        {
            "repo_roles": [
                {"repo_id": REPO_1, "roles": ["log_reader"]},
                {"repo_id": REPO_2, "roles": ["log_writer", "log_reader"]},
                {
                    "repo_id": REPO_3,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1"],
                },
            ]
        },
        {
            "global_permissions": [],
            "repo_permissions": [
                {
                    "repo_id": REPO_3,
                    "permissions": ["log:read_partial"],
                    "readable_entities": ["customer:1"],
                },
                {
                    "repo_id": REPO_2,
                    "permissions": ["log:read", "log:write"],
                    "readable_entities": None,
                },
                {
                    "repo_id": REPO_1,
                    "permissions": ["log:read"],
                    "readable_entities": None,
                },
            ],
        },
    )


def test_global_and_repo_roles():
    _test_permissions(
        {
            "global_roles": ["log_writer", "user_manager"],
            "repo_roles": [{"repo_id": REPO_1, "roles": ["log_reader"]}],
        },
        {
            "global_permissions": ["log:write", "user:read", "user:write"],
            "repo_permissions": [
                {
                    "repo_id": REPO_1,
                    "permissions": ["log:read"],
                    "readable_entities": None,
                }
            ],
        },
    )


def _build_permissions(roles_data: dict):
    return build_permissions(build_roles(RolesInput.model_validate(roles_data)))


@pytest.mark.parametrize(
    "roles,expected",
    [
        ({}, set()),
        ({"global_roles": ["config_viewer"]}, set()),
        ({"global_roles": ["log_writer"]}, set()),
        ({"global_roles": ["admin"]}, None),
        ({"global_roles": ["log_reader"]}, None),
        ({"repo_roles": [{"repo_id": REPO_1, "roles": ["log_reader"]}]}, None),
        ({"repo_roles": [{"repo_id": REPO_1, "roles": ["log_writer"]}]}, set()),
        ({"repo_roles": [{"repo_id": REPO_2, "roles": ["log_reader"]}]}, set()),
        (
            {
                "repo_roles": [
                    {
                        "repo_id": REPO_1,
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
                        "repo_id": REPO_1,
                        "roles": ["log_reader_partial", "log_writer"],
                        "readable_entities": ["entity_A"],
                    }
                ]
            },
            {"entity_A"},
        ),
    ],
)
def test_get_repo_readable_entities(roles: dict, expected: set[str] | None):
    perms = _build_permissions(roles)
    assert perms.get_repo_readable_entities(REPO_1) == expected


def test_get_repo_permissions():
    perms = _build_permissions(
        {"repo_roles": [{"repo_id": REPO_1, "roles": ["log_reader"]}]}
    )
    assert perms.get_repo_permissions(REPO_1).model_dump() == {
        "repo_id": REPO_1,
        "permissions": ["log:read"],
        "readable_entities": None,
    }
    assert perms.get_repo_permissions(REPO_2) is None
