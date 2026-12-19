# ERP backend services

FastAPI microservices with **one PostgreSQL database per service**. Compose, env, and networking live at the **repository root**.

| Path | Role | API port | DB port |
|------|------|----------|---------|
| [`common/`](common/) | Shared logging, secrets, metrics, JWT helpers | — | — |
| [`auth_service/`](auth_service/) | Users, JWT, departments/roles | 8005 | 5437 |
| [`purchase_service/`](purchase_service/) | Materials, providers, purchase lifecycle | 8001* | 5433 |
| [`inventory_service/`](inventory_service/) | Lots, history, receipt validation | 8002 | 5434 |
| [`production_service/`](production_service/) | Intermediary / final / waste | 8003 | 5435 |
| [`sales_service/`](sales_service/) | Catalog, sales, void | 8004 | 5436 |

\* Host publish may use `PURCHASE_SERVICE_PORT` (often `8011` → container `8001`).

## Run

```bash
# From repository root (~/ERP)
cp .env.example .env   # first time
docker compose up -d --build
```

Images build from `erp_backend/` via [`common/Dockerfile.service`](common/Dockerfile.service) (copies `common/` + the service).

| Probe | URL |
|-------|-----|
| Health | `GET http://localhost:<port>/health` |
| Metrics | `GET http://localhost:<port>/metrics` |
| OpenAPI | `http://localhost:<port>/docs` |

## Cross-cutting

- **RBAC:** JWT claims `department` + `role` from auth
- **Internal calls:** `X-Service-Key` (`INTERNAL_SERVICE_KEY`)
- **Money/qty:** `NUMERIC` / `Decimal` in OLTP
- **Migrations:** `db/schema_sync.py` at boot + Alembic under each service

Per-service details: `*/README.md`
