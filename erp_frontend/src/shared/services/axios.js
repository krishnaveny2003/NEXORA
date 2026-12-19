import axios from "axios";
import { API_BASES, TOKEN_KEY } from "@/shared/constants/api";

/** Read stored bearer token. */
export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

/** Attach Authorization header to an axios instance. */
function attachAuthInterceptor(client) {
  client.interceptors.request.use((config) => {
    const token = getStoredToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });
  return client;
}

/** Create an axios client for a microservice base path. */
export function createApiClient(baseURL) {
  const client = axios.create({
    baseURL,
    headers: { "Content-Type": "application/json" },
  });
  return attachAuthInterceptor(client);
}

export const authApi = createApiClient(API_BASES.auth);
export const purchaseApi = createApiClient(API_BASES.purchase);
export const inventoryApi = createApiClient(API_BASES.inventory);
export const productionApi = createApiClient(API_BASES.production);
export const salesApi = createApiClient(API_BASES.sales);
export const analyticsApi = createApiClient(API_BASES.analytics);
