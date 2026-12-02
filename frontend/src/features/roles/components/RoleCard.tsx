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

export const LOCKED_CARD_BG = "var(--mantine-color-gray-0)";

// Content shared by the role cards: checkbox indicator on the left, then
// the role name and description (or lock reason) stacked
export function RoleCardBody({
  roleId,
  checked,
  lock,
}: {
  roleId: RoleId;
  checked: boolean;
  lock: LockReason | null;
}) {
  const { t } = useTranslation();
  const lockLabel = useLockLabel();
  const name = t(`role.roles.${roleId}.name`);

  return (
    <Group
      wrap="nowrap"
      align="flex-start"
      gap="sm"
      style={lock ? { opacity: 0.6 } : undefined}
    >
      <Checkbox.Indicator
        checked={checked || !!lock}
        color={lock ? "gray" : undefined}
        style={{ flexShrink: 0 }}
      />
      <Stack gap={2}>
        <Text size="sm" fw={600} lh={1.3}>
          {name}
        </Text>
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
  highlightChecked = false,
}: {
  roleId: RoleId;
  checked: boolean;
  onChange: (checked: boolean) => void;
  lock?: LockReason | null;
  readOnly?: boolean;
  highlightChecked?: boolean;
}) {
  const inactive = readOnly || !!lock;
  return (
    <Checkbox.Card
      checked={checked || !!lock}
      onChange={(value) => !inactive && onChange(value)}
      radius="md"
      p="sm"
      style={{
        cursor: inactive ? "default" : undefined,
        backgroundColor: lock ? LOCKED_CARD_BG : undefined,
        borderColor:
          highlightChecked && checked && !lock
            ? "var(--mantine-primary-color-filled)"
            : undefined,
      }}
    >
      <Box>
        <RoleCardBody roleId={roleId} checked={checked} lock={lock} />
      </Box>
    </Checkbox.Card>
  );
}
