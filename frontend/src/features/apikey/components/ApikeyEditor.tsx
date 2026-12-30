import { ActionIcon, Stack, TextInput } from "@mantine/core";
import { isNotEmpty, useForm, UseFormReturnType } from "@mantine/form";
import { IconRefresh } from "@tabler/icons-react";
import { useMutation } from "@tanstack/react-query";
import { t } from "i18next";
import { ReactElement, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { CopyIcon } from "@/components/CopyIcon";
import { ApiErrorMessage } from "@/components/ErrorMessage";
import {
  ResourceCreation,
  ResourceEdition,
} from "@/components/ResourceManagement";
import {
  RoleManagementTab,
  useRoleManagementTabState,
  useRolesEditorState,
  WithRoleManagement,
} from "@/features/roles";

import {
  createApikey,
  getApikey,
  regenerateApikey,
  updateApikey,
} from "../api";

function useApikeyForm() {
  const { t } = useTranslation();
  return useForm({
    initialValues: {
      name: "",
    },
    validate: {
      name: isNotEmpty(t("apikey.form.name.required")),
    },
  });
}

function useApiKeyEditorState(opened: boolean) {
  const form = useApikeyForm();

  useEffect(() => {
    if (!opened) {
      form.reset();
    }
  }, [opened]);

  return { form };
}

function BaseApikeyForm({
  form,
  readOnly,
}: {
  form: ReturnType<typeof useApikeyForm>;
  readOnly: boolean;
}) {
  const { t } = useTranslation();
  return (
    <>
      <TextInput
        label={t("apikey.form.name.label")}
        placeholder={t("apikey.form.name.placeholder")}
        data-autofocus
        disabled={readOnly}
        {...form.getInputProps("name")}
      />
    </>
  );
}

function ApikeyEditor({
  form,
  selectedTab,
  onTabChange,
  rolesState,
  children,
  readOnly = false,
}: {
  form: UseFormReturnType<any>;
  selectedTab: RoleManagementTab;
  onTabChange: (tab: RoleManagementTab) => void;
  rolesState: ReturnType<typeof useRolesEditorState>;
  children: React.ReactNode;
  readOnly?: boolean;
}) {
  return (
    <WithRoleManagement
      selectedTab={selectedTab}
      onTabChange={onTabChange}
      roles={rolesState.roles}
      onRolesChange={rolesState.setRoles}
      rolesValidationAttempt={rolesState.validationAttempt}
      readOnly={readOnly}
    >
      <Stack gap={"sm"}>
        <BaseApikeyForm form={form} readOnly={readOnly} />
        {children}
      </Stack>
    </WithRoleManagement>
  );
}

function Secret({
  value,
  button,
  highlighted = false,
}: {
  value: string;
  button?: ReactElement;
  highlighted?: boolean;
}) {
  const { t } = useTranslation();
  return (
    <TextInput
      label={t("apikey.form.key.label")}
      disabled
      value={value}
      rightSection={button}
      styles={
        highlighted
          ? {
              input: {
                borderColor: "var(--mantine-color-green-6)",
                borderWidth: "2px",
              },
            }
          : undefined
      }
    />
  );
}

function SecretCreation({ value }: { value: string | null }) {
  const { t } = useTranslation();
  return (
    <Secret
      value={value || t("apikey.form.key.placeholder.create")}
      button={value ? <CopyIcon value={value} /> : undefined}
      highlighted={!!value}
    />
  );
}

function SecretUpdate({ apikeyId }: { apikeyId: string }) {
  const { t } = useTranslation();
  const [secret, setSecret] = useState<string | null>(null);
  const mutation = useMutation({
    mutationFn: () => regenerateApikey(apikeyId),
    onSuccess: (value) => setSecret(value),
  });

  if (secret) {
    return <Secret value={secret} button={<CopyIcon value={secret} />} />;
  } else {
    return (
      <>
        <Secret
          value={t("apikey.form.key.placeholder.update")}
          button={
            <ActionIcon
              onClick={() => mutation.mutate()}
              variant="subtle"
              size="sm"
            >
              <IconRefresh />
            </ActionIcon>
          }
        />
        <ApiErrorMessage error={mutation.error} />
      </>
    );
  }
}

export function ApikeyCreation({
  opened,
  onClose,
}: {
  opened?: boolean;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const { form } = useApiKeyEditorState(!!opened);
  const rolesState = useRolesEditorState(!!opened);
  const [secret, setSecret] = useState<string | null>(null);
  const [selectedTab, setSelectedTab] = useRoleManagementTabState(!!opened);

  useEffect(() => {
    if (!opened) {
      setSecret(null);
    }
  }, [opened]);

  return (
    <ResourceCreation
      title={t("apikey.create.title")}
      opened={!!opened}
      onClose={onClose}
      onSubmit={(handleSubmit) =>
        form.onSubmit(
          () =>
            rolesState.validateRoles()
              ? handleSubmit()
              : setSelectedTab("roles"),
          () => setSelectedTab("general"),
        )
      }
      onSave={() =>
        createApikey({
          ...form.values,
          roles: rolesState.roles,
        })
      }
      onSaveSuccess={(data) => {
        const [_, key] = data as [string, string];
        setSelectedTab("general");
        setSecret(key);
      }}
      queryKeyForInvalidation={["apikeys"]}
      disabledSaving={!!secret}
    >
      <ApikeyEditor
        form={form}
        selectedTab={selectedTab}
        onTabChange={setSelectedTab}
        rolesState={rolesState}
        readOnly={!!secret}
      >
        <SecretCreation value={secret} />
      </ApikeyEditor>
    </ResourceCreation>
  );
}

export function ApikeyEdition({
  apikeyId,
  onClose,
  readOnly,
}: {
  apikeyId: string | null;
  onClose: () => void;
  readOnly: boolean;
}) {
  const { form } = useApiKeyEditorState(!!apikeyId);
  const rolesState = useRolesEditorState(!!apikeyId);
  const [selectedTab, setSelectedTab] = useRoleManagementTabState(!!apikeyId);

  return (
    <ResourceEdition
      resourceId={apikeyId}
      onClose={onClose}
      queryKeyForLoad={["apikey", apikeyId]}
      queryFnForLoad={() => getApikey(apikeyId!)}
      onDataLoaded={(data) => {
        const { name } = data;
        form.setValues({ name });
        rolesState.setRoles(data.roles);
      }}
      title={t("apikey.edit.title")}
      onSubmit={(handleSubmit) =>
        form.onSubmit(
          () =>
            rolesState.validateRoles()
              ? handleSubmit()
              : setSelectedTab("roles"),
          () => setSelectedTab("general"),
        )
      }
      onSave={() =>
        updateApikey(apikeyId!, {
          ...form.values,
          roles: rolesState.roles,
        })
      }
      queryKeyForInvalidation={["apikeys"]}
      disabledSaving={readOnly}
    >
      <ApikeyEditor
        form={form}
        selectedTab={selectedTab}
        onTabChange={setSelectedTab}
        rolesState={rolesState}
        readOnly={readOnly}
      >
        {!readOnly && <SecretUpdate apikeyId={apikeyId!} />}
      </ApikeyEditor>
    </ResourceEdition>
  );
}
