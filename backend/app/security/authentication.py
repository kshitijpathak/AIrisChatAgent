"""Authentication integration point.

No administrative API should be exposed until this module is implemented with a real
identity provider, authorization policy, session expiry, and security tests. This scaffold
intentionally has no permissive development authentication fallback.
"""
from fastapi import HTTPException, status


async def require_authenticated_user() -> None:
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Administrative authentication is not configured.",
    )
