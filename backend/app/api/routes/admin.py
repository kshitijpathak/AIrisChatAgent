"""Practice dashboard endpoints are intentionally not enabled in the scaffold.

Add authenticated, role-authorized routes only after the security layer and audit controls
have been implemented and reviewed.
"""
from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.get("/assessments")
async def list_assessments_placeholder() -> None:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Practice dashboard is not implemented.",
    )
