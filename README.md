<p align="center">
  <img src="erp_frontend/public/ethos-logo.png" alt="Ethos ERP" width="360" />
</p>

# ERP System

Modular ERP platform with a React frontend and FastAPI microservices for purchasing, inventory, production, sales, authentication, and analytics.

## Screenshots

<p align="center">
  <img src="./assets/screenshots/ethos-erp-dashboard.png" alt="Dashboard" width="800" />
</p>

<p align="center">
  <img src="./assets/screenshots/ethos-erp-purchasing.png" alt="Purchasing" width="800" />
</p>

<p align="center">
  <img src="./assets/screenshots/ethos-erp-stock.png" alt="Stock" width="800" />
</p>

<p align="center">
  <img src="./assets/screenshots/ethos-erp-production.png" alt="Production" width="800" />
</p>

<p align="center">
  <img src="./assets/screenshots/ethos-erp-sales.png" alt="Sales" width="800" />
</p>

<p align="center">
  <img src="./assets/screenshots/ethos-erp-login.png" alt="Sign in" width="800" />
</p>

## Features

- Unified ERP workflows across purchasing, inventory, production, and sales
- Frontend module-based UI with RBAC-aware navigation and row detail pages
- Role-based access control via auth-service JWT claims (`department` + `role`)
- Admin role with full access across modules
- Analytics KPI API (optional ETL / Airflow profiles)
- AI assistant (OCR, summarization, activity inspection) — planned

## Tech stack

- Frontend: React + Vite + Redux Toolkit + Tailwind/shadcn
- Backend: FastAPI microservices
- Database: PostgreSQL (one DB per service)
- Analytics: FastAPI KPI API + optional PySpark ETL / Airflow
- Containerization: Docker Compose

## Run all services

From the repository root (uses root [`docker-compose.yml`](docker-compose.yml) — backend, frontend, and analytics):

```bash
cp .env.example .env   # first time only
docker compose up -d --build
```

| Command | Purpose |
|---------|---------|
| `docker compose up -d --build` | Start full stack (APIs, DBs, frontend `:3080`, analytics API `:8010`) |
| `docker compose --profile etl run --rm etl_runner` | Re-run PySpark ETL into analytics warehouse |
| `docker compose --profile airflow up -d` | Optional Airflow UI (`:8080`) |
| `docker compose ps` | Status |
| `docker compose down` | Stop stack |

Open the UI at [http://localhost:3080](http://localhost:3080).

| Doc | Purpose |
|-----|---------|
| `.env` | Unified env file (one comment per variable) |
| `.env.example` | Template for `.env` |

## Services

| Service | API (dev) | Folder |
|---------|-----------|--------|
| Purchase | 8001 (host via `PURCHASE_SERVICE_PORT`) | `erp_backend/purchase_service/` |
| Inventory | 8002 | `erp_backend/inventory_service/` |
| Production | 8003 | `erp_backend/production_service/` |
| Sales | 8004 | `erp_backend/sales_service/` |
| Auth | 8005 | `erp_backend/auth_service/` |
| Frontend | 3080 (docker) / 5173 (vite) | `erp_frontend/` |
| Analytics API | 8010 | `erp-analytics/` |
| Analytics DB | 5438 | `erp-analytics/` |

## Repository layout

```
ERP/
├── docker-compose.yml
├── .env.example
├── assets/screenshots/          # README screenshots (must be committed)
├── erp_frontend/
├── erp-analytics/
└── erp_backend/
    ├── common/                  # shared logging, JWT helpers, secrets, metrics
    ├── purchase_service/
    ├── inventory_service/
    ├── production_service/
    ├── sales_service/
    └── auth_service/
```

### Hardening notes

- Money/qty: `NUMERIC` + Decimal (not float)
- Secrets: non-dev `APP_ENV` refuses weak `JWT_SECRET` / `INTERNAL_SERVICE_KEY`
- Observability: JSON logs + `X-Request-ID`, `/metrics`, optional `SENTRY_DSN`
- Migrations: Alembic per service + boot `schema_sync`

Each backend service can be run from its own folder. Frontend can run with `npm run dev` in `erp_frontend/`.
