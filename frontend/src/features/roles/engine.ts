// Pure functions implementing the roles editing logic of the UI.
// The roles are sent to the API as edited: the API normalizes them, the most
// encompassing role always removing the roles it includes (see the `roles`
// field of the user and API key creation / update endpoints in the OpenAPI
// documentation).
// Roles included in another role are kept in the UI state (so that they show
// up again when the including role is unchecked): their "checked by default"
// state is derived from the including role (see *LockReason).
// Likewise, the readable entities of a repository are kept when partial log
// reading is disabled, so that they show up again when it is re-enabled.
import { GlobalRole, RepoRole, RepoRoles, Roles } from "./types";

export type LockReason = { kind: "included" | "all"; via: GlobalRole };

// Whether a role can be granted (or revoked) by a user having the grantor
// roles (these rules mirror the ones of the API)
export function canGrantGlobalRole(grantor: Roles, role: GlobalRole): boolean {
  return (
    grantor.globalRoles.includes("admin") || grantor.globalRoles.includes(role)
  );
}

function hasRepoRole(grantor: Roles, repoId: string, role: RepoRole): boolean {
  return grantor.repoRoles.some(
    (repoRoles) =>
      repoRoles.repoId === repoId && repoRoles.roles.includes(role),
  );
}

export function canGrantRepoRole(
  grantor: Roles,
  repoId: string,
  role: RepoRole,
): boolean {
  if (grantor.globalRoles.includes("admin")) {
    return true;
  }
  // NB: the log_reader_partial role does not allow to grant any log reading role
  const grantingRole = role === "log_writer" ? "log_writer" : "log_reader";
  return (
    grantor.globalRoles.includes(grantingRole) ||
    hasRepoRole(grantor, repoId, grantingRole)
  );
}

export function canGrantAnyRepoRole(grantor: Roles, repoId: string): boolean {
  return (
    canGrantRepoRole(grantor, repoId, "log_reader") ||
    canGrantRepoRole(grantor, repoId, "log_writer")
  );
}

// Whether the grantor can grant a role on at least one repository
export function canGrantRepoRoles(grantor: Roles): boolean {
  return (
    grantor.globalRoles.some((role) =>
      ["admin", "log_reader", "log_writer"].includes(role),
    ) ||
    grantor.repoRoles.some((repoRoles) =>
      repoRoles.roles.some(
        (role) => role === "log_reader" || role === "log_writer",
      ),
    )
  );
}

export function canGrantAllRepoRoles(
  grantor: Roles,
  repoRoles: RepoRoles,
): boolean {
  return repoRoles.roles.every((role) =>
    canGrantRepoRole(grantor, repoRoles.repoId, role),
  );
}

export function emptyRoles(): Roles {
  return { globalRoles: [], repoRoles: [] };
}

export function globalRoleLockReason(
  roles: Roles,
  role: GlobalRole,
): LockReason | null {
  if (role !== "admin" && roles.globalRoles.includes("admin")) {
    return { kind: "included", via: "admin" };
  }
  return null;
}

export function repoRoleLockReason(
  roles: Roles,
  role: RepoRole,
): LockReason | null {
  if (roles.globalRoles.includes("admin")) {
    return { kind: "included", via: "admin" };
  }
  if (
    (role === "log_reader" || role === "log_reader_partial") &&
    roles.globalRoles.includes("log_reader")
  ) {
    return { kind: "all", via: "log_reader" };
  }
  if (role === "log_writer" && roles.globalRoles.includes("log_writer")) {
    return { kind: "all", via: "log_writer" };
  }
  return null;
}

function updateRepoRoles(
  roles: Roles,
  repoId: string,
  update: (repoRoles: RepoRoles) => RepoRoles,
): Roles {
  return {
    ...roles,
    repoRoles: roles.repoRoles.map((repoRoles) =>
      repoRoles.repoId === repoId ? update(repoRoles) : repoRoles,
    ),
  };
}

export function toggleGlobalRole(
  roles: Roles,
  role: GlobalRole,
  checked: boolean,
): Roles {
  const otherRoles = roles.globalRoles.filter((r) => r !== role);
  return {
    ...roles,
    globalRoles: checked ? [...otherRoles, role] : otherRoles,
  };
}

export function toggleRepoRole(
  roles: Roles,
  repoId: string,
  role: RepoRole,
  checked: boolean,
): Roles {
  return updateRepoRoles(roles, repoId, (repoRoles) => {
    let newRoles = repoRoles.roles.filter((r) => r !== role);
    if (checked) {
      if (role === "log_reader") {
        newRoles = newRoles.filter((r) => r !== "log_reader_partial");
      } else if (role === "log_reader_partial") {
        newRoles = newRoles.filter((r) => r !== "log_reader");
      }
      newRoles.push(role);
    }
    return { ...repoRoles, roles: newRoles };
  });
}

// Check or uncheck the "Log Reader" card of a repository, which stands for
// both log_reader and log_reader_partial: checking grants log_reader,
// unchecking removes both
export function setRepoLogReaderRole(
  roles: Roles,
  repoId: string,
  checked: boolean,
): Roles {
  return updateRepoRoles(roles, repoId, (repoRoles) => {
    const otherRoles = repoRoles.roles.filter(
      (r) => r !== "log_reader" && r !== "log_reader_partial",
    );
    return {
      ...repoRoles,
      roles: checked ? ["log_reader", ...otherRoles] : otherRoles,
    };
  });
}

export function setRepoLogReaderPartialRole(
  roles: Roles,
  repoId: string,
  partial: boolean,
): Roles {
  return updateRepoRoles(roles, repoId, (repoRoles) => {
    const otherRoles = repoRoles.roles.filter(
      (r) => r !== "log_reader" && r !== "log_reader_partial",
    );
    return {
      ...repoRoles,
      roles: [partial ? "log_reader_partial" : "log_reader", ...otherRoles],
    };
  });
}

export function setRepoRolesReadableEntities(
  roles: Roles,
  repoId: string,
  entities: string[],
): Roles {
  return updateRepoRoles(roles, repoId, (repoRoles) => ({
    ...repoRoles,
    readableEntities: entities,
  }));
}

export function addRepoRoles(roles: Roles, repoId: string): Roles {
  if (roles.repoRoles.some((repoRoles) => repoRoles.repoId === repoId)) {
    return roles;
  }
  return {
    ...roles,
    repoRoles: [
      { repoId, roles: [], readableEntities: null },
      ...roles.repoRoles,
    ],
  };
}

export function removeRepoRoles(roles: Roles, repoId: string): Roles {
  return {
    ...roles,
    repoRoles: roles.repoRoles.filter(
      (repoRoles) => repoRoles.repoId !== repoId,
    ),
  };
}

// Whether some repo roles are incomplete, i.e. a repository has (effective)
// partial log reading but no entity: the API would drop the role, so the roles
// must be fixed before being saved
export function hasIncompleteRepoRoles(roles: Roles): boolean {
  return (
    repoRoleLockReason(roles, "log_reader_partial") === null &&
    roles.repoRoles.some(
      (repoRoles) =>
        repoRoles.roles.includes("log_reader_partial") &&
        (repoRoles.readableEntities ?? []).length === 0,
    )
  );
}
