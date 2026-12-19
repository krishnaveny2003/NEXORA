/** Decode JWT payload without verification (UI hints only; API enforces RBAC). */
export function decodeJwtPayload(token) {
  if (!token || typeof token !== "string") {
    return null;
  }
  const parts = token.split(".");
  if (parts.length < 2) {
    return null;
  }
  try {
    const json = atob(parts[1].replace(/-/g, "+").replace(/_/g, "/"));
    return JSON.parse(json);
  } catch {
    return null;
  }
}

/** True when token is missing, unreadable, or past exp. */
export function isTokenExpired(token, skewSeconds = 30) {
  const payload = decodeJwtPayload(token);
  if (!payload?.exp) {
    return true;
  }
  return Date.now() >= (payload.exp - skewSeconds) * 1000;
}

/** True when token should be refreshed proactively (expired or expiring soon). */
export function shouldRefreshToken(token, withinMs = 5 * 60 * 1000) {
  const payload = decodeJwtPayload(token);
  if (!payload?.exp) {
    return Boolean(token);
  }
  return Date.now() >= payload.exp * 1000 - withinMs;
}
