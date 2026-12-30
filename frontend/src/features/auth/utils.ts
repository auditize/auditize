import { GlobalPermission } from "@/features/roles";

import { CurrentUserInfo } from "./api";

// Whether the user has at least one of the given permissions
export function hasPermission(
  user: CurrentUserInfo,
  ...permissions: GlobalPermission[]
): boolean {
  return permissions.some((permission) =>
    user.permissions.globalPermissions.includes(permission),
  );
}

export function getUserHomeRoute(user: CurrentUserInfo): string {
  if (hasPermission(user, "log:read", "log:read_partial")) {
    return "/logs";
  }
  if (hasPermission(user, "user:read")) {
    return "/users";
  }
  if (hasPermission(user, "apikey:read")) {
    return "/apikeys";
  }
  if (hasPermission(user, "repo:read")) {
    return "/repos";
  }
  return "/";
}
