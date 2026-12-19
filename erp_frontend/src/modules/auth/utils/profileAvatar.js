import { AVATAR_KEY_PREFIX } from "@/shared/constants/profile";

/** Build localStorage key for a user's avatar image. */
export function avatarStorageKey(userId) {
  return `${AVATAR_KEY_PREFIX}${userId}`;
}

/** Load saved avatar data URL for user, or null. */
export function getStoredAvatar(userId) {
  if (!userId) return null;
  return localStorage.getItem(avatarStorageKey(userId));
}

/** Persist avatar data URL (JPEG/PNG base64) for user. */
export function saveStoredAvatar(userId, dataUrl) {
  if (!userId) return;
  localStorage.setItem(avatarStorageKey(userId), dataUrl);
}

/** Remove saved avatar for user. */
export function clearStoredAvatar(userId) {
  if (!userId) return;
  localStorage.removeItem(avatarStorageKey(userId));
}

/** User initials for fallback avatar label. */
export function getUserInitials(user) {
  if (!user) return "?";
  const first = (user.first_name || "").trim().charAt(0);
  const last = (user.last_name || "").trim().charAt(0);
  const initials = `${first}${last}`.toUpperCase();
  return initials || (user.username || "?").charAt(0).toUpperCase();
}

/** Read image file and return a data URL (max size enforced by caller). */
export function readImageAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("Failed to read image"));
    reader.readAsDataURL(file);
  });
}
