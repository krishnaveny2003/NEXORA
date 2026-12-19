# Purchase Service

Raw materials, providers, purchasers, purchase lifecycle, and inventory notify outbox.

PostgreSQL (`Purchasing_db`) · Docker · container **8001** (host often `PURCHASE_SERVICE_PORT=8011`)

---

## Project structure

```text
purchase_service/
├── api/           # raw_materials, providers, purchasers, purchasing, exports, pdfs
├── core/          # JWT + RBAC
├── models/        # orm + schemas
├── services/
├── db/            # schema_sync + session
├── alembic/
├── tests/
├── main.py
└── requirements.txt
```

## RBAC

| Access | Who |
|--------|-----|
| Full module | `department=purchasing` or `role=admin` |
| List raw materials | Also inventory **manager** |

## Run

```bash
docker compose up -d --build purchasing_db purchase_service   # from repo root
```

| Resource | URL |
|----------|-----|
| API | http://localhost:8011 (or `:8001` if mapped 1:1) |
| OpenAPI / health | `/docs` · `/health` |
| Postgres | `localhost:5433` |

## Purchase status lifecycle

```text
pending → confirmed → received → paid
         ↘ cancelled (from pending/confirmed)
```

- **received** → durable outbox notify → inventory validation inbox

## API (`/api/v1`) — highlights

| Area | Endpoints |
|------|-----------|
| Raw materials | CRUD + search; soft delete |
| Providers / purchasers | CRUD; soft delete |
| Purchasing | CRUD, `PATCH /{id}/status`, outbox list, retry inventory notify |
| Exports / PDFs | Excel + purchase-order PDF |

## Database (summary)

| Table | Notes |
|-------|--------|
| `raw_materials` | Unique label/name/barcode; soft delete |
| `providers` / `purchasers` | Soft delete + audit timestamps |
| `purchase_invoices` | Optional BYTEA image |
| `purchasing` | `NUMERIC` qty/price; status enum; logical inventory ids |
| `integration_outbox` | Inventory notify |

## Environment

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Postgres |
| `JWT_SECRET` | Shared with auth |
| `INVENTORY_SERVICE_URL` | Notify on received |
| `INTERNAL_SERVICE_KEY` | Must match inventory |
