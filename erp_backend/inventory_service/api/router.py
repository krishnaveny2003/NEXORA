from fastapi import APIRouter

from api import exports, history, internal_notifications, inventory, notifications, pdfs

api_router = APIRouter()
api_router.include_router(history.router)
api_router.include_router(inventory.router)
api_router.include_router(notifications.router)
api_router.include_router(internal_notifications.router)
api_router.include_router(exports.router)
api_router.include_router(pdfs.router)
