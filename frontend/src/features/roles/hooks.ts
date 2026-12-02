import { useEffect, useState } from "react";

import { useAuthenticatedUser } from "@/features/auth";

import { emptyRoles, invalidRepoRoles, toApiRoles } from "./engine";
import { Roles } from "./types";

// State of the roles of a user or API key being edited.
// NB: the API only allows admins to grant roles and the current user's roles
// are not exposed yet, so we rely on the superadmin permission; other users
// get a read-only view and the roles are not sent to the API.
export function useRolesEditorState(opened: boolean) {
  const { currentUser } = useAuthenticatedUser();
  const canGrantRoles = !!currentUser.permissions.isSuperadmin;
  const [roles, setRoles] = useState<Roles>(() => emptyRoles());
  const [validationAttempt, setValidationAttempt] = useState(0);

  useEffect(() => {
    if (!opened) {
      setRoles(emptyRoles());
      setValidationAttempt(0);
    }
  }, [opened]);

  return {
    roles,
    setRoles,
    canGrantRoles,
    validationAttempt,
    // Return false (and notify the roles editor) if the roles cannot be saved
    validateRoles: () => {
      if (canGrantRoles && invalidRepoRoles(roles).length > 0) {
        setValidationAttempt((attempt) => attempt + 1);
        return false;
      }
      return true;
    },
    rolesPayload: (): { roles?: Roles } =>
      canGrantRoles ? { roles: toApiRoles(roles) } : {},
  };
}

// Highlight an item for a given duration (in milliseconds)
export function useTemporaryHighlight(
  duration: number,
): [string | null, (id: string) => void] {
  const [highlightedId, setHighlightedId] = useState<string | null>(null);

  useEffect(() => {
    if (!highlightedId) {
      return undefined;
    }
    const timeout = setTimeout(() => setHighlightedId(null), duration);
    return () => clearTimeout(timeout);
  }, [highlightedId, duration]);

  return [highlightedId, setHighlightedId];
}
