import { Box, Table, Text, TooltipProps } from "@mantine/core";
import { IconCheck, IconMinus } from "@tabler/icons-react";
import { Trans, useTranslation } from "react-i18next";

import { ROLE_RESOURCES, RoleId, ROLES } from "../catalog";
import { LockReason } from "../engine";

export const roleTooltipProps: Partial<TooltipProps> = {
  color: "white",
  withArrow: true,
  multiline: true,
  maw: 340,
  openDelay: 200,
  styles: {
    tooltip: {
      color: "var(--mantine-color-text)",
      border: "1px solid var(--mantine-color-gray-3)",
      boxShadow: "var(--mantine-shadow-md)",
      padding: "var(--mantine-spacing-sm)",
    },
    arrow: {
      border: "1px solid var(--mantine-color-gray-3)",
    },
  },
};

function AccessCell({ granted }: { granted?: boolean }) {
  return (
    <Table.Td ta="center">
      {granted ? (
        <IconCheck
          size={16}
          color="var(--mantine-primary-color-filled)"
          style={{ verticalAlign: "middle" }}
        />
      ) : (
        <IconMinus
          size={16}
          color="var(--mantine-color-gray-5)"
          style={{ verticalAlign: "middle" }}
        />
      )}
    </Table.Td>
  );
}

export function RolePermissionsTooltipContent({ roleId }: { roleId: RoleId }) {
  const { t } = useTranslation();
  const { permissions } = ROLES[roleId];
  const resources = ROLE_RESOURCES.filter(
    (resource) => permissions[resource]?.read || permissions[resource]?.write,
  );

  return (
    <Table
      withRowBorders={false}
      verticalSpacing={2}
      horizontalSpacing="xs"
      fz="xs"
    >
      <Table.Thead>
        <Table.Tr>
          <Table.Th />
          <Table.Th ta="center">{t("role.perm.read")}</Table.Th>
          <Table.Th ta="center">{t("role.perm.write")}</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {resources.map((resource) => (
          <Table.Tr key={resource}>
            <Table.Td>
              {resource === "logs" && roleId === "log_reader_partial"
                ? t("role.perm.logsPartial")
                : t(`role.perm.${resource}`)}
            </Table.Td>
            <AccessCell granted={permissions[resource]?.read} />
            <AccessCell granted={permissions[resource]?.write} />
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}

export function RoleLockTooltipContent({
  roleName,
  lock,
}: {
  roleName: string;
  lock: LockReason;
}) {
  const { t } = useTranslation();
  return (
    <Box>
      <Text size="sm" fw={600}>
        {roleName}
      </Text>
      <Text size="xs">
        {lock.kind === "included" ? (
          <Trans
            i18nKey="role.lock.help.included"
            values={{ role: t(`role.roles.${lock.via}.name`) }}
            components={{ b: <b /> }}
          />
        ) : (
          <Trans i18nKey="role.lock.help.all" components={{ b: <b /> }} />
        )}
      </Text>
    </Box>
  );
}

export function useLockLabel() {
  const { t } = useTranslation();
  return (lock: LockReason) =>
    lock.kind === "included"
      ? t("role.lock.via", { role: t(`role.roles.${lock.via}.name`) })
      : t("role.lock.viaAll");
}
