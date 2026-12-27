import { useEffect, useState } from "react";

import { useAuthenticatedUser } from "@/features/auth";

import { emptyRoles, hasIncompleteRepoRoles } from "./engine";
import { Roles } from "./types";

// State of the roles of a user or API key being edited.
// NB: the roles that the authenticated user cannot grant are not editable (see
// canGrantGlobalRole / canGrantRepoRole), the roles can therefore be sent to
// the API as is.
export function useRolesEditorState(opened: boolean) {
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
    validationAttempt,
    // Return false (and notify the roles editor) if the roles cannot be saved
    validateRoles: () => {
      if (hasIncompleteRepoRoles(roles)) {
        setValidationAttempt((attempt) => attempt + 1);
        return false;
      }
      return true;
    },
  };
}

// The roles of the authenticated user, i.e. the roles they can grant (see
// canGrantGlobalRole / canGrantRepoRole)
export function useGrantorRoles(): Roles {
  const { currentUser } = useAuthenticatedUser();
  return currentUser.roles;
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
