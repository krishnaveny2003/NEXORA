# Auth Service

User registration, sign-in (JWT), profile, and admin user directory.

PostgreSQL (`auth_db`) · Docker · port **8005**

---

## Project structure

```text
auth_service/
├── api/           # auth, users, user_directory
├── core/          # JWT helpers
├── models/        # orm (users + department/role enums), schemas
├── db/            # session, schema_sync
├── alembic/
├── main.py
├── config.py
└── requirements.txt
```

## Run

```bash
# from repo root
docker compose up -d --build auth_db auth_service
```

| Resource | URL |
|----------|-----|
| API | http://localhost:8005 |
| OpenAPI | http://localhost:8005/docs |
| Health | http://localhost:8005/health |
| Postgres | `localhost:5437` |

## API (`/api/v1`)

| Operation | Method | Path | Auth |
|-----------|--------|------|------|
| Sign up | `POST` | `/auth/sign-up` | No |
| Sign in | `POST` | `/auth/sign-in` | No |
| Refresh | `POST` | `/auth/refresh` | Refresh flow |
| Profile patches | `PATCH` | `/users/me/*` | Bearer |
| List users | `GET` | `/users` | Admin |
| Admin create / update | `POST/PATCH` | `/users/admin/*`, `/users/{id}/*` | Admin |

JWT claims used by other services: `sub`, `department`, `role`, `first_name`, `last_name`.

### Departments

`production` · `purchasing` · `inventory` · `sales`

### Roles

`employee` · `manager` · `admin`

## Database (`users`)

| Column | Notes |
|--------|--------|
| `user_id` | UUID PK |
| `email` / `username` | Unique |
| `password_hash` | Bcrypt; never returned |
| `department` / `role` | Enums |
| `is_active` | Soft disable |
| `created_at` / `updated_at` | Audit |

## Environment

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Postgres |
| `JWT_SECRET` | Must match other services (`AUTH_JWT_SECRET` in root `.env`) |
| `JWT_ALGORITHM` | Default `HS256` |
| `JWT_EXPIRE_MINUTES` | Default `60` |
| `SENTRY_DSN` / `JSON_LOGS` | Optional |

## Example

```bash
curl -X POST http://localhost:8005/api/v1/auth/sign-up \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Ada", "last_name": "Lovelace",
    "email": "ada@example.com", "username": "ada",
    "password": "securepass1",
    "department": "sales", "role": "employee"
  }'
```
