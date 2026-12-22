import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from common.app_hooks import wire_service_app
from config import get_settings
from db.session import init_db
from logger import get_logger, setup_logging

env = os.getenv("APP_ENV", "dev")
load_dotenv(f".env.{env}")
load_dotenv(".env")

settings = get_settings()
os.environ.setdefault("MONGODB_URI", settings.mongodb_uri)
os.environ.setdefault("MONGODB_DATABASE", settings.mongodb_database)

setup_logging(
    settings.log_level,
    json_logs=getattr(settings, "json_logs", True),
    service="production_service",
)
logger = get_logger(__name__)

from api.router import api_router  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables on application startup."""
    logger.info("Starting %s (env=%s)", settings.app_name, settings.app_env)
    init_db()
    logger.info("MongoDB connection and indexes initialized")
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
wire_service_app(
    app,
    app_env=settings.app_env,
    jwt_secret=settings.jwt_secret,
    internal_service_key=getattr(settings, "internal_service_key", None),
    sentry_dsn=getattr(settings, "sentry_dsn", None),
    service_name="production_service",
)
app.include_router(api_router, prefix="/api/v1")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):
    logger.exception("Unhandled error: %s %s — %s", request.method, request.url, exc)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


@app.get("/health")
def health_check():
    """Liveness probe for orchestration and load balancers."""
    logger.debug("Health check")
    return {"status": "ok", "service": "production_service", "env": settings.app_env}
