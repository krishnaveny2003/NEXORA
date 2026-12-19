# Alembic — production_service

Production schema migrations for this service. Boot still runs `db/schema_sync.py` for idempotent local/dev fixes.

## Workflow

```bash
# from erp_backend/production_service
export DATABASE_URL=postgresql://postgres:postgres@localhost:<db_port>/<db_name>
alembic stamp head                    # once on an existing database
alembic revision --autogenerate -m "describe change"
# review versions/*.py
alembic upgrade head
```

Baseline revision: `0001_baseline` (no-op stamp).

Service README: [`../README.md`](../README.md)
