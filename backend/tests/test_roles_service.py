from uuid import UUID

import pytest

from auditize.exceptions import PermissionDenied
from auditize.roles.models import RolesInput
from auditize.roles.service import (
    authorize_no_higher_roles,
    authorize_roles_grant,
    build_permissions,
    build_roles,
    build_roles_output,
    update_roles,
)
from auditize.roles.sql_models import Roles

REPO_1 = UUID("8276de01-c6f2-4174-bbbf-cadb8e9832e6")
REPO_2 = UUID("4b3a4f91-8131-4d06-8edb-7d9d1353217b")
REPO_3 = UUID("14f27afe-902d-4176-8612-920bc59f95cb")


def _build_roles_from_dict(input: dict) -> Roles:
    return build_roles(RolesInput.model_validate(input))


def _test_normalization_roles(input: dict, expected: dict):
    assert build_roles_output(_build_roles_from_dict(input)).model_dump() == expected


def _test_update_roles(current: dict, update: dict, expected: dict):
    roles = _build_roles_from_dict(current)
    update_roles(roles, RolesInput.model_validate(update))
    assert build_roles_output(roles).model_dump() == expected


def test_normalization_admin():
    _test_normalization_roles(
        {
            "global_roles": ["log_reader", "admin", "config_viewer"],
            "repo_roles": [{"repo_id": REPO_1, "roles": ["log_writer"]}],
        },
        {"global_roles": ["admin"], "repo_roles": []},
    )


def test_normalization_global_log_reader():
    _test_normalization_roles(
        {
            "global_roles": ["log_reader"],
            "repo_roles": [
                {"repo_id": REPO_1, "roles": ["log_reader", "log_writer"]},
                {
                    "repo_id": REPO_2,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1"],
                },
            ],
        },
        {
            "global_roles": ["log_reader"],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                },
            ],
        },
    )


def test_normalization_global_log_writer():
    _test_normalization_roles(
        {
            "global_roles": ["log_writer"],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial", "log_writer"],
                    "readable_entities": ["customer:1"],
                },
                {"repo_id": REPO_2, "roles": ["log_writer"]},
            ],
        },
        {
            "global_roles": ["log_writer"],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1"],
                },
            ],
        },
    )


def test_normalization_global_log_reader_and_writer():
    _test_normalization_roles(
        {
            "global_roles": ["log_writer", "log_reader"],
            "repo_roles": [
                {"repo_id": REPO_1, "roles": ["log_reader", "log_writer"]},
                {
                    "repo_id": REPO_2,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1"],
                },
            ],
        },
        {"global_roles": ["log_reader", "log_writer"], "repo_roles": []},
    )


def test_normalization_repo_log_reader_and_log_reader_partial():
    _test_normalization_roles(
        {
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial", "log_reader"],
                    "readable_entities": ["customer:1"],
                }
            ]
        },
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader"],
                    "readable_entities": None,
                }
            ],
        },
    )


def test_normalization_duplicated_global_roles():
    _test_normalization_roles(
        {"global_roles": ["log_reader", "config_viewer", "log_reader"]},
        {"global_roles": ["config_viewer", "log_reader"], "repo_roles": []},
    )


def test_normalization_duplicated_repo_roles():
    _test_normalization_roles(
        {"repo_roles": [{"repo_id": REPO_1, "roles": ["log_writer", "log_writer"]}]},
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                }
            ],
        },
    )


def test_normalization_empty_repo_roles():
    _test_normalization_roles(
        {
            "repo_roles": [
                {"repo_id": REPO_1, "roles": []},
                {"repo_id": REPO_2, "roles": ["log_writer"]},
            ]
        },
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_2,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                }
            ],
        },
    )


def test_normalization_duplicated_repo():
    # The last entry of a repository wins (no merge)
    _test_normalization_roles(
        {
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1"],
                },
                {"repo_id": REPO_2, "roles": ["log_reader"]},
                {"repo_id": REPO_1, "roles": ["log_writer"]},
            ]
        },
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_2,
                    "roles": ["log_reader"],
                    "readable_entities": None,
                },
                {
                    "repo_id": REPO_1,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                },
            ],
        },
    )


def test_normalization_log_reader_partial_without_readable_entities():
    _test_normalization_roles(
        {
            "repo_roles": [
                # readable_entities missing
                {"repo_id": REPO_1, "roles": ["log_reader_partial"]},
                # readable_entities null
                {
                    "repo_id": REPO_2,
                    "roles": ["log_reader_partial"],
                    "readable_entities": None,
                },
                # readable_entities empty, with another role kept
                {
                    "repo_id": REPO_3,
                    "roles": ["log_reader_partial", "log_writer"],
                    "readable_entities": [],
                },
            ]
        },
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_3,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                }
            ],
        },
    )


def test_normalization_duplicated_readable_entities():
    _test_normalization_roles(
        {
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1", "customer:2", "customer:1"],
                }
            ]
        },
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1", "customer:2"],
                }
            ],
        },
    )


def test_normalization_readable_entities_without_log_reader_partial():
    _test_normalization_roles(
        {
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader"],
                    "readable_entities": ["customer:1"],
                },
                {
                    "repo_id": REPO_2,
                    "roles": ["log_writer"],
                    "readable_entities": [],
                },
            ]
        },
        {
            "global_roles": [],
            "repo_roles": [
                {
                    "repo_id": REPO_2,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                },
                {
                    "repo_id": REPO_1,
                    "roles": ["log_reader"],
                    "readable_entities": None,
                },
            ],
        },
    )


def test_update_roles_normalization_global_log_reader():
    # The normalization applies to the resulting roles: setting the global
    # log_reader role removes the existing log reading roles on repositories
    _test_update_roles(
        {
            "repo_roles": [
                {"repo_id": REPO_1, "roles": ["log_reader", "log_writer"]},
                {
                    "repo_id": REPO_2,
                    "roles": ["log_reader_partial"],
                    "readable_entities": ["customer:1"],
                },
            ],
        },
        {"global_roles": ["log_reader"]},
        {
            "global_roles": ["log_reader"],
            "repo_roles": [
                {
                    "repo_id": REPO_1,
                    "roles": ["log_writer"],
                    "readable_entities": None,
                },
            ],
        },
    )


def test_update_roles_normalization_admin():
    _test_update_roles(
        {
            "global_roles": ["config_viewer"],
            "repo_roles": [{"repo_id": REPO_1, "roles": ["log_writer"]}],
        },
        {"global_roles": ["admin", "config_viewer"]},
        {"global_roles": ["admin"], "repo_roles": []},
    )


def _repo_roles(repo_id: UUID, *roles: str, readable_entities=None) -> dict:
    return {
        "repo_roles": [
            _repo_roles_entry(repo_id, *roles, readable_entities=readable_entities)
        ]
    }


def _repo_roles_entry(repo_id: UUID, *roles: str, readable_entities=None) -> dict:
    return {
        "repo_id": repo_id,
        "roles": list(roles),
        "readable_entities": readable_entities,
    }


_LOG_READER_PARTIAL_ENTITIES = ["customer:1"]

_REPO_1_LOG_READER_PARTIAL_ROLE = _repo_roles(
    REPO_1, "log_reader_partial", readable_entities=_LOG_READER_PARTIAL_ENTITIES
)

# (grantor roles, granted roles)
_ALLOWED_GRANT_CASES = [
    # admin can grant anything
    ({"global_roles": ["admin"]}, {"global_roles": ["admin"]}),
    ({"global_roles": ["admin"]}, {"global_roles": ["user_manager"]}),
    ({"global_roles": ["admin"]}, _repo_roles(REPO_1, "log_reader", "log_writer")),
    # global roles can be granted when held globally
    ({"global_roles": ["user_manager"]}, {"global_roles": ["user_manager"]}),
    ({"global_roles": ["log_reader"]}, {"global_roles": ["log_reader"]}),
    # repo log_reader
    ({"global_roles": ["log_reader"]}, _repo_roles(REPO_1, "log_reader")),
    (_repo_roles(REPO_1, "log_reader"), _repo_roles(REPO_1, "log_reader")),
    # repo log_reader_partial
    ({"global_roles": ["log_reader"]}, _REPO_1_LOG_READER_PARTIAL_ROLE),
    (_repo_roles(REPO_1, "log_reader"), _REPO_1_LOG_READER_PARTIAL_ROLE),
    # repo log_writer
    ({"global_roles": ["log_writer"]}, _repo_roles(REPO_1, "log_writer")),
    (_repo_roles(REPO_1, "log_writer"), _repo_roles(REPO_1, "log_writer")),
]

# (grantor roles, granted roles)
_FORBIDDEN_GRANT_CASES = [
    # global roles can only be granted when held globally
    ({"global_roles": ["user_manager"]}, {"global_roles": ["config_viewer"]}),
    ({"global_roles": ["user_manager"]}, {"global_roles": ["admin"]}),
    ({"global_roles": ["log_writer"]}, {"global_roles": ["log_reader"]}),
    (_repo_roles(REPO_1, "log_reader"), {"global_roles": ["log_reader"]}),
    (_repo_roles(REPO_1, "log_writer"), {"global_roles": ["log_writer"]}),
    # repo log_reader
    (_repo_roles(REPO_2, "log_reader"), _repo_roles(REPO_1, "log_reader")),
    (_REPO_1_LOG_READER_PARTIAL_ROLE, _repo_roles(REPO_1, "log_reader")),
    ({"global_roles": ["log_writer"]}, _repo_roles(REPO_1, "log_reader")),
    (_repo_roles(REPO_1, "log_writer"), _repo_roles(REPO_1, "log_reader")),
    # repo log_reader_partial
    (_repo_roles(REPO_2, "log_reader"), _REPO_1_LOG_READER_PARTIAL_ROLE),
    (_REPO_1_LOG_READER_PARTIAL_ROLE, _REPO_1_LOG_READER_PARTIAL_ROLE),
    (_repo_roles(REPO_1, "log_writer"), _REPO_1_LOG_READER_PARTIAL_ROLE),
    # repo log_writer
    (_repo_roles(REPO_2, "log_writer"), _repo_roles(REPO_1, "log_writer")),
    ({"global_roles": ["log_reader"]}, _repo_roles(REPO_1, "log_writer")),
    (_repo_roles(REPO_1, "log_reader"), _repo_roles(REPO_1, "log_writer")),
    # no roles
    ({}, {"global_roles": ["config_viewer"]}),
    ({}, _repo_roles(REPO_1, "log_reader")),
]


@pytest.mark.parametrize("grantor, granted", _ALLOWED_GRANT_CASES)
def test_authorize_roles_grant(grantor: dict, granted: dict):
    grantor_roles = _build_roles_from_dict(grantor)
    granted_input = RolesInput.model_validate(granted)
    authorize_roles_grant(grantor_roles, None, granted_input)
    authorize_roles_grant(grantor_roles, _build_roles_from_dict({}), granted_input)


@pytest.mark.parametrize("grantor, granted", _FORBIDDEN_GRANT_CASES)
def test_authorize_roles_grant_forbidden(grantor: dict, granted: dict):
    grantor_roles = _build_roles_from_dict(grantor)
    granted_input = RolesInput.model_validate(granted)
    with pytest.raises(PermissionDenied):
        authorize_roles_grant(grantor_roles, None, granted_input)
    with pytest.raises(PermissionDenied):
        authorize_roles_grant(grantor_roles, _build_roles_from_dict({}), granted_input)


# NB: revoking a role is subject to the same rules as granting it


@pytest.mark.parametrize("grantor, revoked", _ALLOWED_GRANT_CASES)
def test_authorize_roles_revoke(grantor: dict, revoked: dict):
    authorize_roles_grant(
        _build_roles_from_dict(grantor),
        _build_roles_from_dict(revoked),
        RolesInput(global_roles=[], repo_roles=[]),
    )


@pytest.mark.parametrize("grantor, revoked", _FORBIDDEN_GRANT_CASES)
def test_authorize_roles_revoke_forbidden(grantor: dict, revoked: dict):
    with pytest.raises(PermissionDenied):
        authorize_roles_grant(
            _build_roles_from_dict(grantor),
            _build_roles_from_dict(revoked),
            RolesInput(global_roles=[], repo_roles=[]),
        )


@pytest.mark.parametrize("grantor, target", _ALLOWED_GRANT_CASES)
def test_authorize_no_higher_roles(grantor: dict, target: dict):
    authorize_no_higher_roles(
        _build_roles_from_dict(grantor), _build_roles_from_dict(target)
    )


@pytest.mark.parametrize("grantor, target", _FORBIDDEN_GRANT_CASES)
def test_authorize_no_higher_roles_forbidden(grantor: dict, target: dict):
    with pytest.raises(PermissionDenied):
        authorize_no_higher_roles(
            _build_roles_from_dict(grantor), _build_roles_from_dict(target)
        )


@pytest.mark.parametrize("grantor, target", _ALLOWED_GRANT_CASES)
def test_authorize_no_higher_roles_with_roles_input(grantor: dict, target: dict):
    authorize_no_higher_roles(
        _build_roles_from_dict(grantor), RolesInput.model_validate(target)
    )


@pytest.mark.parametrize("grantor, target", _FORBIDDEN_GRANT_CASES)
def test_authorize_no_higher_roles_with_roles_input_forbidden(
    grantor: dict, target: dict
):
    with pytest.raises(PermissionDenied):
        authorize_no_higher_roles(
            _build_roles_from_dict(grantor), RolesInput.model_validate(target)
        )


@pytest.mark.parametrize(
    "input",
    [
        None,
        {},
        {"global_roles": None},
        {"global_roles": None, "repo_roles": None},
    ],
)
def test_authorize_roles_grant_no_roles(input: dict | None):
    # Not touching the roles is always allowed
    authorize_roles_grant(
        _build_roles_from_dict({}),
        _build_roles_from_dict({"global_roles": ["admin"]}),
        RolesInput.model_validate(input) if input is not None else None,
    )


def test_authorize_roles_grant_keep_non_grantable_roles():
    # The non-grantable roles of the assignee can be kept as is
    grantor_roles = _build_roles_from_dict(
        {"global_roles": ["user_manager"], **_repo_roles(REPO_1, "log_reader")}
    )
    current = _build_roles_from_dict(
        {
            "global_roles": ["config_viewer"],
            "repo_roles": [
                _repo_roles_entry(REPO_2, "log_writer"),
                _repo_roles_entry(
                    REPO_3,
                    "log_reader_partial",
                    readable_entities=_LOG_READER_PARTIAL_ENTITIES,
                ),
            ],
        }
    )
    authorize_roles_grant(
        grantor_roles,
        current,
        RolesInput.model_validate(
            {
                "global_roles": ["config_viewer", "user_manager"],
                "repo_roles": [
                    _repo_roles_entry(REPO_1, "log_reader"),
                    _repo_roles_entry(REPO_2, "log_writer"),
                    _repo_roles_entry(
                        REPO_3,
                        "log_reader_partial",
                        readable_entities=_LOG_READER_PARTIAL_ENTITIES,
                    ),
                ],
            }
        ),
    )
    # A partial update keeps the omitted roles as is
    authorize_roles_grant(
        grantor_roles,
        current,
        RolesInput.model_validate({"global_roles": ["config_viewer", "user_manager"]}),
    )


def test_authorize_roles_grant_update_readable_entities():
    current = _build_roles_from_dict(
        _repo_roles(REPO_1, "log_reader_partial", readable_entities=["customer:1"])
    )
    update = RolesInput.model_validate(
        _repo_roles(
            REPO_1,
            "log_reader_partial",
            readable_entities=["customer:1", "customer:2"],
        )
    )

    # Changing the readable entities requires the log_reader role
    with pytest.raises(PermissionDenied):
        authorize_roles_grant(
            _build_roles_from_dict(
                _repo_roles(
                    REPO_1, "log_reader_partial", readable_entities=["customer:1"]
                )
            ),
            current,
            update,
        )
    authorize_roles_grant(
        _build_roles_from_dict(_repo_roles(REPO_1, "log_reader")), current, update
    )


def test_authorize_roles_grant_normalized_roles():
    # The authorization applies to the normalized roles: granting the global
    # log_reader role removes the repo log reading roles, which is allowed
    # since the global log_reader role covers them
    authorize_roles_grant(
        _build_roles_from_dict({"global_roles": ["log_reader"]}),
        _build_roles_from_dict(_repo_roles(REPO_1, "log_reader")),
        RolesInput.model_validate({"global_roles": ["log_reader"]}),
    )
    # ... and the repo log_writer role, left untouched by the normalization,
    # does not need to be grantable
    authorize_roles_grant(
        _build_roles_from_dict({"global_roles": ["log_reader"]}),
        _build_roles_from_dict(_repo_roles(REPO_1, "log_reader", "log_writer")),
        RolesInput.model_validate({"global_roles": ["log_reader"]}),
    )


def _test_roles_permissions_conversion(roles: dict, expected: list[str]):
    assert build_permissions(_build_roles_from_dict(roles)).model_dump() == {
        "global_permissions": expected
    }


def test_build_permissions_no_roles():
    _test_roles_permissions_conversion({}, [])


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
def test_build_permissions_global_role(role: str, expected: list[str]):
    _test_roles_permissions_conversion({"global_roles": [role]}, expected)


def test_build_permissions_global_roles_combination():
    _test_roles_permissions_conversion(
        {"global_roles": ["config_viewer", "repo_manager", "log_writer"]},
        ["apikey:read", "log:write", "repo:read", "repo:write", "user:read"],
    )


@pytest.mark.parametrize(
    "repo_roles,expected",
    [
        ({"roles": ["log_reader"]}, ["log:read_partial"]),
        (
            {"roles": ["log_reader_partial"], "readable_entities": ["customer:1"]},
            ["log:read_partial"],
        ),
        ({"roles": ["log_writer"]}, ["log:write_partial"]),
        (
            {"roles": ["log_reader", "log_writer"]},
            ["log:read_partial", "log:write_partial"],
        ),
        (
            {
                "roles": ["log_reader_partial", "log_writer"],
                "readable_entities": ["customer:1"],
            },
            ["log:read_partial", "log:write_partial"],
        ),
    ],
)
def test_build_permissions_repo_roles(repo_roles: dict, expected: list[str]):
    _test_roles_permissions_conversion(
        {"repo_roles": [{"repo_id": REPO_1, **repo_roles}]},
        expected,
    )


def test_build_permissions_several_repos():
    _test_roles_permissions_conversion(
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
        ["log:read_partial", "log:write_partial"],
    )


def test_build_permissions_global_and_repo_roles():
    _test_roles_permissions_conversion(
        {
            "global_roles": ["log_reader", "user_manager"],
            "repo_roles": [{"repo_id": REPO_1, "roles": ["log_writer"]}],
        },
        ["log:read", "log:write_partial", "user:read", "user:write"],
    )


def test_build_permissions_global_role_supersedes_repo_roles():
    # The normalization removes the repo roles included in the global roles,
    # log:read and log:read_partial (or log:write and log:write_partial)
    # therefore never coexist
    _test_roles_permissions_conversion(
        {
            "global_roles": ["log_reader", "log_writer"],
            "repo_roles": [{"repo_id": REPO_1, "roles": ["log_reader", "log_writer"]}],
        },
        ["log:read", "log:write"],
    )
