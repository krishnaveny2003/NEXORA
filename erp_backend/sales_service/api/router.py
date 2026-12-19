from fastapi import APIRouter

from api import exports, pdfs, products, sales

api_router = APIRouter()
api_router.include_router(products.router)
api_router.include_router(sales.router)
api_router.include_router(exports.router)
api_router.include_router(pdfs.router)
