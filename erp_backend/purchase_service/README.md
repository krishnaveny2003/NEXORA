# Purchase service

FastAPI purchasing, material catalog, provider, purchaser, invoice, and outbox API on port `8001`. Documents are stored in the `purchase_service` MongoDB database.

Set `MONGODB_URI` to your MongoDB Atlas SRV URI and use a least-privilege database user with Network Access restricted to trusted egress IPs. The repository root README describes Atlas setup. Local tests use isolated SQLite fixtures only; SQLite is not a runtime datastore.
