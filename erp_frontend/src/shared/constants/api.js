/**
 * API base paths. In dev, Vite proxies these to backend ports (see vite.config.js).
 * In Docker/nginx production, same paths are proxied to microservices.
 */
export const API_BASES = {
  auth: import.meta.env.VITE_AUTH_API || "/api/auth",
  purchase: import.meta.env.VITE_PURCHASE_API || "/api/purchase",
  inventory: import.meta.env.VITE_INVENTORY_API || "/api/inventory",
  production: import.meta.env.VITE_PRODUCTION_API || "/api/production",
  sales: import.meta.env.VITE_SALES_API || "/api/sales",
  analytics: import.meta.env.VITE_ANALYTICS_API || "/api/analytics",
};

export const TOKEN_KEY = "erp_access_token";
export const USER_KEY = "erp_user";
