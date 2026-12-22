# Sales service

FastAPI product catalog, pricing, sales, and reporting API on port `8004`. Documents are stored in the `sales_service` MongoDB database.

Set `MONGODB_URI` to your MongoDB Atlas SRV URI and use a least-privilege database user with Network Access restricted to trusted egress IPs. The repository root README describes Atlas setup. Local tests use isolated SQLite fixtures only; SQLite is not a runtime datastore.
