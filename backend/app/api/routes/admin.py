"""Single-admin dashboard endpoints for the MVP."""

import hmac
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.models import Intake
from app.database.repository import get_intake, list_intake_messages
from app.database.session import get_db

router = APIRouter()


async def require_admin(
    token: Annotated[str | None, Header(alias="X-Admin-Token")] = None,
) -> None:
    """Protect all patient-data endpoints with one environment-configured MVP secret."""
    configured = settings.admin_dashboard_token
    if not configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dashboard access is not configured.",
        )
    if token is None or not hmac.compare_digest(token, configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid dashboard credentials.",
        )


@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
async def dashboard_page() -> HTMLResponse:
    """Serve the static dashboard shell; patient data remains behind token-protected APIs."""
    page = Path(__file__).resolve().parents[2] / "dashboard" / "index.html"
    if not page.is_file():
        raise HTTPException(status_code=404, detail="Dashboard page is not installed.")
    return HTMLResponse(page.read_text(encoding="utf-8"))


@router.get("/intakes", dependencies=[Depends(require_admin)])
async def list_intakes(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=250)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, object]:
    count_result = await db.execute(select(func.count()).select_from(Intake))
    result = await db.execute(
        select(Intake).order_by(Intake.created_at.desc()).limit(limit).offset(offset)
    )
    records = result.scalars().all()
    total = count_result.scalar_one()
    return {
        "total": total,
        "items": [
            {
                "id": item.id,
                "full_name": item.full_name,
                "date_of_birth": item.date_of_birth.isoformat() if item.date_of_birth else None,
                "mobile_number": item.mobile_number,
                "email": item.email,
                "status": item.status,
                "stage": item.stage,
                "created_at": item.created_at.isoformat(),
                "completed_at": item.completed_at.isoformat() if item.completed_at else None,
            }
            for item in records
        ],
    }


@router.get("/intakes/{intake_id}", dependencies=[Depends(require_admin)])
async def intake_detail(
    intake_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, object]:
    intake = await get_intake(db, str(intake_id))
    if intake is None:
        raise HTTPException(status_code=404, detail="Intake not found.")
    messages = await list_intake_messages(db, intake.id)
    return {
        "id": intake.id,
        "full_name": intake.full_name,
        "date_of_birth": intake.date_of_birth.isoformat() if intake.date_of_birth else None,
        "mobile_number": intake.mobile_number,
        "email": intake.email,
        "status": intake.status,
        "stage": intake.stage,
        "structured_data": intake.structured_data or {},
        "clinical_summary": intake.clinical_summary,
        "email_status": intake.email_status,
        "created_at": intake.created_at.isoformat(),
        "completed_at": intake.completed_at.isoformat() if intake.completed_at else None,
        "messages": [
            {
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at.isoformat(),
            }
            for message in messages
        ],
    }
