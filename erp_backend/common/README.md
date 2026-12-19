# Shared ERP backend package (`common`)

Copied into every service image via [`Dockerfile.service`](Dockerfile.service) when Compose builds with:

```yaml
build:
  context: ./erp_backend
  dockerfile: common/Dockerfile.service
  args:
    SERVICE_DIR: <service_folder>
    PORT: "<port>"
```

`PYTHONPATH=/app` so imports are `from common...`.

## Modules

| Module | Role |
|--------|------|
| `logging_setup` | JSON structured logs + `request_id` contextvar |
| `middleware` | `X-Request-ID` middleware + in-process counters |
| `secrets` | Refuse weak `JWT_SECRET` / `INTERNAL_SERVICE_KEY` when `APP_ENV` is not dev/test |
| `security` | Shared JWT `AuthContext` factory |
| `observability` | Optional Sentry (`SENTRY_DSN`) |
| `app_hooks` | `wire_service_app()` — middleware, `/metrics`, secrets, Sentry |

## Usage in `main.py`

```python
from common.app_hooks import wire_service_app
from common.logging_setup import setup_logging

setup_logging(settings.log_level, json_logs=settings.json_logs, service="sales_service")
app = FastAPI(...)
wire_service_app(
    app,
    app_env=settings.app_env,
    jwt_secret=settings.jwt_secret,
    internal_service_key=getattr(settings, "internal_service_key", None),
    sentry_dsn=settings.sentry_dsn,
    service_name="sales_service",
)
```

Each service still keeps a thin `logger.py` that re-exports `get_logger` / `setup_logging`.
