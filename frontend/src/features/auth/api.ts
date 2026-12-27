import { Permissions, Roles } from "@/features/roles";
import { reqGet, reqPost } from "@/utils/api";

export type CurrentUserInfo = {
  id: string;
  firstName: string;
  lastName: string;
  email: string;
  lang: string;
  roles: Roles;
  permissions: Permissions;
};

export async function logIn(
  email: string,
  password: string,
  lang?: string,
): Promise<CurrentUserInfo> {
  return await reqPost(
    "/auth/user/login2",
    {
      email,
      password,
    },
    { lang },
  );
}

export async function logOut(): Promise<void> {
  await reqPost("/auth/user/logout", {});
}

export async function getCurrentUserInfo(): Promise<CurrentUserInfo> {
  return reqGet("/users/me2");
}

export async function forgotPassword(
  email: string,
  lang?: string,
): Promise<void> {
  return reqPost("/users/forgot-password", { email }, { lang });
}
