from fastapi import APIRouter

from api import exports, pdfs, providers, purchasers, purchasing, raw_materials

api_router = APIRouter()
api_router.include_router(raw_materials.router)
api_router.include_router(providers.router)
api_router.include_router(purchasers.router)
api_router.include_router(purchasing.router)
api_router.include_router(exports.router)
api_router.include_router(pdfs.router)
