from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from auditize.api.exception import error_responses
from auditize.apikey.models import AccessTokenRequest, AccessTokenResponse
from auditize.auth.authorizer import (
    Authenticated,
    RequireApikey,
    RequireUser,
)
from auditize.auth.constants import ACCESS_TOKEN_PREFIX
from auditize.auth.jwt import generate_access_token, generate_session_token
from auditize.config import get_config
from auditize.dependencies import get_db_session
from auditize.exceptions import NotFoundError, ValidationError
from auditize.permissions.models import PermissionsInput
from auditize.permissions.service import authorize_grant
from auditize.repo.service import get_repo
from auditize.roles.models import RolesInput
from auditize.roles.service import authorize_roles_grant
from auditize.user import service
from auditize.user.models import (
    UserAuthenticationRequest,
    UserMeResponse,
    UserMeResponse2,
)

router = APIRouter()


@router.post(
    "/auth/user/login",
    summary="User login",
    operation_id="user_login",
    tags=["auth", "internal"],
    status_code=status.HTTP_200_OK,
    response_model=UserMeResponse,
    responses=error_responses(
        status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED
    ),
)
async def login_user(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    request: UserAuthenticationRequest,
    response: Response,
):
    config = get_config()
    user = await service.authenticate_user(session, request.email, request.password)
    token, expires_at = generate_session_token(user.email)

    response.set_cookie(
        "session",
        token,
        expires=expires_at,
        httponly=True,
        samesite="strict",
        secure=config.cookie_secure,
    )

    return UserMeResponse.from_user(user)


# TODO: temporary endpoint name: once the frontend is migrated to roles, this
# endpoint replaces the legacy one and loses its "2" suffix
@router.post(
    "/auth/user/login2",
    summary="User login (v2)",
    operation_id="user_login2",
    tags=["auth", "internal"],
    status_code=status.HTTP_200_OK,
    response_model=UserMeResponse2,
    responses=error_responses(
        status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED
    ),
)
async def login_user2(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    request: UserAuthenticationRequest,
    response: Response,
):
    config = get_config()
    user = await service.authenticate_user(session, request.email, request.password)
    token, expires_at = generate_session_token(user.email)

    response.set_cookie(
        "session",
        token,
        expires=expires_at,
        httponly=True,
        samesite="strict",
        secure=config.cookie_secure,
    )

    return UserMeResponse2.from_user(user)


@router.post(
    "/auth/user/logout",
    summary="User logout",
    operation_id="user_logout",
    tags=["auth", "internal"],
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(status.HTTP_401_UNAUTHORIZED),
)
async def logout_user(
    _: Annotated[Authenticated, Depends(RequireUser())], response: Response
):
    config = get_config()
    response.delete_cookie(
        "session", httponly=True, samesite="strict", secure=config.cookie_secure
    )


async def _validate_permissions(session: AsyncSession, permissions: PermissionsInput):
    for repo in permissions.logs.repos:
        try:
            await get_repo(session, repo.repo_id)
        except NotFoundError as exc:
            raise ValidationError(f"Repo {repo.repo_id} does not exist") from exc


async def _validate_roles(session: AsyncSession, roles: RolesInput):
    if roles.repo_roles:
        for repo_roles in roles.repo_roles:
            try:
                await get_repo(session, repo_roles.repo_id)
            except NotFoundError as exc:
                raise ValidationError(("error.unknown_repo_in_roles",)) from exc


@router.post(
    "/auth/access-token",
    summary="Generate access token",
    operation_id="generate_access_token",
    tags=["auth"],
    status_code=status.HTTP_200_OK,
    response_model=AccessTokenResponse,
    responses=error_responses(status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
)
async def auth_access_token(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    authorized: Annotated[Authenticated, Depends(RequireApikey())],
    request: AccessTokenRequest,
):
    await _validate_permissions(session, request.permissions)
    await _validate_roles(session, request.roles)
    authorize_grant(authorized.permissions, request.permissions)
    authorize_roles_grant(authorized.roles, None, request.roles)
    access_token, expires_at = generate_access_token(
        authorized.apikey.id, request.permissions, request.roles
    )

    return AccessTokenResponse(
        access_token=ACCESS_TOKEN_PREFIX + access_token, expires_at=expires_at
    )
