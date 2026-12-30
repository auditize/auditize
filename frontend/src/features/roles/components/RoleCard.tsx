import { Box, Checkbox, Group, Stack, Text, Tooltip } from "@mantine/core";
import { useTranslation } from "react-i18next";

import { RoleId } from "../catalog";
import { LockReason } from "../engine";
import {
  RoleLockTooltipContent,
  RolePermissionsTooltipContent,
  roleTooltipProps,
  useLockLabel,
} from "./RoleTooltips";

export const INACTIVE_CARD_BG = "var(--mantine-color-gray-0)";

// Content shared by the role cards: checkbox indicator on the left, then
// the role name and description (or lock reason) stacked.
// A locked role (i.e. included in another role) is displayed as checked
// whether it can be granted or not, a role that cannot be granted (and is not
// locked) is displayed with its actual state.
// A role that cannot be changed (read-only, locked or not grantable) is always
// displayed the same way (grayed out).
export function RoleCardBody({
  roleId,
  checked,
  lock,
  readOnly = false,
  notGrantable = false,
}: {
  roleId: RoleId;
  checked: boolean;
  lock: LockReason | null;
  readOnly?: boolean;
  notGrantable?: boolean;
}) {
  const { t } = useTranslation();
  const lockLabel = useLockLabel();
  const name = t(`role.roles.${roleId}.name`);
  const inactive = readOnly || !!lock || notGrantable;
  // NB: the "not grantable" tooltip is only triggered by the checkbox and the
  // role name (the description has its own tooltip), and not when the role is
  // locked
  const notGrantableTooltip = (element: React.ReactElement) => (
    <Tooltip
      label={t("role.notGrantable")}
      withArrow
      disabled={!notGrantable || !!lock}
    >
      {element}
    </Tooltip>
  );

  return (
    <Group
      wrap="nowrap"
      align="flex-start"
      gap="sm"
      style={inactive ? { opacity: 0.6 } : undefined}
    >
      {notGrantableTooltip(
        <Checkbox.Indicator
          checked={checked || !!lock}
          disabled={inactive}
          style={{ flexShrink: 0 }}
        />,
      )}
      <Stack gap={2}>
        {notGrantableTooltip(
          <Text size="sm" fw={600} lh={1.3} style={{ alignSelf: "flex-start" }}>
            {name}
          </Text>,
        )}
        <Tooltip
          {...roleTooltipProps}
          label={
            lock ? (
              <RoleLockTooltipContent roleName={name} lock={lock} />
            ) : (
              <RolePermissionsTooltipContent roleId={roleId} />
            )
          }
        >
          <Text
            size="xs"
            c="dimmed"
            style={{
              alignSelf: "flex-start",
              textDecoration: "underline dotted",
              textUnderlineOffset: 3,
            }}
          >
            {lock ? lockLabel(lock) : t(`role.roles.${roleId}.description`)}
          </Text>
        </Tooltip>
      </Stack>
    </Group>
  );
}

export function RoleCard({
  roleId,
  checked,
  onChange,
  lock = null,
  readOnly = false,
  notGrantable = false,
  highlightChecked = false,
}: {
  roleId: RoleId;
  checked: boolean;
  onChange: (checked: boolean) => void;
  lock?: LockReason | null;
  readOnly?: boolean;
  // The authenticated user cannot grant (nor revoke) this role
  notGrantable?: boolean;
  highlightChecked?: boolean;
}) {
  const inactive = readOnly || !!lock || notGrantable;
  return (
    <Checkbox.Card
      checked={checked || !!lock}
      onChange={(value) => !inactive && onChange(value)}
      radius="md"
      p="sm"
      style={{
        cursor: inactive ? "default" : undefined,
        backgroundColor: inactive ? INACTIVE_CARD_BG : undefined,
        borderColor:
          highlightChecked && checked && !inactive
            ? "var(--mantine-primary-color-filled)"
            : undefined,
      }}
    >
      <Box>
        <RoleCardBody
          roleId={roleId}
          checked={checked}
          lock={lock}
          readOnly={readOnly}
          notGrantable={notGrantable}
        />
      </Box>
    </Checkbox.Card>
  );
}
