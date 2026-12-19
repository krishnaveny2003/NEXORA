# ERP Analytics

Analytics and data-engineering layer for the [ERP monorepo](../). It copies operational data from the OLTP microservice databases into a dedicated **analytics PostgreSQL** warehouse (`mart.*` denormalized tables), processes it with **PySpark**, orchestrates loads with **Apache Airflow** (optional), and exposes **KPI REST APIs** via **FastAPI** for dashboards.

Included in the **root** [`docker-compose.yml`](../docker-compose.yml) (`analytics_api` :8010, `analytics_db` :5438). Optional profiles: `etl`, `airflow`.

**Note:** Dashboard KPIs use purchasing/sales/inventory/production/auth domains.

---

## Table of contents

1. [Goals](#goals)
2. [Architecture](#architecture)
3. [Technology stack](#technology-stack)
4. [Project layout](#project-layout)
5. [Analytics warehouse](#analytics-warehouse)
6. [ETL pipeline (PySpark)](#etl-pipeline-pyspark)
7. [Prerequisites](#prerequisites)
8. [Configuration](#configuration)
9. [Running with Docker](#running-with-docker)
10. [Apache Airflow](#apache-airflow)
11. [FastAPI — KPI & admin endpoints](#fastapi--kpi--admin-endpoints)
12. [Local development (without Docker for code)](#local-development-without-docker-for-code)
13. [Testing](#testing)
14. [Troubleshooting](#troubleshooting)
15. [Frontend integration](#frontend-integration)

---

## Goals

| Goal | How it is met |
|------|----------------|
| Decouple reporting from OLTP service DBs | Read-only JDBC extract; services stay unchanged |
| Serving-friendly shapes | Denormalized `mart.*` tables (+ `etl.*` metadata) |
| Repeatable loads | Domain extract → transform → load (watermarks in `etl.domain_watermarks`) |
| Orchestration | Airflow DAG `erp_analytics_full_etl` (optional profile) |
| On-demand refresh | `POST /api/v1/admin/etl/run` or `docker compose --profile etl run --rm etl_runner` |
| Dashboard KPIs | FastAPI `:8010` queried by the React frontend |

---

## Architecture

```mermaid
flowchart TB
  subgraph sources [ERP service databases]
    A[auth_db]
    P[Purchasing_db]
    I[Inventory_db]
    PR[production_db]
    S[sales_db]
  end

  subgraph orchestration [Orchestration]
    AF[Airflow scheduler]
    API_ETL[POST /admin/etl/run]
  end

  subgraph etl [PySpark ETL - extractor_loader]
    E[Extract JDBC]
    T[Transform clean_tables]
    L[Load JDBC]
  end

  subgraph warehouse [analytics_db PostgreSQL]
    W1[mart.auth_users]
    W2[mart.purchasing_enriched]
    W3[mart.inventory_*]
    W4[mart.production_*]
    W5[mart.sales_enriched]
    W6[mart.supply_chain]
    W7[etl.pipeline_runs / watermarks]
  end

  subgraph serve [Serving]
    F[FastAPI :8010]
    UI[React ERP frontend]
  end

  A & P & I & PR & S --> E
  AF --> E
  API_ETL --> E
  E --> T --> L --> W1 & W2 & W3 & W4 & W5 & W6 & W7
  W2 & W5 --> F --> UI
```

**Data flow (per domain):**

1. **Extract** — Spark reads source tables via JDBC (`extractor_loader/extract/`).
2. **Transform** — Cast UUIDs to `TEXT`, drop sensitive columns (e.g. no `password_hash` in `auth.users`) (`transform/clean_tables.py`).
3. **Load** — Truncate domain tables in the warehouse, then JDBC append into `"schema"."table"` (`load/load_tables.py`).
4. **Serve** — FastAPI runs SQL aggregations on the warehouse (`api/app/analytics/`).

---

## Technology stack

| Component | Role |
|-----------|------|
| **PostgreSQL 16** | Analytics warehouse + Airflow metadata DB |
| **PySpark 3.5** | Distributed extract/transform/load (local mode in Docker) |
| **Apache Airflow 2.10** | Optional scheduler (`--profile airflow`) |
| **FastAPI** | KPI and admin ETL API |
| **SQLAlchemy** | API DB access; schema init |
| **Docker Compose** | `analytics_db`, `analytics_api`, `etl_runner`, Airflow stack |

---

## Project layout

```
erp-analytics/
├── analytics_db/schema/
│   └── analytics_warehouse.sql    # DDL: schemas auth, purchase, inventory, production, sales, etl
├── extractor_loader/              # PySpark ETL core
│   ├── extract/                   # Per-source JDBC queries (auth, purchase, …)
│   ├── transform/clean_tables.py  # Type/safety transforms
│   ├── load/load_tables.py        # Warehouse load + pipeline metadata
│   ├── pipeline.py                # run_domain_etl()
│   ├── run_pipeline.py            # CLI: full or partial domain run
│   ├── spark_session.py
│   └── db/                        # JDBC URL helpers, schema init
├── api/app/                       # FastAPI (package name `api` — not `fastapi`, avoids import clash)
│   ├── main.py
│   ├── api/                       # Route modules
│   ├── analytics/                 # KPI SQL logic
│   └── schemas/                   # Pydantic response models
├── airflow/
│   └── Dockerfile                 # apache/airflow slim + PySpark (optional profile)
│   └── dags/
│       ├── common.py              # Shared callables
│       └── erp_analytics_etl.py   # Hourly chained domain tasks
├── tests/
├── scripts/run_etl.sh             # Bootstrap wrapper (non-fatal on failure)
├── docker-compose.yml
├── Dockerfile.api                 # Slim FastAPI (KPIs only)
├── Dockerfile.etl                 # python:3.12-slim + pip PySpark
├── requirements.txt               # API + ETL
├── requirements-airflow.txt       # Extra deps for Airflow image only
└── .env.example
```

---

## Analytics warehouse

Single database: **`analytics_db`**. Schemas mirror ERP services.

### Schema `etl`

| Table | Purpose |
|-------|---------|
| `etl.pipeline_runs` | Run id, status, timestamps, per-table row counts (JSON) |

### Schema `auth` (from `auth_db`)

| Table | Notes |
|-------|--------|
| `auth.users` | **No `password_hash`** — excluded at extract time |

### Schema `purchase` (from `Purchasing_db`)

| Table | FK notes |
|-------|----------|
| `purchase.raw_materials` | |
| `purchase.providers` | |
| `purchase.purchasers` | |
| `purchase.purchase_invoices` | `has_invoice_image` only (no binary) |
| `purchase.purchasing` | FK → raw_materials, providers, purchasers, invoices |

### Schema `inventory` (from `Inventory_db`)

| Table | Cross-service |
|-------|----------------|
| `inventory.inventory` | `raw_material`, `source_purchase_operation_id` → logical UUID refs |
| `inventory.inventory_notifications` | `purchase_operation_id`, `validated_by_user_id` |
| `inventory.inventory_history` | FK → `inventory.id` |

### Schema `production` (from `production_db`)

| Table | |
|-------|---|
| `production.intermediary_products` | |
| `production.intermediary_history` | |
| `production.final_products` | |
| `production.final_history` | |
| `production.waste` | |

### Schema `sales` (from `sales_db`)

| Table | |
|-------|---|
| `sales.products` | |
| `sales.product_prices` | FK → products |
| `sales.sales` | FK → products |

**Cross-schema links** (e.g. `inventory.raw_material` → `purchase.raw_materials`) are stored as `TEXT` UUIDs without PostgreSQL FK across schemas, matching the microservice boundary model.

DDL source: [`analytics_db/schema/analytics_warehouse.sql`](analytics_db/schema/analytics_warehouse.sql).

### Schema `mart` (merged / denormalized)

After all domain tables are loaded, PySpark joins across schemas and writes **materialized** tables:

| Table | Joins |
|-------|--------|
| `mart.purchasing_enriched` | purchasing + providers + raw_materials + purchasers |
| `mart.inventory_enriched` | inventory + raw_materials (purchase schema) |
| `mart.inventory_notifications_enriched` | notifications + purchasing + providers + raw_materials + auth.users |
| `mart.sales_enriched` | sales + products |
| `mart.production_intermediary_enriched` | intermediary_products + raw_materials + inventory |
| `mart.production_final_enriched` | final_products + raw_materials + inventory |
| `mart.supply_chain` | purchase operation → inventory → intermediary/final (end-to-end) |

DDL: [`analytics_db/schema/analytics_marts.sql`](analytics_db/schema/analytics_marts.sql). Build step: `extractor_loader/transform/build_marts.py`.

Example query:

```sql
SELECT purchase_operation_id, raw_material_name, purchase_status, inventory_quantity
FROM mart.supply_chain
WHERE inventory_id IS NOT NULL;
```

---

## ETL pipeline (PySpark)

### Domain order

Full runs process domains in dependency-friendly order:

```
auth → purchase → inventory → production → sales → build mart.*
```

### Entry points

| Method | Command / trigger |
|--------|-------------------|
| Docker one-shot | `docker compose --profile etl run --rm etl_runner` |
| Bootstrap on API start | `etl_bootstrap` service (runs `scripts/run_etl.sh`) |
| CLI (host) | `python -m extractor_loader.run_pipeline` |
| Partial domain | `python -m extractor_loader.run_pipeline --domain purchase` |
| Skip merged tables | `python -m extractor_loader.run_pipeline --skip-marts` |
| Airflow | DAG `erp_analytics_full_etl` (one task per domain + `pyspark_build_marts`) |
| HTTP | `POST /api/v1/admin/etl/run?sync=true` |

### Load semantics

- Per domain: `TRUNCATE … CASCADE` on all tables in that schema, then append fresh rows.
- Marts: `TRUNCATE mart.* CASCADE`, then reload from cross-schema Spark joins (runs after domains unless `--skip-marts`).
- Full refresh — analytics tables always reflect the latest extract snapshot.
- Empty source tables are skipped (logged as warning).

### Source connection map

| Docker (`.env` → `DOCKER_*`) | Host (`.env` → no prefix) |
|------------------------------|---------------------------|
| `DOCKER_AUTH_DATABASE_URL` → `auth_db:5432` | `AUTH_DATABASE_URL` → `localhost:5437` |
| `DOCKER_PURCHASE_DATABASE_URL` → `purchasing_db:5432` | `PURCHASE_DATABASE_URL` → `localhost:5433` |
| `DOCKER_INVENTORY_DATABASE_URL` → `inventory_db:5432` | `INVENTORY_DATABASE_URL` → `localhost:5434` |
| `DOCKER_PRODUCTION_DATABASE_URL` → `production_db:5432` | `PRODUCTION_DATABASE_URL` → `localhost:5435` |
| `DOCKER_SALES_DATABASE_URL` → `sales_db:5432` | `SALES_DATABASE_URL` → `localhost:5436` |
| `DOCKER_ANALYTICS_DATABASE_URL` → `analytics_db:5432` | `ANALYTICS_DATABASE_URL` → `localhost:5438` |

---

## Prerequisites

1. **Root ERP stack** running so all five service DBs exist:

   ```bash
   cd /home/mehizel-ali/ERP
   docker compose up -d
   ```

2. **Docker network** `erp_erp_network` (created by root compose). Analytics compose attaches to it as `erp_network` (external).

3. **Resources**: ETL uses `python:3.12-slim` + pip PySpark + JRE (local mode). Allow ~2–4 GB RAM for Spark `local[*]`.

---

## Configuration

All ports, credentials, and JDBC URLs live in [`.env`](.env) (gitignored). Template: [`.env.example`](.env.example).

```bash
cp .env.example .env
# Linux + Airflow: set AIRFLOW_UID=$(id -u) in .env
```

### Host vs Docker URLs

| Prefix | Used by | Host part |
|--------|---------|-----------|
| `AUTH_DATABASE_URL`, `PURCHASE_DATABASE_URL`, … | Host CLI (`python -m extractor_loader…`, local `uvicorn`) | `localhost` + **host ports** |
| `DOCKER_*_DATABASE_URL` | `docker-compose.yml` (ETL, API, Airflow) | `auth_db`, `purchasing_db`, … + port `5432` |

`docker-compose` reads **`DOCKER_*`** variables from `.env` so host URLs never break in-container ETL.

### Ports (host)

| Variable | Default | Service |
|----------|---------|---------|
| `PURCHASING_DB_PORT` | `5433` | ERP purchase DB (root compose) |
| `INVENTORY_DB_PORT` | `5434` | ERP inventory DB |
| `PRODUCTION_DB_PORT` | `5435` | ERP production DB |
| `SALES_DB_PORT` | `5436` | ERP sales DB |
| `AUTH_DB_PORT` | `5437` | ERP auth DB |
| `ANALYTICS_DB_PORT` | `5438` | Analytics warehouse (`analytics_db`) |
| `ANALYTICS_API_PORT` | `8010` | FastAPI — http://localhost:8010/docs |
| `AIRFLOW_WEBSERVER_PORT` | `8080` | Airflow UI — http://localhost:8080 |
| `ERP_FRONTEND_PORT` | `3080` | ERP UI (reference) |
| `REDIS_PORT` | `6379` | ERP Redis (reference) |

### Credentials & secrets

| Variable | Default | Notes |
|----------|---------|-------|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` | `postgres` / `postgres` | ERP source DBs + `analytics_db` |
| `AIRFLOW_POSTGRES_USER` / `PASSWORD` / `DB` | `airflow` / `airflow` / `airflow` | Airflow metadata DB only |
| `AIRFLOW_ADMIN_USER` / `AIRFLOW_ADMIN_PASSWORD` | `admin` / `admin` | Airflow web UI |
| `AIRFLOW_FERNET_KEY` | (see `.env.example`) | Required for Airflow; generate for production |

### Database URLs (host — local development)

| Variable | Default database |
|----------|------------------|
| `AUTH_DATABASE_URL` | `auth_db` @ `localhost:5437` |
| `PURCHASE_DATABASE_URL` | `Purchasing_db` @ `localhost:5433` |
| `INVENTORY_DATABASE_URL` | `Inventory_db` @ `localhost:5434` |
| `PRODUCTION_DATABASE_URL` | `production_db` @ `localhost:5435` |
| `SALES_DATABASE_URL` | `sales_db` @ `localhost:5436` |
| `ANALYTICS_DATABASE_URL` | `analytics_db` @ `localhost:5438` |

### Database URLs (Docker — compose / ETL containers)

| Variable | Docker hostname |
|----------|-----------------|
| `DOCKER_AUTH_DATABASE_URL` | `auth_db:5432` |
| `DOCKER_PURCHASE_DATABASE_URL` | `purchasing_db:5432` |
| `DOCKER_INVENTORY_DATABASE_URL` | `inventory_db:5432` |
| `DOCKER_PRODUCTION_DATABASE_URL` | `production_db:5432` |
| `DOCKER_SALES_DATABASE_URL` | `sales_db:5432` |
| `DOCKER_ANALYTICS_DATABASE_URL` | `analytics_db:5432` |
| `DOCKER_AIRFLOW_DATABASE_URL` | `airflow_db:5432` |

### Spark & network

| Variable | Default | Description |
|----------|---------|-------------|
| `SPARK_MASTER` | `local[*]` | Spark mode for ETL |
| `SPARK_PACKAGES` | `org.postgresql:postgresql:42.7.4` | JDBC driver for Spark |
| `JAVA_HOME` | (empty in Docker) | Set on host if running Spark outside the ETL image |
| `ERP_NETWORK_NAME` | `erp_erp_network` | External Docker network (root ERP stack) |

### Airflow build & runtime

| Variable | Default | Description |
|----------|---------|-------------|
| `AIRFLOW_VERSION` | `2.10.4` | [apache/airflow](https://hub.docker.com/r/apache/airflow/tags) tag |
| `AIRFLOW_PYTHON_VERSION` | `3.12` | Python variant for custom image |
| `AIRFLOW_UID` | `50000` | Container user; use `$(id -u)` on Linux |
| `AIRFLOW__CORE__EXECUTOR` | `LocalExecutor` | |
| `AIRFLOW__CORE__LOAD_EXAMPLES` | `false` | |
| `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION` | `false` | |
| `AIRFLOW__WEBSERVER__EXPOSE_CONFIG` | `true` | |

### FastAPI

| Variable | Default | Description |
|----------|---------|-------------|
| `ANALYTICS_API_HOST` | `0.0.0.0` | Bind address |
| `ANALYTICS_API_PORT` | `8010` | Published port |

Never commit `.env` with production secrets. Use `.env.example` as the documented template.

---

## Running with Docker

### 1. Analytics API + initial ETL

```bash
cd /home/mehizel-ali/ERP/erp-analytics

# Uses .env for ports and DOCKER_* JDBC URLs (see Configuration)
docker compose up -d analytics_db etl_bootstrap analytics_api
```

- **analytics_db** — Postgres on host port **5438**
- **etl_bootstrap** — one-shot PySpark load (needs ERP DBs reachable)
- **analytics_api** — waits for bootstrap, then serves on **8010**

Check API: http://localhost:8010/health  
OpenAPI: http://localhost:8010/docs

### 2. Re-run ETL after ERP data changes

```bash
docker compose --profile etl run --rm etl_runner
```

Rebuild images after code changes:

```bash
docker compose build analytics_api etl_bootstrap
# etl_runner reuses image erp-analytics-etl:latest
```

### Docker images

| Image | Base | Used by |
|-------|------|---------|
| `Dockerfile.api` | `python:3.12-slim-bookworm` | `analytics_api` |
| `Dockerfile.etl` | `python:3.12-slim-bookworm` + JRE + pip PySpark | `etl_bootstrap`, `etl_runner` |
| `airflow/Dockerfile` | [`apache/airflow:slim-2.10.4-python3.12`](https://hub.docker.com/r/apache/airflow/tags) + PySpark | `--profile airflow` |

The API image does **not** include PySpark. Trigger ETL with `docker compose --profile etl run --rm etl_runner` or use `POST /api/v1/admin/etl/run?sync=true` only when running the API locally with full `requirements.txt`.

### 3. Optional: Airflow

Uses the official **[apache/airflow slim](https://hub.docker.com/r/apache/airflow/tags)** image (`slim-2.10.4-python3.12` by default) with a thin custom layer for JRE, PySpark, and `extractor_loader`.

```bash
# Set AIRFLOW_UID=$(id -u) in .env (Linux) so logs volume is writable
docker compose --profile airflow build
docker compose --profile airflow up -d
```

- UI: http://localhost:8080  
- Login: `admin` / `admin` (defaults)  
- Enable DAG: **`erp_analytics_full_etl`** (hourly)

Override version via `.env`: `AIRFLOW_VERSION=2.10.4`, `AIRFLOW_PYTHON_VERSION=3.12` (resolves to `slim-2.10.4-python3.12`).

### Compose services summary

| Service | Profile | Host port | Purpose |
|---------|---------|-----------|---------|
| `analytics_db` | default | `ANALYTICS_DB_PORT` (5438) | Warehouse |
| `etl_bootstrap` | default | — | First ETL on stack up |
| `analytics_api` | default | `ANALYTICS_API_PORT` (8010) | FastAPI |
| `etl_runner` | `etl` | — | Manual ETL job |
| `airflow_db` | `airflow` | — | Airflow metadata (`AIRFLOW_POSTGRES_*`) |
| `airflow_webserver` | `airflow` | `AIRFLOW_WEBSERVER_PORT` (8080) | UI |
| `airflow_scheduler` | `airflow` | — | DAG execution |

---

## Apache Airflow

### DAG: `erp_analytics_full_etl`

| Task ID | Domain | Spark work |
|---------|--------|------------|
| `pyspark_etl_auth` | auth | `auth.users` |
| `pyspark_etl_purchase` | purchase | 5 purchase tables |
| `pyspark_etl_inventory` | inventory | 3 inventory tables |
| `pyspark_etl_production` | production | 5 production tables |
| `pyspark_etl_sales` | sales | products, prices, sales |

- **Schedule:** `@hourly`
- **Executor:** `LocalExecutor` (scheduler runs tasks in-process)
- **Code path:** `/opt/erp-analytics` mounted with `PYTHONPATH=/opt/erp-analytics`

Each task starts its own Spark session (same as `run_domain_etl_task` in [`airflow/dags/common.py`](airflow/dags/common.py)).

---

## FastAPI — KPI & admin endpoints

Base URL: `http://localhost:8010`

### Health

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | `{"status":"ok","service":"erp-analytics-api"}` |

### Admin (PySpark ETL)

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/admin/etl/run` | Start ETL in background |
| `POST` | `/api/v1/admin/etl/run?sync=true` | Run ETL synchronously; returns `pipeline_run_id` |
| `GET` | `/api/v1/admin/etl/status` | Latest run from `etl.pipeline_runs`, `running` flag |

**Example — sync ETL (local dev with PySpark only; slim Docker API returns 503):**

```bash
docker compose --profile etl run --rm etl_runner
```

**Example — partial domain (JSON body):**

```bash
curl -X POST "http://localhost:8010/api/v1/admin/etl/run?sync=true" \
  -H "Content-Type: application/json" \
  -d '{"domains": ["purchase", "sales"]}'
```

### Dashboard

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/dashboard/overview` | Cross-domain snapshot (sales, purchase, inventory, production) |

### Purchase

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/purchase/summary` | Operation count, total spend, avg unit price |
| `GET` | `/api/v1/purchase/by-status` | Breakdown by `purchase.purchasing.status` |

Response includes `has_data` and `message` when the warehouse is empty.

### Sales

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/sales/summary` | Revenue, sale count, quantities |
| `GET` | `/api/v1/sales/by-product` | Revenue grouped by product |

### Inventory

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/inventory/summary` | Stock lots, quantity, pending notifications |

### Production

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/production/summary` | Intermediary/final counts, waste cost |

### Auth

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/auth/summary` | User count by department |

### Reports (charts)

Chart-friendly payloads for line, bar, and pie widgets. All responses include `has_data`, `message`, and `pipeline_run_id` when empty.

| Method | Path | Chart use | Query params |
|--------|------|-----------|--------------|
| `GET` | `/api/v1/reports/sales/revenue-trend` | Line — revenue over time | `granularity=day\|week\|month` (default `month`) |
| `GET` | `/api/v1/reports/sales/top-products` | Bar — top products by revenue | `limit` (1–50, default 10) |
| `GET` | `/api/v1/reports/purchase/spend-trend` | Line — purchase spend over time | `granularity` |
| `GET` | `/api/v1/reports/purchase/by-status` | Pie/bar — spend by status | — |
| `GET` | `/api/v1/reports/purchase/top-providers` | Bar — spend by provider | `limit` |
| `GET` | `/api/v1/reports/purchase/top-materials` | Bar — spend by raw material | `limit` |
| `GET` | `/api/v1/reports/inventory/by-status` | Pie — stock quantity by status | — |
| `GET` | `/api/v1/reports/inventory/stock-by-material` | Bar — on-hand qty by material | `limit` |
| `GET` | `/api/v1/reports/production/output-trend` | Multi-line — intermediary vs final output | `granularity` |
| `GET` | `/api/v1/reports/production/cost-trend` | Line — production cost over time | `granularity` |
| `GET` | `/api/v1/reports/dashboard/business-trend` | Dual-axis line — sales vs purchase | `granularity` |

**Time series** (`TimeSeriesReport`): `points[]` with `period` (ISO date), `value`, `count`.

**Categories** (`CategoryChartReport`): `points[]` with `label`, `value`, optional `count`.

**Multi-series** (`MultiSeriesReport`): `series[]` each with `name` and `points[{period, value}]`.

**Dashboard trend** (`DashboardTrendReport`): `points[]` with `sales_revenue`, `purchase_spend`, `sale_count`, `purchase_count` per period.

Interactive docs: **http://localhost:8010/docs**

---

## Local development (without Docker for code)

```bash
cd /home/mehizel-ali/ERP/erp-analytics
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# ERP + analytics Postgres must be reachable
cp .env.example .env
export $(grep -v '^#' .env | xargs)

# Requires Java 17 for PySpark
sudo apt install openjdk-17-jre-headless   # Debian/Ubuntu

python -m extractor_loader.run_pipeline
uvicorn api.app.main:app --reload --port 8010
```

---

## Testing

```bash
source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -v
```

| Test file | Covers |
|-----------|--------|
| `test_extract.py` | JDBC URL parsing |
| `test_transform.py` | `clean_tables` UUID casting |
| `test_load.py` | Warehouse DDL presence |
| `test_kpis.py` | `/health`, dashboard mock |

---

## Troubleshooting

### KPIs show `has_data: false` / zeros

1. ERP stack is up: `docker ps` shows `purchasing_db`, `sales_db`, etc.
2. Run ETL: `docker compose --profile etl run --rm etl_runner`
3. Verify warehouse:

   ```bash
   docker compose exec analytics_db psql -U postgres -d analytics_db \
     -c "SELECT COUNT(*) FROM purchase.purchasing;"
   ```

4. Rebuild images if code changed: `docker compose build etl_runner analytics_api etl_bootstrap`

### `connection to localhost:5438 refused` inside Docker

Compose uses `DOCKER_*_DATABASE_URL` from `.env`, not the host `localhost` URLs. If ETL still hits localhost, ensure `.env` defines `DOCKER_ANALYTICS_DATABASE_URL` (and other `DOCKER_*` keys) and recreate: `docker compose up -d --force-recreate`.

### Airflow task fails / permission errors

Set `AIRFLOW_UID=$(id -u)` in `.env` and recreate containers.

### `ModuleNotFoundError: No module named 'api.app'`

The Python package is **`api/`**, not `fastapi/`. Uvicorn target: `api.app.main:app`.

### Bootstrap logs `ETL failed` but API still starts

`scripts/run_etl.sh` exits 0 on failure so the API can start empty. Run manual ETL when ERP was down during bootstrap.

### Old `public.*` tables from earlier prototypes

Legacy loads may have created `public.purchasing`, etc. Safe to drop if unused; current ETL writes to `purchase.purchasing`, `sales.sales`, etc.

---

## Frontend integration

Point the React app (or a BFF) at:

```text
VITE_ANALYTICS_API_URL=http://localhost:8010/api/v1
```

Example calls:

- Dashboard home: `GET /dashboard/overview`
- Purchase widgets: `GET /purchase/summary`, `GET /purchase/by-status`
- Charts: `GET /reports/sales/revenue-trend`, `GET /reports/dashboard/business-trend`, etc.
- Refresh button: `POST /admin/etl/run` then poll `GET /admin/etl/status`

CORS is open (`*`) for development; restrict in production.

---

## Related documentation

- Root ERP Docker: [`docker-compose.yml`](../docker-compose.yml) (ports 5433–5437, services 8001–8005)
