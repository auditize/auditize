import { Select, Stack, TextInput } from "@mantine/core";
import { isEmail, isNotEmpty, useForm, UseFormReturnType } from "@mantine/form";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";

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

import { createUser, getUser, updateUser } from "../api";

function useUserForm(values: { name?: string }) {
  const { t } = useTranslation();
  return useForm({
    initialValues: {
      firstName: "",
      lastName: "",
      email: "",
      lang: "en",
      ...values,
    },
    validate: {
      firstName: isNotEmpty(t("user.form.firstName.required")),
      lastName: isNotEmpty(t("user.form.lastName.required")),
      email: isEmail(t("user.form.email.required")),
    },
  });
}

function useUserEditorState(opened: boolean) {
  const form = useUserForm({});

  useEffect(() => {
    if (!opened) {
      form.reset();
    }
  }, [opened]);

  return { form };
}

function UserEditor({
  form,
  selectedTab,
  onTabChange,
  rolesState,
  readOnly = false,
}: {
  form: UseFormReturnType<any>;
  selectedTab: RoleManagementTab;
  onTabChange: (tab: RoleManagementTab) => void;
  rolesState: ReturnType<typeof useRolesEditorState>;
  readOnly?: boolean;
}) {
  const { t } = useTranslation();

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
        <TextInput
          label={t("user.form.firstName.label")}
          placeholder={t("user.form.firstName.placeholder")}
          data-autofocus
          {...form.getInputProps("firstName")}
          disabled={readOnly}
        />
        <TextInput
          label={t("user.form.lastName.label")}
          placeholder={t("user.form.lastName.placeholder")}
          data-autofocus
          {...form.getInputProps("lastName")}
          disabled={readOnly}
        />
        <TextInput
          label={t("user.form.email.label")}
          placeholder={t("user.form.email.placeholder")}
          data-autofocus
          {...form.getInputProps("email")}
          disabled={readOnly}
        />
        <Select
          label={t("user.form.language.label")}
          data={[
            { value: "en", label: t("language.en") },
            { value: "fr", label: t("language.fr") },
          ]}
          allowDeselect={false}
          {...form.getInputProps("lang")}
          disabled={readOnly}
          comboboxProps={{ shadow: "md" }}
        />
      </Stack>
    </WithRoleManagement>
  );
}

export function UserCreation({
  opened,
  onClose,
}: {
  opened?: boolean;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const { form } = useUserEditorState(!!opened);
  const rolesState = useRolesEditorState(!!opened);
  const [selectedTab, setSelectedTab] = useRoleManagementTabState(!!opened);

  return (
    <ResourceCreation
      title={t("user.create.title")}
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
        createUser({
          ...form.values,
          roles: rolesState.roles,
        })
      }
      queryKeyForInvalidation={["users"]}
    >
      <UserEditor
        form={form}
        selectedTab={selectedTab}
        onTabChange={setSelectedTab}
        rolesState={rolesState}
      />
    </ResourceCreation>
  );
}

export function UserEdition({
  userId,
  onClose,
  readOnly,
}: {
  userId: string | null;
  onClose: () => void;
  readOnly: boolean;
}) {
  const { t } = useTranslation();
  const { form } = useUserEditorState(!!userId);
  const rolesState = useRolesEditorState(!!userId);
  const [selectedTab, setSelectedTab] = useRoleManagementTabState(!!userId);

  return (
    <ResourceEdition
      resourceId={userId}
      onClose={onClose}
      queryKeyForLoad={["user", userId]}
      queryFnForLoad={() => getUser(userId!)}
      onDataLoaded={(data) => {
        const { firstName, lastName, email, lang } = data;
        form.setValues({ firstName, lastName, email, lang });
        rolesState.setRoles(data.roles);
      }}
      title={t("user.edit.title")}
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
        updateUser(userId!, {
          ...form.values,
          roles: rolesState.roles,
        })
      }
      queryKeyForInvalidation={["users"]}
      disabledSaving={readOnly}
    >
      <UserEditor
        form={form}
        selectedTab={selectedTab}
        onTabChange={setSelectedTab}
        rolesState={rolesState}
        readOnly={readOnly}
      />
    </ResourceEdition>
  );
}
