import { useDocumentTitle } from "@mantine/hooks";
import { IconUsers } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import { DateTime } from "@/components/DateTime";
import { ResourceManagement } from "@/components/ResourceManagement";
import { hasPermission, useAuthenticatedUser } from "@/features/auth";
import { RoleSummary } from "@/features/roles";
import { iconBesideText } from "@/utils/ui";

import { getUsers, User } from "../api";
import { UserDeletion } from "./UserDeletion";
import { UserCreation, UserEdition } from "./UserEditor";

export function UsersManagement() {
  const { currentUser } = useAuthenticatedUser();
  const { t } = useTranslation();
  const readOnly = !hasPermission(currentUser, "user:write");
  useDocumentTitle(t("user.list.title"));

  return (
    <ResourceManagement
      title={
        <>
          <IconUsers
            style={iconBesideText({
              size: "26",
              top: "3px",
            })}
          />{" "}
          {t("user.list.title")}
        </>
      }
      name={t("user.user")}
      queryKey={(search, page) => ["users", "list", search, page]}
      queryFn={(search, page) => () => getUsers(search, page)}
      columnDefinitions={[
        [
          t("user.list.column.name"),
          (user: User) => (
            <span>
              {user.firstName} {user.lastName}
            </span>
          ),
        ],
        [t("user.list.column.email"), (user: User) => user.email],
        [
          t("user.list.column.roles"),
          (user: User) => <RoleSummary roles={user.roles} />,
        ],
        [
          t("common.createdAt"),
          (user: User) => <DateTime value={user.createdAt} />,
          { textAlign: "right", fontVariantNumeric: "tabular-nums" },
        ],
        [
          t("user.list.column.authenticatedAt"),
          (user: User) =>
            user.authenticatedAt ? (
              <DateTime value={user.authenticatedAt} />
            ) : (
              <i>n/a</i>
            ),
          { textAlign: "right", fontVariantNumeric: "tabular-nums" },
        ],
      ]}
      resourceCreationComponentBuilder={
        readOnly
          ? undefined
          : (opened, onClose) => (
              <UserCreation opened={opened} onClose={onClose} />
            )
      }
      resourceEditionComponentBuilder={(resourceId, onClose) => (
        <UserEdition
          userId={resourceId}
          onClose={onClose}
          readOnly={readOnly || resourceId === currentUser.id}
        />
      )}
      resourceDeletionComponentBuilder={(resource, opened, onClose) =>
        readOnly || currentUser.id === resource.id ? undefined : (
          <UserDeletion user={resource} opened={opened} onClose={onClose} />
        )
      }
    />
  );
}
