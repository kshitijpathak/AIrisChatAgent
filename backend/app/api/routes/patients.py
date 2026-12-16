"""Patient administration endpoints are intentionally not enabled in the scaffold.

Implement only after authentication, authorization, audit logging, and privacy controls
are in place. Never expose patient records through public endpoints.
"""
from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.get("/{patient_id}")
async def get_patient_placeholder(patient_id: str) -> None:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Patient retrieval is not implemented.",
    )
