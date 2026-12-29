import { Tabs } from "@mantine/core";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { Roles } from "../types";
import { RoleManagement } from "./RoleManagement";

export type RoleManagementTab = "general" | "roles" | null;

export function WithRoleManagement({
  selectedTab,
  onTabChange,
  roles,
  onRolesChange,
  rolesValidationAttempt = 0,
  children,
  readOnly = false,
}: {
  selectedTab: RoleManagementTab;
  onTabChange: (tab: RoleManagementTab) => void;
  roles: Roles;
  onRolesChange: (roles: Roles) => void;
  rolesValidationAttempt?: number;
  children: React.ReactNode;
  readOnly?: boolean;
}) {
  const { t } = useTranslation();
  return (
    <Tabs
      value={selectedTab}
      onChange={onTabChange as (tab: string | null) => void}
      // NB: the default mode re-runs the effects of a panel each time it is
      // shown again, the entity selector would then lose its loaded entities
      keepMountedMode="display-none"
    >
      <Tabs.List>
        <Tabs.Tab value="general">{t("role.tab.general")}</Tabs.Tab>
        <Tabs.Tab value="roles">{t("role.tab.roles")}</Tabs.Tab>
      </Tabs.List>

      <Tabs.Panel value="general" pt="sm">
        {children}
      </Tabs.Panel>
      <Tabs.Panel value="roles" pt="sm">
        <RoleManagement
          roles={roles}
          onChange={onRolesChange}
          readOnly={readOnly}
          validationAttempt={rolesValidationAttempt}
        />
      </Tabs.Panel>
    </Tabs>
  );
}

export function useRoleManagementTabState(
  enabled: boolean,
): [RoleManagementTab, (tab: RoleManagementTab) => void] {
  const [selectedTab, setSelectedTab] = useState<RoleManagementTab>("general");

  useEffect(() => {
    if (enabled) {
      setSelectedTab("general");
    }
  }, [enabled]);

  return [selectedTab, setSelectedTab];
}
