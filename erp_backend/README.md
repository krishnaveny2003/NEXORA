# ERP backend services

The five FastAPI services use MongoDB Atlas through the shared `MONGODB_URI`.
Each service writes to a separate database, configured by `MONGODB_DATABASE`.
All ERP services use the shared Mongo persistence adapter in `common/mongo_session.py`.

| Service | API port | Mongo database |
|---|---:|---|
| Auth | 8005 | `auth_service` |
| Purchase | 8001 | `purchase_service` |
| Inventory | 8002 | `inventory_service` |
| Production | 8003 | `production_service` |
| Sales | 8004 | `sales_service` |

Configure Atlas credentials, database user permissions, and network access as described in the repository root README. API routes and DTOs remain service-specific; references are stored as UUID values and cross-service relationships are resolved over the internal service APIs or by analytics.

Run the full stack from the repository root with `docker compose up -d --build`.
