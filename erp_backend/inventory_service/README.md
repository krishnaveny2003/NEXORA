# Inventory Service

Raw-material lots, movement history, and purchase-receipt validation inbox. Expiry handled **in-process** (no Celery/Redis).

PostgreSQL (`Inventory_db`) · Docker · port **8002**

---

## Project structure

```text
inventory_service/
├── api/
│   ├── inventory.py / history.py / notifications.py
│   ├── internal_notifications.py   # purchase callback (X-Service-Key)
│   ├── exports.py / pdfs.py
│   └── router.py
├── core/          # JWT, RBAC, internal auth
├── models/
├── services/
│   ├── notification_service.py
│   └── expiry_service.py           # in-process expiry sweep
├── db/
├── alembic/
├── tests/
├── main.py
└── requirements.txt
```

## Lot status

`quarantine` → `released` → `in_use` → `consumed` · also `expired` / `rejected`

## Notification status

`pending_validation` → `approved` | `rejected` | `cancelled`

## RBAC

| Access | Who |
|--------|-----|
| Full write | `department=inventory` or `role=admin` |
| List lots + history | Also production; purchasing **manager** |

## Run

```bash
docker compose up -d --build inventory_db inventory_service   # from repo root
```

| Resource | URL |
|----------|-----|
| API / docs / health | http://localhost:8002 |
| Postgres | `localhost:5434` |

## API (`/api/v1`) — highlights

| Area | Endpoints |
|------|-----------|
| Lots | `GET/POST /inventory`, `GET/PUT /inventory/{id}` |
| History | `GET/POST /inventory/history`, … |
| Inbox | `GET /notifications`, approve / reject |
| Internal | `POST /internal/notifications` (purchase service) |

Approve creates/updates an inventory lot and links `source_purchase_operation_id` (unique).

## Database (summary)

| Table | Notes |
|-------|--------|
| `inventory` | `NUMERIC` qty; unique `source_purchase_operation_id` |
| `inventory_history` | Movements; `occurred_at` |
| `inventory_notifications` | Unique `purchase_operation_id` |

## Environment

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Postgres |
| `JWT_SECRET` | Shared with auth |
| `INTERNAL_SERVICE_KEY` | Purchase callbacks |
| `PURCHASE_SERVICE_URL` | Optional callbacks to purchase |
