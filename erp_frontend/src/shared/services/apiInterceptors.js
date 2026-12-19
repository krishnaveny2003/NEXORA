import { refreshSession } from "@/modules/auth/authSlice";
import { logout } from "@/modules/auth/authSlice";
import {
  authApi,
  getStoredToken,
  inventoryApi,
  productionApi,
  purchaseApi,
  salesApi,
} from "@/shared/services/axios";

const API_CLIENTS = [authApi, purchaseApi, inventoryApi, productionApi, salesApi];

let refreshPromise = null;

function isAuthFailure(error) {
  if (error.response?.status !== 401) {
    return false;
  }
  const detail = error.response?.data?.detail;
  const text = typeof detail === "string" ? detail : "";
  return (
    text.includes("Invalid or expired token") ||
    text.includes("Not authenticated") ||
    text === "Could not validate credentials"
  );
}

function shouldSkipRetry(config) {
  const url = config?.url || "";
  return url.includes("/auth/sign-in") || url.includes("/auth/sign-up") || url.includes("/auth/refresh");
}

/** On 401, refresh JWT once and retry; otherwise clear session and send user to login. */
export function setupApiInterceptors(getStore) {
  API_CLIENTS.forEach((client) => {
    client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const config = error.config;
        if (!config || config._retry || shouldSkipRetry(config) || !isAuthFailure(error)) {
          return Promise.reject(error);
        }

        const token = getStoredToken();
        if (!token) {
          getStore().dispatch(logout());
          return Promise.reject(error);
        }

        if (!refreshPromise) {
          refreshPromise = getStore()
            .dispatch(refreshSession())
            .finally(() => {
              refreshPromise = null;
            });
        }

        const result = await refreshPromise;
        if (!refreshSession.fulfilled.match(result)) {
          getStore().dispatch(logout());
          if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
            window.location.assign("/login?session=expired");
          }
          return Promise.reject(error);
        }

        config._retry = true;
        config.headers.Authorization = `Bearer ${getStoredToken()}`;
        return client.request(config);
      }
    );
  });
}
