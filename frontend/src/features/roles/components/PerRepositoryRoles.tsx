import {
  ActionIcon,
  Box,
  Center,
  Group,
  Paper,
  Select,
  Stack,
  Text,
  Tooltip,
} from "@mantine/core";
import { IconFolder, IconPlus, IconTrash } from "@tabler/icons-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { useRoleRepoListQuery } from "../api";
import {
  addRepoRoles,
  removeRepoRoles,
  repoRoleLockReason,
  setRepoLogReaderPartialRole,
  setRepoLogReaderRole,
  setRepoRolesReadableEntities,
  toggleRepoRole,
} from "../engine";
import { useTemporaryHighlight } from "../hooks";
import { RepoRole, RepoRoles, Roles } from "../types";
import { PerRepoLogReaderCard } from "./PerRepoLogReaderCard";
import { RoleCard } from "./RoleCard";

const HIGHLIGHT_DURATION = 1500;

function AddRepoSelect({
  repos,
  disabled,
  notGrantable,
  onAdd,
}: {
  repos: { id: string; name: string }[];
  disabled: boolean;
  // The authenticated user cannot grant roles on any repository
  notGrantable: boolean;
  onAdd: (repoId: string) => void;
}) {
  const { t } = useTranslation();
  const [search, setSearch] = useState("");

  return (
    <Tooltip
      label={t("role.repo.notGrantable")}
      withArrow
      disabled={!notGrantable}
    >
      <Box>
        <Select
          placeholder={t("role.repo.add")}
          disabled={disabled || notGrantable}
          leftSection={<IconPlus size={16} />}
          searchable
          value={null}
          searchValue={search}
          onSearchChange={setSearch}
          data={repos.map((repo) => ({ value: repo.id, label: repo.name }))}
          onChange={(repoId) => {
            if (repoId) {
              onAdd(repoId);
              setSearch("");
            }
          }}
          comboboxProps={{ shadow: "md" }}
        />
      </Box>
    </Tooltip>
  );
}

function PerRepoRolesEntryHeader({
  repoName,
  onRemove,
  readOnly,
  removable,
}: {
  repoName: string;
  onRemove: () => void;
  readOnly: boolean;
  // NB: only relevant when not read-only (the repository cannot be removed if
  // it has roles that cannot be granted by the authenticated user)
  removable: boolean;
}) {
  const { t } = useTranslation();
  return (
    <Group justify="space-between" wrap="nowrap" mb="sm">
      <Group gap="xs" wrap="nowrap">
        <IconFolder size={18} style={{ flexShrink: 0 }} />
        <Text fw={600}>{repoName}</Text>
      </Group>
      {!readOnly && (
        <Tooltip
          label={t("role.repo.notRemovable")}
          withArrow
          disabled={removable}
        >
          <Box>
            <ActionIcon
              variant="subtle"
              color="red"
              onClick={onRemove}
              disabled={!removable}
            >
              <IconTrash size={16} />
            </ActionIcon>
          </Box>
        </Tooltip>
      )}
    </Group>
  );
}

function PerRepoRolesEntry({
  repoName,
  repoRoles,
  roles,
  grantableRoles,
  onChange,
  onRemove,
  highlighted,
  readOnly,
}: {
  repoName: string;
  repoRoles: RepoRoles;
  roles: Roles;
  grantableRoles: RepoRole[];
  onChange: (roles: Roles) => void;
  onRemove: () => void;
  highlighted: boolean;
  readOnly: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const { repoId } = repoRoles;
  // NB: the "not grantable" state is not shown when the whole editor is
  // read-only
  const notGrantable = (role: "log_reader" | "log_writer") =>
    !readOnly && !grantableRoles.includes(role);

  useEffect(() => {
    if (highlighted) {
      ref.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [highlighted]);

  return (
    <Paper
      ref={ref}
      withBorder
      radius="md"
      p="sm"
      style={{
        transition: "border-color 300ms",
        borderColor: highlighted
          ? "var(--mantine-primary-color-filled)"
          : undefined,
      }}
    >
      <PerRepoRolesEntryHeader
        repoName={repoName}
        onRemove={onRemove}
        readOnly={readOnly}
        removable={repoRoles.roles.every((role) =>
          grantableRoles.includes(role),
        )}
      />
      <Stack gap="xs">
        <PerRepoLogReaderCard
          repoRoles={repoRoles}
          lock={repoRoleLockReason(roles, "log_reader")}
          readOnly={readOnly}
          notGrantable={notGrantable("log_reader")}
          onChange={(checked) =>
            onChange(setRepoLogReaderRole(roles, repoId, checked))
          }
          onPartialChange={(partial) =>
            onChange(setRepoLogReaderPartialRole(roles, repoId, partial))
          }
          onEntitiesChange={(entities) =>
            onChange(setRepoRolesReadableEntities(roles, repoId, entities))
          }
        />
        <RoleCard
          roleId="log_writer"
          checked={repoRoles.roles.includes("log_writer")}
          onChange={(checked) =>
            onChange(toggleRepoRole(roles, repoId, "log_writer", checked))
          }
          lock={repoRoleLockReason(roles, "log_writer")}
          readOnly={readOnly}
          notGrantable={notGrantable("log_writer")}
        />
      </Stack>
    </Paper>
  );
}

export function PerRepositoryRoles({
  roles,
  onChange,
  readOnly,
}: {
  roles: Roles;
  onChange: (roles: Roles) => void;
  readOnly: boolean;
}) {
  const { t } = useTranslation();
  const [highlightedRepoId, highlightRepo] =
    useTemporaryHighlight(HIGHLIGHT_DURATION);
  // NB: silent loading and error handling here
  const reposQuery = useRoleRepoListQuery();
  const repos = reposQuery.data ?? [];
  const reposById = new Map(repos.map((repo) => [repo.id, repo]));
  const grantableRepos = repos.filter((repo) => repo.grantableRoles.length > 0);
  const addedRepoIds = new Set(roles.repoRoles.map((r) => r.repoId));

  return (
    <Stack gap="sm">
      <Text size="xs" c="dimmed">
        {t("role.logs.per.intro")}
      </Text>
      {!readOnly && (
        <AddRepoSelect
          repos={grantableRepos.filter((repo) => !addedRepoIds.has(repo.id))}
          disabled={!reposQuery.data}
          notGrantable={repos.length > 0 && grantableRepos.length === 0}
          onAdd={(repoId) => {
            onChange(addRepoRoles(roles, repoId));
            highlightRepo(repoId);
          }}
        />
      )}
      {roles.repoRoles.length === 0 ? (
        <Center py="md">
          <Text size="sm" c="dimmed">
            {t("role.repo.empty")}
          </Text>
        </Center>
      ) : (
        roles.repoRoles.map((repoRoles) => (
          <PerRepoRolesEntry
            key={repoRoles.repoId}
            repoName={reposById.get(repoRoles.repoId)?.name ?? repoRoles.repoId}
            repoRoles={repoRoles}
            roles={roles}
            grantableRoles={
              reposById.get(repoRoles.repoId)?.grantableRoles ?? []
            }
            onChange={onChange}
            onRemove={() => onChange(removeRepoRoles(roles, repoRoles.repoId))}
            highlighted={highlightedRepoId === repoRoles.repoId}
            readOnly={readOnly}
          />
        ))
      )}
    </Stack>
  );
}
