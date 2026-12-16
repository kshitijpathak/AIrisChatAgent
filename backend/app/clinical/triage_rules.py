"""Deterministic triage rules.

Do not add clinical thresholds or escalation destinations without documented approval
from the practice's qualified clinical owner. This scaffold intentionally does not assess.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class TriageAssessment:
    urgency: str
    red_flags: tuple[str, ...]
    requires_human_review: bool
    protocol_version: str

def assess_symptoms(_structured_symptoms: list[dict]) -> TriageAssessment:
    """Placeholder: no clinical assessment is performed in this scaffold."""
    return TriageAssessment(
        urgency="not_assessed",
        red_flags=(),
        requires_human_review=True,
        protocol_version="unapproved-placeholder",
    )
