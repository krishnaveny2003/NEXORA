from fastapi import APIRouter

from api import exports, final_products, intermediary, internal_final, waste

api_router = APIRouter()
api_router.include_router(intermediary.router)
api_router.include_router(final_products.router)
api_router.include_router(internal_final.router)
api_router.include_router(waste.router)
api_router.include_router(exports.router)
