# Production Service

Intermediary products, finished goods, waste, and history. Consumes inventory lots; sales may consume/restore finished goods via internal APIs.

PostgreSQL (`production_db`) · Docker · port **8003**

---

## Project structure

```text
production_service/
├── api/           # intermediary, final_products, waste, helpers
├── core/          # JWT + RBAC
├── models/        # orm (NUMERIC costs/qty, waste XOR check)
├── db/
├── alembic/
├── tests/
├── main.py
└── requirements.txt
```

## RBAC

| Access | Who |
|--------|-----|
| All endpoints | `department=production` or `role=admin` |

## Run

```bash
docker compose up -d --build production_db production_service   # from repo root
```

| Resource | URL |
|----------|-----|
| API / docs / health | http://localhost:8003 |
| Postgres | `localhost:5435` |

## API (`/api/v1`) — highlights

| Area | Notes |
|------|--------|
| Intermediary | CRUD + consume inventory qty |
| Final products | CRUD; internal consume/restore for sales |
| Waste | Linked to exactly one of intermediary **or** final (DB check) |

## Database (summary)

| Table | Notes |
|-------|--------|
| `intermediary_products` / `final_products` | Logical `inventory_id`, `NUMERIC` qty/cost |
| `*_history` | Movement logs |
| `waste` | XOR FK + `created_at`/`updated_at` |

## Environment

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Postgres |
| `JWT_SECRET` | Shared with auth |
| `INVENTORY_SERVICE_URL` | Lot updates |
| `INTERNAL_SERVICE_KEY` | Sales consume/restore |
