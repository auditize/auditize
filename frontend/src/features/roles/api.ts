import { useQuery } from "@tanstack/react-query";

import { getAllPagePaginatedItems } from "@/utils/api";

import { RepoRole } from "./types";

export interface RoleRepo {
  id: string;
  name: string;
  // The roles that the authenticated user can grant (or revoke) on the
  // repository
  grantableRoles: RepoRole[];
}

async function getAllRoleRepos(): Promise<RoleRepo[]> {
  return await getAllPagePaginatedItems<RoleRepo>("/roles/repos");
}

export function useRoleRepoListQuery() {
  return useQuery({
    // NB: the "repos" prefix is required to be invalidated on repository changes
    queryKey: ["repos", "available-for-roles"],
    queryFn: () => getAllRoleRepos(),
  });
}
