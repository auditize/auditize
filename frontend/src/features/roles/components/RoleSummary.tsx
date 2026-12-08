import { Fragment } from "react";
import { useTranslation } from "react-i18next";

import { GlobalRole, RepoRole, Roles } from "../types";

// Same order as in the roles editor
const ROLE_ORDER: GlobalRole[] = [
  "admin",
  "config_viewer",
  "user_manager",
  "apikey_manager",
  "repo_manager",
  "log_reader",
  "log_writer",
];

// Per repository roles that stand for a global role in the summary
const REPO_ROLES_BY_GLOBAL_ROLE: Partial<Record<GlobalRole, RepoRole[]>> = {
  log_reader: ["log_reader", "log_reader_partial"],
  log_writer: ["log_writer"],
};

export function RoleSummary({ roles }: { roles: Roles }) {
  const { t } = useTranslation();

  const labels = ROLE_ORDER.flatMap((role) => {
    const name = t(`role.roles.${role}.name`);
    if (roles.globalRoles.includes(role)) {
      return [role === "admin" ? <b>{name}</b> : name];
    }
    const repoRoles = REPO_ROLES_BY_GLOBAL_ROLE[role] ?? [];
    if (
      roles.repoRoles.some((r) =>
        r.roles.some((repoRole) => repoRoles.includes(repoRole)),
      )
    ) {
      return [t("role.summary.selectedRepos", { role: name })];
    }
    return [];
  });

  if (labels.length === 0) {
    return <i>{t("role.summary.none")}</i>;
  }

  return labels.map((label, i) => (
    <Fragment key={i}>
      {i > 0 && ", "}
      {label}
    </Fragment>
  ));
}
