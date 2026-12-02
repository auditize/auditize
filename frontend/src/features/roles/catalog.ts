import { GlobalRole } from "./types";

export type RoleResource = "users" | "apikeys" | "repos" | "logs";

export interface RoleAccess {
  read?: boolean;
  write?: boolean;
}

export type RoleId = GlobalRole | "log_reader_partial";

export interface RoleDefinition {
  id: RoleId;
  permissions: Partial<Record<RoleResource, RoleAccess>>;
}

// Display order of the resources in the permission tooltips
export const ROLE_RESOURCES: RoleResource[] = [
  "users",
  "apikeys",
  "repos",
  "logs",
];

const READ_WRITE = { read: true, write: true };

export const ROLES: Record<RoleId, RoleDefinition> = {
  admin: {
    id: "admin",
    permissions: {
      users: READ_WRITE,
      apikeys: READ_WRITE,
      repos: READ_WRITE,
      logs: READ_WRITE,
    },
  },
  config_viewer: {
    id: "config_viewer",
    permissions: {
      users: { read: true },
      apikeys: { read: true },
      repos: { read: true },
    },
  },
  user_manager: { id: "user_manager", permissions: { users: READ_WRITE } },
  apikey_manager: {
    id: "apikey_manager",
    permissions: { apikeys: READ_WRITE },
  },
  repo_manager: { id: "repo_manager", permissions: { repos: READ_WRITE } },
  log_reader: { id: "log_reader", permissions: { logs: { read: true } } },
  log_reader_partial: {
    id: "log_reader_partial",
    permissions: { logs: { read: true } },
  },
  log_writer: { id: "log_writer", permissions: { logs: { write: true } } },
};
