import inspect
import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import latest_pipeline_run_id
from api.app.db.session import get_db

router = APIRouter(prefix="/admin", tags=["admin"])

_etl_running = False
_ETL_HINT = (
    "PySpark ETL runs in the erp-analytics-etl image (apache/spark-py). "
    "Use: docker compose --profile etl run --rm etl_runner"
)


def _etl_available() -> bool:
    try:
        import extractor_loader.run_pipeline  # noqa: F401

        return True
    except ImportError:
        return False


class EtlRunRequest(BaseModel):
    domains: list[str] | None = Field(
        default=None,
        description="Optional subset: auth, purchase, inventory, production, sales",
    )
    mode: Literal["full", "incremental"] = Field(
        default="full",
        description="full = truncate+reload marts; incremental = watermark delta load",
    )


class EtlRunResponse(BaseModel):
    status: str
    pipeline_run_id: str | None = None
    message: str | None = None


def _call_run_pipeline(domains: list[str] | None, mode: str = "full"):
    """Invoke run_pipeline, passing incremental only when the signature supports it."""
    from extractor_loader.run_pipeline import run_pipeline

    kwargs: dict = {"domains": domains}
    sig = inspect.signature(run_pipeline)
    if "incremental" in sig.parameters:
        kwargs["incremental"] = mode == "incremental"
    elif "mode" in sig.parameters:
        kwargs["mode"] = mode
    return run_pipeline(**kwargs)


def _run_pyspark_etl(domains: list[str] | None, mode: str = "full") -> None:
    global _etl_running
    try:
        _call_run_pipeline(domains, mode)
    finally:
        _etl_running = False


@router.post("/etl/run", response_model=EtlRunResponse)
def trigger_etl(
    body: EtlRunRequest | None = None,
    sync: bool = False,
) -> EtlRunResponse:
    """Trigger PySpark ETL (only when API is built with Dockerfile.etl / local dev with pyspark)."""
    global _etl_running
    if not _etl_available():
        raise HTTPException(status_code=503, detail=_ETL_HINT)
    if _etl_running:
        raise HTTPException(status_code=409, detail="ETL already running")
    domains = body.domains if body else None
    mode = body.mode if body else "full"
    if sync:
        _etl_running = True
        try:
            run_id = _call_run_pipeline(domains, mode)
            return EtlRunResponse(status="success", pipeline_run_id=run_id)
        finally:
            _etl_running = False
    raise HTTPException(
        status_code=501,
        detail="Background ETL is not supported in the slim API image. "
        f"Use sync=true or run: docker compose --profile etl run --rm etl_runner",
    )


class EtlLastRunResponse(BaseModel):
    pipeline_run_id: str | None = None
    status: str | None = None
    finished_at: str | None = None
    minutes_since_last_run: float | None = None
    row_counts: dict | None = None


@router.get("/etl/last-run", response_model=EtlLastRunResponse)
def etl_last_run(db: Session = Depends(get_db)) -> EtlLastRunResponse:
    """Data freshness endpoint — frontend shows 'last updated X min ago'."""
    row = db.execute(
        text(
            """
            SELECT pipeline_run_id, status, finished_at, row_counts
            FROM etl.pipeline_runs
            WHERE status = 'success'
            ORDER BY finished_at DESC NULLS LAST
            LIMIT 1
            """
        )
    ).mappings().first()

    if not row:
        return EtlLastRunResponse()

    finished_at = row["finished_at"]
    minutes_ago = None
    if finished_at:
        ts = finished_at.replace(tzinfo=timezone.utc) if finished_at.tzinfo is None else finished_at
        minutes_ago = round((datetime.now(timezone.utc) - ts).total_seconds() / 60, 1)

    counts = row["row_counts"]
    if isinstance(counts, str):
        counts = json.loads(counts)

    return EtlLastRunResponse(
        pipeline_run_id=row["pipeline_run_id"],
        status=row["status"],
        finished_at=finished_at.isoformat() if finished_at else None,
        minutes_since_last_run=minutes_ago,
        row_counts=counts,
    )


@router.get("/etl/status")
def etl_status(db: Session = Depends(get_db)) -> dict:
    row = db.execute(
        text(
            """
            SELECT pipeline_run_id, status, started_at, finished_at, row_counts
            FROM etl.pipeline_runs
            ORDER BY started_at DESC
            LIMIT 1
            """
        )
    ).mappings().first()
    return {
        "running": _etl_running,
        "etl_embedded_in_api": _etl_available(),
        "latest_run": dict(row) if row else None,
        "latest_success_run_id": latest_pipeline_run_id(db),
        "manual_etl_command": "docker compose --profile etl run --rm etl_runner",
    }
