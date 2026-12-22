# Ethos ERP

Modular ERP platform with a React frontend, FastAPI services, and MongoDB Atlas persistence.

## Configure MongoDB Atlas

1. Create an Atlas project and cluster.
2. Create a **database user** with read/write access. This is separate from your Atlas website account.
3. In **Network Access**, allow the egress IP address of the machine running this stack. Avoid `0.0.0.0/0` outside isolated development.
4. Copy `.env.example` to `.env`, replace the username, password, and cluster host in `MONGODB_URI`, and URL-encode special characters in the password. Do not commit `.env` or paste credentials into source control.

The same Atlas cluster stores each service in its own database: `auth_service`, `purchase_service`, `inventory_service`, `production_service`, and `sales_service`; analytics reads these databases and `analytics`. Atlas creates a database and collections when the application first writes documents.

## Run

```powershell
Copy-Item .env.example .env
# Edit .env and set your Atlas SRV URI before starting.
docker compose up -d --build
```

| Component | Local URL |
|---|---|
| Frontend | http://localhost:3080 |
| Auth API | http://localhost:8005/docs |
| Purchase API | http://localhost:8001/docs |
| Inventory API | http://localhost:8002/docs |
| Production API | http://localhost:8003/docs |
| Sales API | http://localhost:8004/docs |
| Analytics API | http://localhost:8010/docs |

Analytics reads the source MongoDB collections directly; there is no Spark/JDBC ETL warehouse or Airflow service.

## Security and operations

- `.env` is ignored by Git. Values in `.env.example` are placeholders/local development values, not production credentials.
- Use a dedicated least-privilege Atlas database user and restrict Atlas Network Access to trusted egress addresses.
- Protect JWT and internal service keys before deployment.
- MongoDB documents use UUID identifiers and Decimal128 storage for decimal quantities and money.

## Repository

- `erp_backend/`: authentication, purchasing, inventory, production, and sales services.
- `erp_frontend/`: React/Vite NEXORA interface with a role-aware dashboard, permission-filtered navigation, module-scoped search, and Inventory-authorized notifications. See [`erp_frontend/README.md`](erp_frontend/README.md) for dashboard behavior.
- `erp-analytics/`: MongoDB-backed analytics API.
