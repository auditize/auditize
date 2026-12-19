from typing import Awaitable, Callable, Optional, Protocol

import pytest
from icecream import ic

from auditize.config import init_config
from auditize.database import DatabaseManager

ic.configureOutput(includeContext=True)

pytest.register_assert_rewrite("helpers")
from helpers.apikey import PreparedApikey
from helpers.config import get_test_config_vars
from helpers.database import (
    TestLogDatabasePool,
    create_pg_db,
    drop_pg_db,
    setup_test_dbm,
    teardown_test_dbm,
    truncate_pg_db,
)
from helpers.http import HttpTestHelper
from helpers.log_i18n_profile import PreparedLogI18nProfile
from helpers.repo import PreparedRepo
from helpers.user import PreparedUser


@pytest.fixture(scope="session", autouse=True)
def _config():
    init_config(get_test_config_vars())


@pytest.fixture(scope="session")
async def _dbm():
    dbm = setup_test_dbm()
    yield dbm
    await teardown_test_dbm(dbm)


@pytest.fixture(scope="function")
async def apikey():
    return await PreparedApikey.inject_into_db()


@pytest.fixture(scope="function")
async def apikey_client(apikey):
    async with apikey.client() as client:
        yield client


# the default client fixture is based on apikey
@pytest.fixture(scope="function")
async def client(apikey_client):
    yield apikey_client


@pytest.fixture(scope="function")
async def user_client():
    user = await PreparedUser.inject_into_db()
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def anon_client():
    async with HttpTestHelper.spawn() as client:
        yield client


@pytest.fixture(scope="session")
async def _log_db_pool(_dbm: DatabaseManager):
    return TestLogDatabasePool(_dbm)


@pytest.fixture(scope="session")
async def _pg_db(_dbm: DatabaseManager):
    await create_pg_db(_dbm)
    print("Created PostgreSQL database:", _dbm.name)
    yield
    await drop_pg_db(_dbm)


@pytest.fixture(scope="function", autouse=True)
async def pg_db(_dbm: DatabaseManager, _pg_db):
    yield
    await truncate_pg_db(_dbm)


RepoBuilder = Callable[[dict], Awaitable[PreparedRepo]]


@pytest.fixture(scope="function")
async def repo_builder(_dbm: DatabaseManager, _log_db_pool) -> RepoBuilder:
    async def func(extra):
        return await PreparedRepo.create(
            PreparedRepo.prepare_data(extra),
            log_db_name=await _log_db_pool.get_db_name(),
        )

    yield func
    await _log_db_pool.release()


@pytest.fixture(scope="function")
async def repo(repo_builder):
    return await repo_builder({})


@pytest.fixture(scope="function")
async def log_i18n_profile():
    return await PreparedLogI18nProfile.create()


@pytest.fixture(scope="function")
async def user(superadmin_client):
    return await PreparedUser.create(superadmin_client)


@pytest.fixture(scope="function")
async def apikey():
    return await PreparedApikey.inject_into_db()


class ApikeyBuilder(Protocol):
    async def __call__(self, roles: Optional[dict] = None) -> PreparedApikey: ...


@pytest.fixture(scope="function")
def apikey_builder() -> ApikeyBuilder:
    async def func(roles=None):
        return await PreparedApikey.inject_into_db(
            PreparedApikey.prepare_model(roles=roles)
        )

    return func


class UserBuilder(Protocol):
    async def __call__(
        self, roles: Optional[dict] = None, *, lang: Optional[str] = None
    ) -> PreparedUser: ...


@pytest.fixture(scope="function")
def user_builder() -> UserBuilder:
    async def func(roles=None, *, lang=None):
        return await PreparedUser.inject_into_db(
            user=PreparedUser.prepare_model(roles=roles, lang=lang),
            password="dummypassword",
        )

    return func


@pytest.fixture(scope="function")
async def no_permission_client(apikey_builder):
    apikey = await apikey_builder({})  # {} == no roles
    async with apikey.client() as client:
        yield client


@pytest.fixture(scope="function")
async def superadmin_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["admin"]})
    async with apikey.client() as client:
        yield client


@pytest.fixture(scope="function")
async def repo_read_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["config_viewer"]})
    async with apikey.client() as client:
        yield client


@pytest.fixture(scope="function")
async def repo_write_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["repo_manager"]})
    async with apikey.client() as client:
        yield client


@pytest.fixture(scope="function")
async def apikey_read_client(user_builder):
    user = await user_builder({"global_roles": ["config_viewer"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def apikey_write_client(user_builder):
    user = await user_builder({"global_roles": ["apikey_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def apikey_rw_client(user_builder):
    user = await user_builder({"global_roles": ["apikey_manager"]})
    async with user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def user_read_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["config_viewer"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def user_write_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["user_manager"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def user_rw_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["user_manager"]})
    async with apikey.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def log_read_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["log_reader"]})
    async with apikey.client() as client:
        yield client


@pytest.fixture(scope="function")
async def log_read_user(user_builder):
    return await user_builder({"global_roles": ["log_reader"]})


@pytest.fixture(scope="function")
async def log_read_user_client(log_read_user):
    async with log_read_user.client() as client:
        client: HttpTestHelper  # make pycharm happy
        yield client


@pytest.fixture(scope="function")
async def log_write_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["log_writer"]})
    async with apikey.client() as client:
        yield client


@pytest.fixture(scope="function")
async def log_rw_client(apikey_builder):
    apikey = await apikey_builder({"global_roles": ["log_reader", "log_writer"]})
    async with apikey.client() as client:
        yield client
