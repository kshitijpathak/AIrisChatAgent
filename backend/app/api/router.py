from fastapi import APIRouter

from app.api.routes import admin, intakes

api_router = APIRouter()
api_router.include_router(intakes.router, prefix="/intakes", tags=["intakes"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
