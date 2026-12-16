import time
import uuid

import pytest
from icecream import ic

from auditize.auth.jwt import (
    generate_access_token,
    generate_session_token,
    get_access_token_data,
    get_user_email_from_session_token,
)
from auditize.permissions.models import (
    ManagementPermissionsInput,
    Permissions,
    PermissionsInput,
    ReadWritePermissionsInput,
)
from auditize.roles.models import RolesInput


async def test_user_session_token():
    email = "john.doe@example.net"
    now = int(time.time())

    token, expires_at = generate_session_token(email)
    ic(token, expires_at)

    assert expires_at.timestamp() > now
    actual_email = get_user_email_from_session_token(token)
    assert actual_email == email


async def test_access_token():
    apikey_id = uuid.uuid4()
    now = int(time.time())

    token, expires_at = generate_access_token(
        apikey_id,
        PermissionsInput(
            management=ManagementPermissionsInput(
                repos=ReadWritePermissionsInput(read=True)
            )
        ),
        RolesInput.model_validate(
            {
                # NB: log_reader is removed by the normalization (admin includes it)
                "global_roles": ["admin", "log_reader"],
            }
        ),
    )
    ic(token, expires_at)

    assert expires_at.timestamp() > now
    actual_apikey_id, actual_permissions, actual_roles = get_access_token_data(token)
    assert actual_apikey_id == apikey_id
    assert actual_permissions == PermissionsInput(
        management=ManagementPermissionsInput(
            repos=ReadWritePermissionsInput(read=True)
        )
    )
    assert actual_roles == RolesInput(global_roles=["admin"], repo_roles=[])


async def test_access_token_with_repo_roles():
    apikey_id = uuid.uuid4()
    repo_id = uuid.uuid4()
    roles = RolesInput.model_validate(
        {
            "repo_roles": [
                {
                    "repo_id": str(repo_id),
                    "roles": ["log_reader_partial", "log_writer"],
                    "readable_entities": ["customer:123"],
                }
            ]
        }
    )

    token, _ = generate_access_token(apikey_id, PermissionsInput(), roles)

    _, _, actual_roles = get_access_token_data(token)
    assert actual_roles.global_roles == []
    assert len(actual_roles.repo_roles) == 1
    assert actual_roles.repo_roles[0].repo_id == repo_id
    assert set(actual_roles.repo_roles[0].roles) == {"log_reader_partial", "log_writer"}
    assert actual_roles.repo_roles[0].readable_entities == ["customer:123"]
