from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Development scaffold for patient intake. Not for clinical use before approvals.",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
)
app.include_router(api_router, prefix=settings.api_v1_prefix)

@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Liveness endpoint; does not disclose infrastructure details."""
    return {"status": "ok", "service": settings.app_name}
