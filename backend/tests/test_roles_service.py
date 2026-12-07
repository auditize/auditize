from uuid import UUID

from auditize.roles.models import RolesInput
from auditize.roles.service import build_roles, build_roles_output, update_roles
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
