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

export type GlobalPermission =
  | "repo:read"
  | "repo:write"
  | "user:read"
  | "user:write"
  | "apikey:read"
  | "apikey:write"
  | "log:read"
  | "log:read_partial"
  | "log:write"
  | "log:write_partial";

// The effective permissions of the authenticated user (as granted by its roles)
export interface Permissions {
  globalPermissions: GlobalPermission[];
}
