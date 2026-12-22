# Authentication service

FastAPI auth and user-directory API, running on port `8005`. Runtime records are stored in the `auth_service` MongoDB database using the shared backend document session.

Set `MONGODB_URI` to your MongoDB Atlas SRV URI and use a least-privilege database user with Network Access restricted to trusted egress IPs. The repository root README describes Atlas setup. Local tests use isolated SQLite fixtures only; SQLite is not a runtime datastore.
