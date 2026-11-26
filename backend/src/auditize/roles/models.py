from enum import StrEnum


class GlobalRole(StrEnum):
    ADMIN = "admin"
    CONFIG_VIEWER = "config_viewer"
    REPO_MANAGER = "repo_manager"
    USER_MANAGER = "user_manager"
    APIKEY_MANAGER = "apikey_manager"
    LOG_READER = "log_reader"
    LOG_WRITER = "log_writer"


class RepoRole(StrEnum):
    LOG_READER = "log_reader"
    LOG_READER_PARTIAL = "log_reader_partial"
    LOG_WRITER = "log_writer"
