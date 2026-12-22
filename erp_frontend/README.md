# ERP Frontend

React SPA for NEXORA (purchasing, stock, production, sales, auth, analytics and security dashboards).

Vite + React · shadcn/ui · Docker host port **3080**

---

## Stack

- React 18, React Router, Redux Toolkit, react-i18next (en / fr / ar)
- Axios clients per service (`/api/auth`, `/api/purchase`, … `/api/sales`, `/api/analytics`)
- Tailwind + shadcn/ui

## Scripts

```bash
cd erp_frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api/*)
npm run build
npm run lint
npm test             # vitest
```

## Run with Docker

```bash
# from repo root
docker compose up -d --build erp_frontend
```

Open **http://localhost:3080/**

## Project structure

```text
erp_frontend/
├── src/
│   ├── app/                 router, store
│   ├── modules/
│   │   ├── auth/
│   │   ├── dashboard/
│   │   ├── purchase/
│   │   ├── inventory/
│   │   ├── production/
│   │   └── sales/
│   ├── shared/              DataTable, Detail pages, axios, i18n
│   └── i18n/locales/
├── nginx.conf               proxies /api/* → microservices
└── vite.config.js
```

## API map

| Base | Service |
|------|---------|
| `/api/auth` | Auth :8005 |
| `/api/purchase` | Purchase :8001 |
| `/api/inventory` | Inventory :8002 |
| `/api/production` | Production :8003 |
| `/api/sales` | Sales :8004 |
| `/api/analytics` | Analytics :8010 (soft-fail if down) |

## Auth & RBAC

- JWT in `localStorage`; refresh on 401
- `modules/auth/permissions.js` — module access flags
- Routes guarded with `RequireModuleAccess`
- Admin (`role=admin`) sees all modules
- Row detail pages: `/:module/:entity/:id`

## Dashboard shell

- The responsive Deep Navy sidebar preserves permission-filtered routes, includes a collapsible desktop layout, and keeps profile/logout actions connected to the existing auth flow.
- The navbar search forwards queries to existing module filters on the Sales, Purchasing, Inventory, and Production list pages. It does not provide global search results; other pages explain that module-list search is unavailable.
- The notification bell uses the existing pending Inventory validation inbox for accounts with Inventory access. No unread count or mark-as-read action is available from the API.
- The profile menu links to Profile and Logout. A Settings route is not currently implemented.
- Dashboard buttons and headings use the NEXORA palette; the app typography remains IBM Plex Sans (with IBM Plex Sans Arabic for RTL).

## Environment (optional)

| Variable | Default |
|----------|---------|
| `VITE_AUTH_API` | `/api/auth` |
| `VITE_PURCHASE_API` | `/api/purchase` |
| `VITE_INVENTORY_API` | `/api/inventory` |
| `VITE_PRODUCTION_API` | `/api/production` |
| `VITE_SALES_API` | `/api/sales` |
| `VITE_ANALYTICS_API` | `/api/analytics` |
