import {
  ActionIcon,
  Center,
  Group,
  Paper,
  Select,
  Stack,
  Text,
} from "@mantine/core";
import { IconFolder, IconPlus, IconTrash } from "@tabler/icons-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { useAssignableRepoListQuery } from "@/features/repo";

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
import { RepoRoles, Roles } from "../types";
import { PerRepoLogReaderCard } from "./PerRepoLogReaderCard";
import { RoleCard } from "./RoleCard";

const HIGHLIGHT_DURATION = 1500;

function AddRepoSelect({
  repos,
  onAdd,
}: {
  repos: { id: string; name: string }[];
  onAdd: (repoId: string) => void;
}) {
  const { t } = useTranslation();
  const [search, setSearch] = useState("");

  return (
    <Select
      placeholder={t("role.repo.add")}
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
  );
}

function PerRepoRolesEntryHeader({
  repoName,
  onRemove,
  readOnly,
}: {
  repoName: string;
  onRemove: () => void;
  readOnly: boolean;
}) {
  return (
    <Group justify="space-between" wrap="nowrap" mb="sm">
      <Group gap="xs" wrap="nowrap">
        <IconFolder size={18} style={{ flexShrink: 0 }} />
        <Text fw={600}>{repoName}</Text>
      </Group>
      {!readOnly && (
        <ActionIcon variant="subtle" color="red" onClick={onRemove}>
          <IconTrash size={16} />
        </ActionIcon>
      )}
    </Group>
  );
}

function PerRepoRolesEntry({
  repoName,
  repoRoles,
  roles,
  onChange,
  onRemove,
  highlighted,
  readOnly,
}: {
  repoName: string;
  repoRoles: RepoRoles;
  roles: Roles;
  onChange: (roles: Roles) => void;
  onRemove: () => void;
  highlighted: boolean;
  readOnly: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const { repoId } = repoRoles;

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
      />
      <Stack gap="xs">
        <PerRepoLogReaderCard
          repoRoles={repoRoles}
          lock={repoRoleLockReason(roles, "log_reader")}
          readOnly={readOnly}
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
  const reposQuery = useAssignableRepoListQuery();
  const repos = reposQuery.data ?? [];
  const repoNames = Object.fromEntries(
    repos.map((repo) => [repo.id, repo.name]),
  );
  const addedRepoIds = new Set(roles.repoRoles.map((r) => r.repoId));

  return (
    <Stack gap="sm">
      <Text size="xs" c="dimmed">
        {t("role.logs.per.intro")}
      </Text>
      {!readOnly && (
        <AddRepoSelect
          repos={repos.filter((repo) => !addedRepoIds.has(repo.id))}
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
            repoName={repoNames[repoRoles.repoId] ?? repoRoles.repoId}
            repoRoles={repoRoles}
            roles={roles}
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
