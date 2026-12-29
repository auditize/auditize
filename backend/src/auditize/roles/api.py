from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from auditize.api.exception import error_responses
from auditize.api.models.page_pagination import PagePaginationParams
from auditize.auth.authorizer import Authenticated, RequireUser
from auditize.dependencies import get_db_session
from auditize.log.models import (
    LogEntityListParams,
    LogEntityListResponse,
    LogEntityResponse,
)
from auditize.log.service import LogService
from auditize.repo.service import get_repos
from auditize.roles.assertions import can_read_apikey, can_read_user, permissions_or
from auditize.roles.models import RoleRepoListResponse
from auditize.roles.service import get_grantable_repo_roles

router = APIRouter(
    responses=error_responses(status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
)


@router.get(
    "/roles/repos",
    summary="List repositories (for role assignment)",
    description=(
        "Returns all the repositories, whatever their status, with the roles that "
        "the authenticated user can grant on them.\n\n"
        "Requires the `user:read` or `apikey:read` permission."
    ),
    operation_id="list_role_repos",
    tags=["role", "internal"],
    response_model=RoleRepoListResponse,
)
async def list_role_repos(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    authorized: Annotated[
        Authenticated,
        Depends(RequireUser(permissions_or(can_read_user(), can_read_apikey()))),
    ],
    params: Annotated[PagePaginationParams, Query()],
):
    repos, page_info = await get_repos(
        session, None, page=params.page, page_size=params.page_size
    )
    return RoleRepoListResponse.build(
        [(repo, get_grantable_repo_roles(authorized.roles, repo.id)) for repo in repos],
        page_info,
    )


@router.get(
    "/roles/repos/{repo_id}/entities",
    summary="List repository entities (for role assignment)",
    description=(
        "Returns all the log entities of the repository.\n\n"
        "Requires the `user:read` or `apikey:read` permission."
    ),
    operation_id="list_role_repo_entities",
    tags=["role", "internal"],
    response_model=LogEntityListResponse,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def list_role_repo_entities(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[
        Authenticated,
        Depends(RequireUser(permissions_or(can_read_user(), can_read_apikey()))),
    ],
    repo_id: UUID,
    params: Annotated[LogEntityListParams, Query()],
):
    service = await LogService.for_config(session, repo_id)
    entities, pagination = await service.get_log_entities(
        authorized_entities=None,
        parent_entity_ref=params.parent_entity_ref,
        limit=params.limit,
        pagination_cursor=params.cursor,
    )
    return LogEntityListResponse.build(entities, pagination)


@router.get(
    "/roles/repos/{repo_id}/entities/{entity_ref}",
    summary="Get repository entity (for role assignment)",
    description=(
        "Returns a log entity of the repository given its ref.\n\n"
        "Requires the `user:read` or `apikey:read` permission."
    ),
    operation_id="get_role_repo_entity",
    tags=["role", "internal"],
    response_model=LogEntityResponse,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def get_role_repo_entity(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[
        Authenticated,
        Depends(RequireUser(permissions_or(can_read_user(), can_read_apikey()))),
    ],
    repo_id: UUID,
    entity_ref: Annotated[str, Path(description="Entity ref")],
):
    service = await LogService.for_config(session, repo_id)
    return await service.get_log_entity(entity_ref, None)
