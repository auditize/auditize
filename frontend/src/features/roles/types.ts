export type GlobalRole =
  | "admin"
  | "config_viewer"
  | "user_manager"
  | "apikey_manager"
  | "repo_manager"
  | "log_reader"
  | "log_writer";

export type RepoRole = "log_reader" | "log_reader_partial" | "log_writer";

export interface RepoRoles {
  repoId: string;
  roles: RepoRole[];
  // Only relevant to the log_reader_partial role
  readableEntities: string[] | null;
}

export interface Roles {
  globalRoles: GlobalRole[];
  repoRoles: RepoRoles[];
}
