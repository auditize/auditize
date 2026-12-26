from enum import Enum
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from auditize.api.exception import error_responses
from auditize.apikey.models import ApikeyUpdate
from auditize.apikey.service import update_apikey
from auditize.auth.authorizer import (
    Authenticated,
    Require,
    RequireLogReadPermission,
    RequireUser,
)
from auditize.dependencies import get_db_session
from auditize.i18n.lang import Lang
from auditize.log.models import (
    LogEntityListParams,
    LogEntityListResponse,
    LogEntityResponse,
)
from auditize.log.service import LogService
from auditize.log_i18n_profile.models import LogLabels
from auditize.repo import service
from auditize.repo.models import (
    RepoCreate,
    RepoIncludeOptions,
    RepoListParams,
    RepoListResponse,
    RepoResponse,
    RepoStats,
    RepoStatus,
    RepoUpdate,
    RepoWithStatsResponse,
    UserRepoListParams,
    UserRepoListResponse,
    UserRepoListResponse2,
    UserRepoPermissions,
    UserRepoPermissions2,
)
from auditize.roles.assertions import (
    can_read_apikey,
    can_read_logs_from_all_repos,
    can_read_logs_from_repo,
    can_read_repo,
    can_read_user,
    can_write_logs_to_all_repos,
    can_write_logs_to_repo,
    can_write_repo,
    permissions_and,
    permissions_or,
)
from auditize.roles.models import RepoPermission, RepoRole
from auditize.roles.service import build_repo_roles_grant
from auditize.user.models import UserUpdate
from auditize.user.service import update_user

router = APIRouter(
    responses=error_responses(status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
)


@router.post(
    "/repos",
    summary="Create log repository",
    description="Requires `repo:write` permission.",
    operation_id="create_repo",
    tags=["repo"],
    status_code=status.HTTP_201_CREATED,
    response_model=RepoResponse,
    responses=error_responses(status.HTTP_400_BAD_REQUEST, status.HTTP_409_CONFLICT),
)
async def create_repo(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    authorized: Annotated[Authenticated, Depends(Require(can_write_repo()))],
    repo_create: RepoCreate,
):
    repo = await service.create_repo(session, repo_create)

    # Ensure that authorized will be able to read & write the logs of the repo
    # they created
    if not authorized.comply(
        permissions_and(can_read_logs_from_all_repos(), can_write_logs_to_all_repos())
    ):
        grant_rw_on_repo_logs = build_repo_roles_grant(
            authorized.roles, repo.id, [RepoRole.LOG_READER, RepoRole.LOG_WRITER]
        )
        if authorized.apikey:
            await update_apikey(
                session,
                authorized.apikey.id,
                ApikeyUpdate(roles=grant_rw_on_repo_logs),
            )
        if authorized.user:
            await update_user(
                session,
                authorized.user.id,
                UserUpdate(roles=grant_rw_on_repo_logs),
            )
    return repo


@router.patch(
    "/repos/{repo_id}",
    summary="Update log repository",
    description="Requires `repo:write` permission.",
    operation_id="update_repo",
    tags=["repo"],
    status_code=status.HTTP_200_OK,
    response_model=RepoResponse,
    responses=error_responses(
        status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND, status.HTTP_409_CONFLICT
    ),
)
async def update_repo(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[Authenticated, Depends(Require(can_write_repo()))],
    repo_id: UUID,
    update: RepoUpdate,
):
    return await service.update_repo(session, repo_id, update)


async def _handle_repo_include_options(
    session: AsyncSession, repo_read: RepoResponse, include: list[RepoIncludeOptions]
):
    if RepoIncludeOptions.STATS in include:
        stats = await service.get_repo_stats(session, repo_read.id)
        repo_read.stats = RepoStats.model_validate(stats.model_dump())


@router.get(
    "/repos/{repo_id}",
    summary="Get log repository",
    description="Requires `repo:read` permission.",
    tags=["repo"],
    response_model=RepoWithStatsResponse,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def get_repo(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[Authenticated, Depends(Require(can_read_repo()))],
    repo_id: UUID,
    include: Annotated[list[RepoIncludeOptions], Query()] = (),
):
    repo = await service.get_repo(session, repo_id)
    response = RepoWithStatsResponse.from_repo(repo)
    await _handle_repo_include_options(session, response, include)
    return response


@router.get(
    "/repos/{repo_id}/translation",
    summary="Get log repository translation for the authenticated user",
    description="Requires `log:read` permission.",
    operation_id="get_repo_translation_for_user",
    tags=["repo", "internal"],
    response_model=LogLabels,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def get_repo_translation_for_user(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    authorized: Annotated[Authenticated, Depends(RequireLogReadPermission())],
    repo_id: UUID,
):
    authorized.ensure_user()
    return await service.get_repo_translation(session, repo_id, authorized.user.lang)


@router.get(
    "/repos/{repo_id}/translations/template",
    summary="Get log repository translation template",
    description="Requires `log:read` permission.",
    operation_id="get_repo_translation_template",
    tags=["repo"],
    response_model=LogLabels,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def get_repo_translation_template(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[Authenticated, Depends(Require(can_read_repo()))],
    repo_id: UUID,
):
    log_service = await LogService.for_config(session, repo_id)
    return await log_service.get_log_translation_template()


@router.get(
    "/repos/{repo_id}/translations/{lang}",
    summary="Get log repository translation",
    description="Requires `log:read` permission.",
    operation_id="get_repo_translation",
    tags=["repo"],
    response_model=LogLabels,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def get_repo_translation(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[Authenticated, Depends(RequireLogReadPermission())],
    repo_id: UUID,
    lang: Lang,
):
    return await service.get_repo_translation(session, repo_id, lang)


@router.get(
    "/repos",
    summary="List log repositories",
    description="Requires `repo:read` permission.",
    operation_id="list_repos",
    tags=["repo"],
    response_model=RepoListResponse,
)
async def list_repos(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[Authenticated, Depends(Require(can_read_repo()))],
    params: Annotated[RepoListParams, Query()],
):
    repos, page_info = await service.get_repos(
        session,
        query=params.query,
        page=params.page,
        page_size=params.page_size,
    )
    repo_list = RepoListResponse.build(repos, page_info)
    for repo_read in repo_list.items:
        await _handle_repo_include_options(session, repo_read, params.include)
    return repo_list


@router.get(
    "/users/me/repos",
    summary="List user accessible repositories",
    description="Requires `repo:read` permission.",
    operation_id="list_user_repos",
    tags=["user", "internal"],
    response_model=UserRepoListResponse,
)
async def list_user_repos(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    authorized: Annotated[Authenticated, Depends(RequireUser())],
    params: Annotated[UserRepoListParams, Query()],
):
    repos, page_info = await service.get_user_repos(
        session,
        user=authorized.user,
        user_can_read=params.has_read_permission,
        user_can_write=params.has_write_permission,
        page=params.page,
        page_size=params.page_size,
    )

    repo_list = UserRepoListResponse.build(repos, page_info)
    for repo_read, repo in zip(repo_list.items, repos):
        repo_read.permissions = UserRepoPermissions(
            read=(
                repo.status in (RepoStatus.ENABLED, RepoStatus.READONLY)
                and authorized.comply(
                    can_read_logs_from_repo(repo_read.id, on_all_entities=True)
                )
            ),
            write=(
                repo.status == RepoStatus.ENABLED
                and authorized.comply(can_write_logs_to_repo(repo_read.id))
            ),
            readable_entities=list(
                authorized.roles.get_repo_readable_entities(repo_read.id) or []
            ),
        )

    return repo_list


# TODO: temporary endpoint name: once the frontend is migrated to roles, this
# endpoint replaces the legacy one and loses its "2" suffix
@router.get(
    "/users/me/repos2",
    summary="List user repositories (v2)",
    description=(
        "Returns:\n"
        "- by default: the repositories on which the user has log permissions "
        "(restricted to the requested permissions if `has_read_permission` "
        "and/or `has_write_permission` are set)\n"
        "- if the user has the `user:read` or `apikey:read` permission and no "
        "permission filter is set: all repositories, whatever their status and "
        "the user permissions on them"
    ),
    operation_id="list_user_repos2",
    tags=["user", "internal"],
    response_model=UserRepoListResponse2,
)
async def list_user_repos2(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    authorized: Annotated[Authenticated, Depends(RequireUser())],
    params: Annotated[UserRepoListParams, Query()],
):
    if (
        not params.has_read_permission
        and not params.has_write_permission
        and authorized.comply(permissions_or(can_read_user(), can_read_apikey()))
    ):
        repos, page_info = await service.get_repos(
            session, None, page=params.page, page_size=params.page_size
        )
    else:
        repos, page_info = await service.get_user_repos(
            session,
            user=authorized.user,
            user_can_read=params.has_read_permission,
            user_can_write=params.has_write_permission,
            page=params.page,
            page_size=params.page_size,
        )

    repo_list = UserRepoListResponse2.build(repos, page_info)
    for repo_read, repo in zip(repo_list.items, repos):
        permissions = []
        readable_entities = None
        if repo.status in (RepoStatus.ENABLED, RepoStatus.READONLY):
            if authorized.comply(
                can_read_logs_from_repo(repo_read.id, on_all_entities=True)
            ):
                permissions.append(RepoPermission.LOG_READ)
            else:
                entities = authorized.roles.get_repo_readable_entities(repo_read.id)
                if entities:
                    permissions.append(RepoPermission.LOG_READ_PARTIAL)
                    readable_entities = list(entities)
        if repo.status == RepoStatus.ENABLED and authorized.comply(
            can_write_logs_to_repo(repo_read.id)
        ):
            permissions.append(RepoPermission.LOG_WRITE)
        repo_read.permissions = UserRepoPermissions2(
            permissions=permissions, readable_entities=readable_entities
        )

    return repo_list


@router.get(
    "/users/me/repos/{repo_id}/entities",
    summary="List repository entities (for role management)",
    description=(
        "Returns all the log entities of the repository.\n\n"
        "Requires the `user:read` or `apikey:read` permission."
    ),
    operation_id="list_user_repo_entities",
    tags=["user", "internal"],
    response_model=LogEntityListResponse,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def list_user_repo_entities(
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
        limit=params.limit,
        pagination_cursor=params.cursor,
        parent_entity_ref=params.parent_entity_ref,
    )
    return LogEntityListResponse.build(entities, pagination)


@router.get(
    "/users/me/repos/{repo_id}/entities/{entity_ref}",
    summary="Get repository entity (for role management)",
    description=(
        "Returns a log entity of the repository given its ref.\n\n"
        "Requires the `user:read` or `apikey:read` permission."
    ),
    operation_id="get_user_repo_entity",
    tags=["user", "internal"],
    response_model=LogEntityResponse,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def get_user_repo_entity(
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


@router.delete(
    "/repos/{repo_id}",
    summary="Delete log repository",
    description="Requires `repo:write` permission.",
    operation_id="delete_repo",
    tags=["repo"],
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(status.HTTP_404_NOT_FOUND),
)
async def delete_repo(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[Authenticated, Depends(Require(can_write_repo()))],
    repo_id: UUID,
):
    await service.delete_repo(session, repo_id)
