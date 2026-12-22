from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.app.api import (
    admin,
    auth,
    dashboard,
    inventory,
    production,
    purchase,
    reports,
    sales,
)
from api.app.config import get_settings
from api.app.security import (
    require_admin,
    require_department_manager,
    require_report_access,
)

app = FastAPI(
    title="ERP Analytics API",
    description="Live KPI and analytics endpoints backed by ERP MongoDB Atlas databases",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin.router, prefix="/api/v1", dependencies=[Depends(require_admin)])
app.include_router(dashboard.router, prefix="/api/v1", dependencies=[Depends(require_admin)])
app.include_router(
    sales.router,
    prefix="/api/v1",
    dependencies=[Depends(require_department_manager("sales"))],
)
app.include_router(
    purchase.router,
    prefix="/api/v1",
    dependencies=[Depends(require_department_manager("purchasing"))],
)
app.include_router(
    inventory.router,
    prefix="/api/v1",
    dependencies=[Depends(require_department_manager("inventory"))],
)
app.include_router(
    production.router,
    prefix="/api/v1",
    dependencies=[Depends(require_department_manager("production"))],
)
app.include_router(auth.router, prefix="/api/v1", dependencies=[Depends(require_admin)])
app.include_router(
    reports.router,
    prefix="/api/v1",
    dependencies=[Depends(require_report_access)],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "erp-analytics-api"}


def run() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "api.app.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )


if __name__ == "__main__":
    run()
