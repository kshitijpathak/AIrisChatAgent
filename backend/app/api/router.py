from fastapi import APIRouter

from app.api.routes import intakes

api_router = APIRouter()
api_router.include_router(intakes.router, prefix="/intakes", tags=["intakes"])
