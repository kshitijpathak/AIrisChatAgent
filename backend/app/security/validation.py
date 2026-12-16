from fastapi import HTTPException, Request

async def enforce_json_content_type(request: Request) -> None:
    content_type = request.headers.get("content-type", "")
    if not content_type.lower().startswith("application/json"):
        raise HTTPException(status_code=415, detail="Content-Type must be application/json")
