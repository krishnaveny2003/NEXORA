import { authApi } from "@/shared/services/axios";

/** Refresh profile from server by username. */
export async function fetchProfileByUsername(username) {
  const { data } = await authApi.get(`/users/me/by-username/${encodeURIComponent(username)}`);
  return data;
}

/** Update first and/or last name. */
export async function changeName(payload) {
  const { data } = await authApi.patch("/users/me/name", payload);
  return data;
}

/** Update username. */
export async function changeUsername(payload) {
  const { data } = await authApi.patch("/users/me/username", payload);
  return data;
}

/** Update password (204 No Content). */
export async function changePassword(payload) {
  await authApi.patch("/users/me/password", payload);
}
