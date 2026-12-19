import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

/** Dev proxy: same-origin API paths (no CORS). See shared/constants/api.js */
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api/auth": {
        target: "http://127.0.0.1:8005",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/auth/, "/api/v1"),
      },
      "/api/purchase": {
        target: "http://127.0.0.1:8001",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/purchase/, "/api/v1"),
      },
      "/api/inventory": {
        target: "http://127.0.0.1:8002",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/inventory/, "/api/v1"),
      },
      "/api/production": {
        target: "http://127.0.0.1:8003",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/production/, "/api/v1"),
      },
      "/api/sales": {
        target: "http://127.0.0.1:8004",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/sales/, "/api/v1"),
      },
      "/api/analytics": {
        target: "http://127.0.0.1:8010",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/analytics/, "/api/v1"),
      },
    },
  },
});
