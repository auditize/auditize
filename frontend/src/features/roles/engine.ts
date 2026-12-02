// Pure functions implementing the roles rules of the backend
// (see normalize_roles in backend/src/auditize/roles/service.py):
// - the global admin role includes every other role,
// - the global log_reader role includes the log_reader and log_reader_partial
//   repo roles,
// - the global log_writer role includes the log_writer repo roles,
// - log_reader and log_reader_partial cannot be combined on a repository.
// Roles included in another role are kept in the UI state (so that they show
// up again when the including role is unchecked): their "checked by default"
// state is derived from the including role (see *LockReason), and they are
// only removed when the roles are sent to the API (see toApiRoles).
// Likewise, the readable entities of a repository are kept when partial log
// reading is disabled, so that they show up again when it is re-enabled.
import { GlobalRole, RepoRole, RepoRoles, Roles } from "./types";

export type LockReason = { kind: "included" | "all"; via: GlobalRole };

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

// Convert the roles edited in the UI to the format expected by the API.
// NB: the API normalizes the roles itself, but its input validation happens
// before: the repo roles included in a global role are removed since they
// may be invalid (e.g. partial log reading without entity, which cannot be
// fixed in the UI as the card is locked), and so are repositories without role
export function toApiRoles(roles: Roles): Roles {
  return {
    globalRoles: [...roles.globalRoles],
    repoRoles: roles.globalRoles.includes("admin")
      ? []
      : roles.repoRoles
          .map((repoRoles) => {
            const apiRoles = repoRoles.roles.filter(
              (role) => repoRoleLockReason(roles, role) === null,
            );
            return {
              repoId: repoRoles.repoId,
              roles: apiRoles,
              readableEntities: apiRoles.includes("log_reader_partial")
                ? repoRoles.readableEntities ?? []
                : null,
            };
          })
          .filter((repoRoles) => repoRoles.roles.length > 0),
  };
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

// Return the ids of the repositories with partial log reading but no entity
export function invalidRepoRoles(roles: Roles): string[] {
  return toApiRoles(roles)
    .repoRoles.filter(
      (repoRoles) =>
        repoRoles.roles.includes("log_reader_partial") &&
        (repoRoles.readableEntities ?? []).length === 0,
    )
    .map((repoRoles) => repoRoles.repoId);
}
