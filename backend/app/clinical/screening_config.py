import json
from pathlib import Path
from typing import Any

def load_screening_config(path: str | Path) -> dict[str, Any]:
    """Load draft questionnaire configuration; loading does not imply clinical approval."""
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if payload.get("status") != "draft_not_clinically_approved":
        raise ValueError("Screening config must remain explicitly marked as draft.")
    if not isinstance(payload.get("stages"), list):
        raise ValueError("Screening config must contain a stages list.")
    return payload
