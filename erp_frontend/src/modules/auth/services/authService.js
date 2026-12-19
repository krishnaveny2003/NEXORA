import { authApi } from "@/shared/services/axios";

/** Sign in with username/email and password. */
export async function signIn(credentials) {
  const { data } = await authApi.post("/auth/sign-in", credentials);
  return data;
}

/** Issue a new access token from the current Bearer JWT (may be expired). */
export async function refreshToken() {
  const { data } = await authApi.post("/auth/refresh");
  return data;
}

/** Register a new user. */
export async function signUp(payload) {
  const { data } = await authApi.post("/auth/sign-up", payload);
  return data;
}

/** Fetch user by username (current user must match unless admin). */
export async function getUserByUsername(username) {
  const { data } = await authApi.get(`/users/me/by-username/${username}`);
  return data;
}

/** List all users (admin only). */
export async function fetchAllUsers() {
  const { data } = await authApi.get("/users");
  return data;
}

/** Get a single user by id (admin only). */
export async function fetchUserById(userId) {
  const { data } = await authApi.get(`/users/${userId}`);
  return data;
}

/** Create a user account directly (admin only). */
export async function adminCreateUser(payload) {
  const { data } = await authApi.post("/users/admin/create", payload);
  return data;
}

/** Update a user's role (admin only). */
export async function adminUpdateUserRole(userId, role) {
  const { data } = await authApi.patch(`/users/${userId}/role`, { role });
  return data;
}

/** Update a user's department (admin only). */
export async function adminUpdateUserDepartment(userId, department) {
  const { data } = await authApi.patch(`/users/${userId}/department`, { department });
  return data;
}

/** Delete a user account (admin only). */
export async function adminDeleteUser(userId) {
  await authApi.delete(`/users/${userId}`);
}
