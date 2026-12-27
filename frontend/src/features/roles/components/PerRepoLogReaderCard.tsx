import {
  Box,
  Group,
  Input,
  Paper,
  Switch,
  Tooltip,
  UnstyledButton,
} from "@mantine/core";
import { useTranslation } from "react-i18next";

import { MultiEntitySelector } from "@/features/log";

import { LockReason } from "../engine";
import { RepoRoles } from "../types";
import { INACTIVE_CARD_BG, RoleCardBody } from "./RoleCard";
import { roleTooltipProps } from "./RoleTooltips";

// Checkbox indicator width + gap, to align the entities band on the role name
const BODY_OFFSET = "calc(1.25rem + var(--mantine-spacing-sm))";

function PartialReadingSwitch({
  checked,
  disabled,
  blockedReason,
  notGrantable,
  onChange,
}: {
  checked: boolean;
  disabled: boolean;
  // Explanation displayed in a tooltip when the switch is blocked
  blockedReason: string | null;
  // The authenticated user cannot grant (nor revoke) the log reading roles
  notGrantable: boolean;
  onChange: (checked: boolean) => void;
}) {
  const { t } = useTranslation();
  const partialSwitch = (
    <Switch
      size="xs"
      label={t("role.partial.switch")}
      labelPosition="left"
      checked={checked}
      disabled={disabled}
      onChange={(event) => onChange(event.currentTarget.checked)}
    />
  );

  if (blockedReason) {
    return (
      <Tooltip {...roleTooltipProps} label={blockedReason}>
        <Box>{partialSwitch}</Box>
      </Tooltip>
    );
  }
  if (notGrantable) {
    return (
      <Tooltip label={t("role.notGrantable")} withArrow>
        <Box>{partialSwitch}</Box>
      </Tooltip>
    );
  }
  return partialSwitch;
}

function ReadableEntitiesSelector({
  repoId,
  entities,
  onChange,
  readOnly,
}: {
  repoId: string;
  entities: string[];
  onChange: (entities: string[]) => void;
  readOnly: boolean;
}) {
  const { t } = useTranslation();
  return (
    <Box
      py="xs"
      pr="sm"
      pl={`calc(var(--mantine-spacing-sm) + ${BODY_OFFSET})`}
      bg="gray.0"
      style={{ borderTop: "1px solid var(--mantine-color-gray-3)" }}
    >
      <Input.Wrapper
        label={t("role.partial.entities")}
        withAsterisk
        size="xs"
        error={entities.length === 0 ? t("role.partial.required") : null}
        errorProps={{ mt: 4 }}
      >
        <Paper withBorder radius="sm" mt={4}>
          <MultiEntitySelector
            repoId={repoId}
            entityRefs={entities}
            onChange={onChange}
            width="100%"
            maxHeight={180}
            withSelectedCount
            readOnly={readOnly}
          />
        </Paper>
      </Input.Wrapper>
    </Box>
  );
}

// A single "Log Reader" card handling both the log_reader and
// log_reader_partial repository roles, through the "Partial reading" switch
export function PerRepoLogReaderCard({
  repoRoles,
  lock,
  readOnly = false,
  notGrantable = false,
  onChange,
  onPartialChange,
  onEntitiesChange,
}: {
  repoRoles: RepoRoles;
  lock: LockReason | null;
  readOnly?: boolean;
  // The authenticated user cannot grant (nor revoke) the log reading roles
  notGrantable?: boolean;
  onChange: (checked: boolean) => void;
  onPartialChange: (partial: boolean) => void;
  onEntitiesChange: (entities: string[]) => void;
}) {
  const { t } = useTranslation();
  const partial = !lock && repoRoles.roles.includes("log_reader_partial");
  const checked = partial || repoRoles.roles.includes("log_reader");
  const inactive = readOnly || !!lock || notGrantable;

  return (
    <Paper
      withBorder
      radius="md"
      style={{
        overflow: "hidden",
        backgroundColor: inactive ? INACTIVE_CARD_BG : undefined,
      }}
    >
      <Group
        wrap="nowrap"
        align="flex-start"
        justify="space-between"
        gap="sm"
        p="sm"
      >
        <UnstyledButton
          onClick={() => !inactive && onChange(!checked)}
          style={{ flex: 1, cursor: inactive ? "default" : "pointer" }}
        >
          <RoleCardBody
            roleId={partial ? "log_reader_partial" : "log_reader"}
            checked={checked}
            lock={lock}
            readOnly={readOnly}
            notGrantable={notGrantable}
          />
        </UnstyledButton>
        <PartialReadingSwitch
          checked={partial}
          disabled={inactive}
          blockedReason={
            lock?.kind === "all" ? t("role.partial.blockedAll") : null
          }
          notGrantable={!lock && notGrantable}
          onChange={onPartialChange}
        />
      </Group>
      {partial && (
        <ReadableEntitiesSelector
          repoId={repoRoles.repoId}
          entities={repoRoles.readableEntities ?? []}
          onChange={onEntitiesChange}
          readOnly={readOnly || notGrantable}
        />
      )}
    </Paper>
  );
}
