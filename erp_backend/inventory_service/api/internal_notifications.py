from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from core.internal_auth import require_internal_service_key
from db.session import get_db
from models import schemas
from services.notification_service import create_or_get_internal_notification

router = APIRouter(prefix="/internal/notifications", tags=["internal-notifications"])


@router.post(
    "",
    response_model=schemas.InternalNotificationCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="CreateInventoryNotificationInternal",
)
def create_internal_notification(
    payload: schemas.InternalNotificationCreate,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_internal_service_key),
):
    row, _created = create_or_get_internal_notification(db, payload)
    return schemas.InternalNotificationCreateResponse(
        notification_id=row.notification_id,
        status=row.status,
    )
