import { Tabs } from "@mantine/core";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { RoleManagement, Roles } from "@/features/roles";

import { Permissions } from "../types";
import { PermissionManagement } from "./PermissionManagement";

export type PermissionManagementTab =
  | "general"
  | "permissions"
  | "roles"
  | null;

export function WithPermissionManagement({
  selectedTab,
  onTabChange,
  permissions,
  onChange,
  roles,
  onRolesChange,
  rolesReadOnly = false,
  rolesValidationAttempt = 0,
  children,
  readOnly = false,
}: {
  selectedTab: PermissionManagementTab;
  onTabChange: (tab: PermissionManagementTab) => void;
  permissions: Permissions;
  onChange: (permissions: Permissions) => void;
  roles: Roles;
  onRolesChange: (roles: Roles) => void;
  rolesReadOnly?: boolean;
  rolesValidationAttempt?: number;
  children: React.ReactNode;
  readOnly?: boolean;
}) {
  const { t } = useTranslation();
  return (
    <Tabs
      value={selectedTab}
      onChange={onTabChange as (tab: string | null) => void}
    >
      <Tabs.List>
        <Tabs.Tab value="general">{t("permission.tab.general")}</Tabs.Tab>
        <Tabs.Tab value="permissions">
          {t("permission.tab.permissions")}
        </Tabs.Tab>
        <Tabs.Tab value="roles">{t("permission.tab.roles")}</Tabs.Tab>
      </Tabs.List>

      <Tabs.Panel value="general" pt="sm">
        {children}
      </Tabs.Panel>
      <Tabs.Panel value="permissions" pt="sm">
        <PermissionManagement
          perms={permissions}
          onChange={onChange}
          readOnly={readOnly}
        />
      </Tabs.Panel>
      <Tabs.Panel value="roles" pt="sm">
        <RoleManagement
          roles={roles}
          onChange={onRolesChange}
          readOnly={readOnly || rolesReadOnly}
          validationAttempt={rolesValidationAttempt}
        />
      </Tabs.Panel>
    </Tabs>
  );
}

export function usePermissionManagementTabState(
  enabled: boolean,
): [PermissionManagementTab, (tab: PermissionManagementTab) => void] {
  const [selectedTab, setSelectedTab] =
    useState<PermissionManagementTab>("general");

  useEffect(() => {
    if (enabled) {
      setSelectedTab("general");
    }
  }, [enabled]);

  return [selectedTab, setSelectedTab];
}
