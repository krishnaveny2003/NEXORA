# ERP analytics API

The analytics API reads the ERP service databases directly from MongoDB Atlas and computes summaries and chart data in the API. It does not depend on PostgreSQL, Spark, JDBC, ETL runners, or Airflow.

Configure `MONGODB_URI` with an Atlas `mongodb+srv://` URI and set the service database names (`AUTH_MONGODB_DATABASE`, `PURCHASE_MONGODB_DATABASE`, `INVENTORY_MONGODB_DATABASE`, `PRODUCTION_MONGODB_DATABASE`, and `SALES_MONGODB_DATABASE`). Root Compose supplies the standard database names. See the root README for Atlas user and network setup.

Run using the repository root Compose stack or locally:

```powershell
pip install -r requirements-api.txt
uvicorn api.app.main:app --host 0.0.0.0 --port 8010
```

The API is available at `http://localhost:8010/docs`. Data is read from the service collections as they are written; no separate warehouse load is needed.
