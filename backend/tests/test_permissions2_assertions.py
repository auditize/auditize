from uuid import UUID

import pytest

from auditize.permissions2.assertions import (
    can_read_apikey,
    can_read_logs_from_all_repos,
    can_read_logs_from_any_repo,
    can_read_logs_from_repo,
    can_read_repo,
    can_read_user,
    can_write_apikey,
    can_write_logs_to_all_repos,
    can_write_logs_to_repo,
    can_write_repo,
    can_write_user,
    permissions_and,
    permissions_or,
)
from auditize.permissions2.service import build_permissions
from auditize.roles.models import RolesInput
from auditize.roles.service import build_roles

REPO_1 = UUID("8276de01-c6f2-4174-bbbf-cadb8e9832e6")
REPO_2 = UUID("4b3a4f91-8131-4d06-8edb-7d9d1353217b")


def assert_permission(roles, assertions, result):
    perms = build_permissions(build_roles(RolesInput.model_validate(roles)))
    for assertion in assertions:
        assert assertion(perms) is result


def assert_authorized(roles, *assertions):
    assert_permission(roles, assertions, True)


def assert_unauthorized(roles, *assertions):
    assert_permission(roles, assertions, False)


def test_permission_assertions_as_admin():
    assert_authorized(
        {"global_roles": ["admin"]},
        can_read_logs_from_all_repos(),
        can_read_logs_from_any_repo(),
        can_read_logs_from_repo(REPO_1),
        can_read_logs_from_repo(REPO_1, on_all_entities=True),
        can_write_logs_to_all_repos(),
        can_write_logs_to_repo(REPO_2),
        can_read_repo(),
        can_write_repo(),
        can_read_user(),
        can_write_user(),
        can_read_apikey(),
        can_write_apikey(),
    )


def test_permission_assertions_as_no_role():
    assert_unauthorized(
        {},
        can_read_logs_from_all_repos(),
        can_read_logs_from_any_repo(),
        can_read_logs_from_repo(REPO_1),
        can_read_logs_from_repo(REPO_1, on_all_entities=True),
        can_write_logs_to_all_repos(),
        can_write_logs_to_repo(REPO_2),
        can_read_repo(),
        can_write_repo(),
        can_read_user(),
        can_write_user(),
        can_read_apikey(),
        can_write_apikey(),
    )


def test_permission_assertions_on_logs_as_global_roles():
    reader = {"global_roles": ["log_reader"]}
    assert_authorized(
        reader,
        can_read_logs_from_repo(REPO_1),
        can_read_logs_from_repo(REPO_1, on_all_entities=True),
        can_read_logs_from_all_repos(),
        can_read_logs_from_any_repo(),
    )
    assert_unauthorized(
        reader,
        can_write_logs_to_repo(REPO_1),
        can_write_logs_to_all_repos(),
    )

    writer = {"global_roles": ["log_writer"]}
    assert_authorized(
        writer,
        can_write_logs_to_repo(REPO_1),
        can_write_logs_to_all_repos(),
    )
    assert_unauthorized(
        writer,
        can_read_logs_from_repo(REPO_1),
        can_read_logs_from_all_repos(),
        can_read_logs_from_any_repo(),
    )


def test_permission_assertions_on_logs_as_repo_roles():
    roles = {
        "repo_roles": [
            {"repo_id": REPO_1, "roles": ["log_reader"]},
            {"repo_id": REPO_2, "roles": ["log_writer"]},
        ]
    }
    assert_authorized(
        roles,
        can_read_logs_from_repo(REPO_1),
        can_read_logs_from_repo(REPO_1, on_all_entities=True),
        can_read_logs_from_any_repo(),
        can_write_logs_to_repo(REPO_2),
    )
    assert_unauthorized(
        roles,
        can_write_logs_to_repo(REPO_1),
        can_read_logs_from_repo(REPO_2),
        can_read_logs_from_all_repos(),
        can_write_logs_to_all_repos(),
    )


def test_permission_assertions_on_logs_as_partial_reader():
    roles = {
        "repo_roles": [
            {
                "repo_id": REPO_1,
                "roles": ["log_reader_partial"],
                "readable_entities": ["customer:1"],
            }
        ]
    }
    assert_authorized(
        roles,
        can_read_logs_from_repo(REPO_1),
        can_read_logs_from_any_repo(),
    )
    assert_unauthorized(
        roles,
        can_read_logs_from_repo(REPO_1, on_all_entities=True),
        can_read_logs_from_repo(REPO_2),
        can_read_logs_from_all_repos(),
        can_write_logs_to_repo(REPO_1),
    )


@pytest.mark.parametrize(
    "role,authorized,unauthorized",
    [
        (
            "config_viewer",
            [can_read_repo(), can_read_user(), can_read_apikey()],
            [can_write_repo(), can_write_user(), can_write_apikey()],
        ),
        (
            "repo_manager",
            [can_read_repo(), can_write_repo()],
            [can_read_user(), can_write_user(), can_read_apikey(), can_write_apikey()],
        ),
        (
            "user_manager",
            [can_read_user(), can_write_user()],
            [can_read_repo(), can_write_repo(), can_read_apikey(), can_write_apikey()],
        ),
        (
            "apikey_manager",
            [can_read_apikey(), can_write_apikey()],
            [can_read_repo(), can_write_repo(), can_read_user(), can_write_user()],
        ),
    ],
)
def test_permission_assertions_on_management(role, authorized, unauthorized):
    roles = {"global_roles": [role]}
    assert_authorized(roles, *authorized)
    assert_unauthorized(
        roles,
        *unauthorized,
        can_read_logs_from_any_repo(),
        can_write_logs_to_all_repos(),
    )


def test_permissions_or():
    assertion = permissions_or(
        can_read_logs_from_repo(REPO_1), can_write_logs_to_repo(REPO_1)
    )
    assert_authorized({"global_roles": ["log_reader"]}, assertion)
    assert_authorized({"global_roles": ["log_writer"]}, assertion)
    assert_unauthorized({}, assertion)


def test_permissions_and():
    assertion = permissions_and(
        can_read_logs_from_repo(REPO_1), can_write_logs_to_repo(REPO_1)
    )
    assert_unauthorized({"global_roles": ["log_reader"]}, assertion)
    assert_unauthorized({"global_roles": ["log_writer"]}, assertion)
    assert_authorized({"global_roles": ["log_reader", "log_writer"]}, assertion)
