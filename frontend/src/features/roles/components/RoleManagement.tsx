import {
  Alert,
  Badge,
  Box,
  Center,
  Divider,
  SegmentedControl,
  Stack,
  Text,
  Title,
} from "@mantine/core";
import { useEffect, useState } from "react";
import { Trans, useTranslation } from "react-i18next";

import {
  canGrantGlobalRole,
  globalRoleLockReason,
  hasIncompleteRepoRoles,
  toggleGlobalRole,
} from "../engine";
import { useGrantorRoles } from "../hooks";
import { GlobalRole, Roles } from "../types";
import { PerRepositoryRoles } from "./PerRepositoryRoles";
import { RoleCard } from "./RoleCard";

type LogsTab = "all" | "per";

function SectionTitle({ children }: { children: React.ReactNode }) {
  return (
    <Title order={4} mb="xs">
      {children}
    </Title>
  );
}

function GlobalRoleCard({
  roleId,
  roles,
  grantor,
  onToggle,
  readOnly,
}: {
  roleId: GlobalRole;
  roles: Roles;
  grantor: Roles;
  onToggle: (role: GlobalRole, checked: boolean) => void;
  readOnly: boolean;
}) {
  return (
    <RoleCard
      roleId={roleId}
      checked={roles.globalRoles.includes(roleId)}
      onChange={(checked) => onToggle(roleId, checked)}
      lock={globalRoleLockReason(roles, roleId)}
      readOnly={readOnly}
      // NB: the "not grantable" state is not shown when the whole editor is
      // read-only
      notGrantable={!readOnly && !canGrantGlobalRole(grantor, roleId)}
      highlightChecked={roleId === "admin"}
    />
  );
}

type GlobalRoleSectionProps = {
  roles: Roles;
  grantor: Roles;
  onToggle: (role: GlobalRole, checked: boolean) => void;
  readOnly: boolean;
};

function OverallRoles(props: GlobalRoleSectionProps) {
  const { t } = useTranslation();
  return (
    <Box>
      <SectionTitle>{t("role.section.overall")}</SectionTitle>
      <Stack gap="xs">
        <GlobalRoleCard roleId="admin" {...props} />
        <GlobalRoleCard roleId="config_viewer" {...props} />
      </Stack>
    </Box>
  );
}

function AdministrationRoles(props: GlobalRoleSectionProps) {
  const { t } = useTranslation();
  return (
    <Box>
      <SectionTitle>{t("role.section.administration")}</SectionTitle>
      <Stack gap="xs">
        <GlobalRoleCard roleId="user_manager" {...props} />
        <GlobalRoleCard roleId="apikey_manager" {...props} />
        <GlobalRoleCard roleId="repo_manager" {...props} />
      </Stack>
    </Box>
  );
}

function LogsTabControl({
  value,
  onChange,
  repoCount,
}: {
  value: LogsTab;
  onChange: (value: LogsTab) => void;
  repoCount: number;
}) {
  const { t } = useTranslation();
  return (
    <SegmentedControl
      fullWidth
      mb="sm"
      value={value}
      onChange={(tab) => onChange(tab as LogsTab)}
      data={[
        {
          value: "all",
          label: t("role.logs.tab.all"),
        },
        {
          value: "per",
          label: (
            <Center style={{ gap: 8 }}>
              <span>{t("role.logs.tab.per")}</span>
              {repoCount > 0 && (
                <Badge
                  variant="light"
                  color="blue"
                  radius="xl"
                  size="sm"
                  style={{ textTransform: "none" }}
                >
                  {repoCount}
                </Badge>
              )}
            </Center>
          ),
        },
      ]}
    />
  );
}

function LogsRoles({
  roles,
  grantor,
  onToggle,
  onChange,
  readOnly,
  logsTab,
  onLogsTabChange,
}: GlobalRoleSectionProps & {
  onChange: (roles: Roles) => void;
  logsTab: LogsTab;
  onLogsTabChange: (logsTab: LogsTab) => void;
}) {
  const { t } = useTranslation();
  const isAdmin = roles.globalRoles.includes("admin");
  // Per repository roles cannot grant anything more than the global
  // log_reader + log_writer roles
  const hasAllLogRoles =
    roles.globalRoles.includes("log_reader") &&
    roles.globalRoles.includes("log_writer");

  return (
    <Box>
      <SectionTitle>{t("role.section.logs")}</SectionTitle>
      <LogsTabControl
        value={logsTab}
        onChange={onLogsTabChange}
        repoCount={isAdmin || hasAllLogRoles ? 0 : roles.repoRoles.length}
      />
      {/* NB: both tabs are always rendered (the inactive one is hidden with
          CSS, not with <Activity> which would defer its effects), so that the
          "Per repository" content (e.g. entity trees) is ready when switching */}
      <Box display={logsTab === "all" ? undefined : "none"}>
        <Stack gap="sm">
          <Text size="xs" c="dimmed">
            {t("role.logs.all.intro")}
          </Text>
          <Stack gap="xs">
            <GlobalRoleCard
              roleId="log_reader"
              roles={roles}
              grantor={grantor}
              onToggle={onToggle}
              readOnly={readOnly}
            />
            <GlobalRoleCard
              roleId="log_writer"
              roles={roles}
              grantor={grantor}
              onToggle={onToggle}
              readOnly={readOnly}
            />
          </Stack>
        </Stack>
      </Box>
      <Box display={logsTab === "per" ? undefined : "none"}>
        {isAdmin ? (
          <Alert variant="light" color="blue">
            <Trans i18nKey="role.admin.repoAlert" components={{ b: <b /> }} />
          </Alert>
        ) : hasAllLogRoles ? (
          <Alert variant="light" color="blue">
            <Trans
              i18nKey="role.logs.per.allLogRolesAlert"
              components={{ b: <b /> }}
            />
          </Alert>
        ) : (
          <PerRepositoryRoles
            roles={roles}
            onChange={onChange}
            readOnly={readOnly}
          />
        )}
      </Box>
    </Box>
  );
}

export function RoleManagement({
  roles,
  onChange,
  readOnly = false,
  validationAttempt = 0,
}: {
  roles: Roles;
  onChange: (roles: Roles) => void;
  readOnly?: boolean;
  // Incremented by the parent on each failed save attempt, so that the
  // invalid repositories are shown
  validationAttempt?: number;
}) {
  const [selectedLogsTab, setSelectedLogsTab] = useState<LogsTab>("all");
  useEffect(() => {
    if (validationAttempt > 0 && hasIncompleteRepoRoles(roles)) {
      setSelectedLogsTab("per");
    }
  }, [validationAttempt]);

  const handleGlobalToggle = (role: GlobalRole, checked: boolean) =>
    onChange(toggleGlobalRole(roles, role, checked));
  const grantor = useGrantorRoles();
  const sectionProps = {
    roles,
    grantor,
    onToggle: handleGlobalToggle,
    readOnly,
  };

  return (
    <Stack gap="md">
      <OverallRoles {...sectionProps} />
      <Divider />
      <AdministrationRoles {...sectionProps} />
      <Divider />
      <LogsRoles
        {...sectionProps}
        onChange={onChange}
        logsTab={selectedLogsTab}
        onLogsTabChange={setSelectedLogsTab}
      />
    </Stack>
  );
}
