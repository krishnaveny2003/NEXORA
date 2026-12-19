# Sales Service

Product catalog, prices, and sales operations (record / void).

PostgreSQL (`sales_db`) · Docker · port **8004**

---

## Project structure

```text
sales_service/
├── api/                 # products, sales
├── core/                # JWT + RBAC
├── models/              # products, product_prices, sales
├── services/
│   └── production_client.py   # consume/restore FG stock
├── db/
├── alembic/
├── main.py
└── requirements.txt
```

## RBAC

| Access | Who |
|--------|-----|
| All endpoints | `department=sales` or `role=admin` |

## Run

```bash
docker compose up -d --build sales_db sales_service   # from repo root
```

| Resource | URL |
|----------|-----|
| API / docs / health | http://localhost:8004 · `/docs` · `/health` |
| Postgres | `localhost:5436` |

## API (`/api/v1`)

### Products

| Method | Path | Notes |
|--------|------|--------|
| `GET/POST` | `/products` | Soft-deleted rows hidden from list |
| `GET/PUT/DELETE` | `/products/{id}` | `DELETE` = soft delete |
| Optional | create with `price` + `currency` | Seeds `product_prices` |

### Sales

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/sales`, `/sales/info` | List + KPIs |
| `POST` | `/sales` | Record sale; may consume FG |
| `POST` | `/sales/{id}/void` | Restore stock |
| `PUT/DELETE` | `/sales/{id}` | Edit / hard-delete rules per API |

## Database (summary)

| Table | Notes |
|-------|--------|
| `products` | `sku`, soft delete (`deleted_at`) |
| `product_prices` | `NUMERIC(12,2)` |
| `sales` | qty/price/total `NUMERIC`; status `recorded`/`voided` |

## Integrations

- **Production:** consume/restore finished goods when linked `final_product_id`

## Environment

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Postgres |
| `JWT_SECRET` | Shared with auth |
| `PRODUCTION_SERVICE_URL` | FG consume/restore |
| `INTERNAL_SERVICE_KEY` | Service auth |
