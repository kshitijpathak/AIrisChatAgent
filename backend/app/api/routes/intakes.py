from datetime import date, datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversation.questionnaire import (
    first_question,
    get_question,
    load_questionnaire,
    next_question,
    public_question,
    question_applies,
    section_stage,
    validate_answer,
)
from app.conversation.schemas import (
    CreateIntakeResponse,
    MessageRequest,
    MessageResponse,
)
from app.core.config import settings
from app.database import repository
from app.database.session import get_db
from app.services.email_notifications import send_intake_notification

router = APIRouter()


@router.post("", response_model=CreateIntakeResponse, status_code=status.HTTP_201_CREATED)
async def create_intake(db: Annotated[AsyncSession, Depends(get_db)]) -> CreateIntakeResponse:
    config = load_questionnaire()
    question = first_question()
    initial_message = "\n\n".join(
        part
        for part in (
            config.get("welcome_message", ""),
            config.get("privacy_notice_text", ""),
            question["prompt"],
        )
        if part
    )
    intake = await repository.create_intake(
        db,
        first_question_id=question["id"],
        questionnaire_version=config["schema_version"],
        privacy_notice_version=config["privacy_notice_version"],
        stage=section_stage(question["section"]),
        initial_message=initial_message,
    )
    return CreateIntakeResponse(
        intake_id=UUID(intake.id),
        status=intake.status,
        assistant_message=initial_message,
        current_question=public_question(question),
    )


@router.post("/{intake_id}/messages", response_model=MessageResponse)
async def post_intake_message(
    intake_id: UUID,
    payload: MessageRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    intake = await repository.get_intake(db, str(intake_id))
    if intake is None:
        raise HTTPException(status_code=404, detail="Intake not found.")
    if intake.status != "in_progress":
        raise HTTPException(status_code=409, detail="This intake is no longer active.")

    question = get_question(intake.current_question_id)
    if question is None:
        raise HTTPException(status_code=409, detail="No active question was found.")

    try:
        answer, answer_status = validate_answer(
            question,
            payload.message,
            skip=payload.skip,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    patient_response = "Prefer not to say" if payload.skip else (payload.message or "").strip()
    await repository.save_message(
        db,
        intake_id=intake.id,
        role="user",
        content=patient_response,
    )

    structured_data = dict(intake.structured_data or {})
    structured_data[question["id"]] = {
        "value": answer,
        "status": answer_status,
        "source": "patient_response",
    }
    if question["id"] == "privacy_notice_acknowledged":
        structured_data[question["id"]]["notice_version"] = intake.privacy_notice_version
        intake.notice_acknowledged = (
            answer == "I have read the privacy notice and wish to continue"
        )

    identity_fields = {
        "full_name": "full_name",
        "date_of_birth": "date_of_birth",
        "mobile_number": "mobile_number",
        "email": "email",
    }
    target_attribute = identity_fields.get(question["id"])
    if target_attribute:
        if question["id"] == "date_of_birth" and answer_status == "provided":
            setattr(intake, target_attribute, date.fromisoformat(answer))
        else:
            setattr(
                intake,
                target_attribute,
                answer if answer_status == "provided" else None,
            )

    # Commit the original patient response before making any external API call.
    intake.structured_data = structured_data
    await repository.commit_intake(db, intake)

    # Optional extraction is limited to an allowlist of future fields. Any model
    # or validation failure falls back to the deterministic questionnaire.
    extracted_answers: dict[str, dict] = {}
    if not payload.skip and settings.llm_provider.lower() == "openai":
        try:
            from app.llm.intake_extraction import extract_future_answers

            extracted_answers = await extract_future_answers(
                current_question_id=question["id"],
                patient_response=patient_response,
                existing_answers=structured_data,
            )
            structured_data.update(extracted_answers)
        except Exception:
            # Do not interrupt patient intake or log patient text/provider payloads.
            extracted_answers = {}

    # Record conditionally hidden questions as not applicable once their
    # controlling answer is known. Missing, skipped and inapplicable stay distinct.
    for candidate in load_questionnaire()["questions"]:
        condition = candidate.get("when")
        if (
            condition
            and candidate["id"] not in structured_data
            and condition["field"] in structured_data
            and not question_applies(candidate, structured_data)
        ):
            structured_data[candidate["id"]] = {
                "value": None,
                "status": "not_applicable",
                "source": "questionnaire_logic",
            }
    intake.structured_data = structured_data

    if question["id"] == "privacy_notice_acknowledged":
        accepted = answer == "I have read the privacy notice and wish to continue"
        intake.notice_acknowledged = accepted
        if not accepted:
            assistant_message = load_questionnaire().get(
                "declined_message",
                "You have chosen not to continue. Please speak to the practice team.",
            )
            intake.status = "declined"
            intake.stage = "declined"
            intake.current_question_id = None
            intake.completed_at = datetime.now(timezone.utc)
            await repository.save_message(
                db,
                intake_id=intake.id,
                role="assistant",
                content=assistant_message,
            )
            await repository.commit_intake(db, intake)
            return MessageResponse(
                intake_id=intake_id,
                status=intake.status,
                assistant_message=assistant_message,
                current_question=None,
                structured_data=intake.structured_data,
                completed=False,
            )

    following = next_question(structured_data, question["id"])
    if following is None:
        assistant_message = load_questionnaire().get(
            "completion_message",
            "Thank you. Your intake is complete and has been saved for the practice team.",
        )
        intake.status = "completed"
        intake.stage = "completed"
        intake.current_question_id = None
        intake.completed_at = datetime.now(timezone.utc)
        intake.clinical_summary = {
            "status": "draft",
            "review_required": True,
            "generation": "deterministic",
            "note": "Patient-reported information only. Practice review is required.",
            "responses": structured_data,
        }
        completed = True
        current_question = None
    else:
        acknowledgement = (
            "I've also noted details from what you shared for the practice team. "
            if extracted_answers
            else ""
        )
        assistant_message = acknowledgement + following["prompt"]
        intake.current_question_id = following["id"]
        intake.stage = section_stage(following["section"])
        completed = False
        current_question = public_question(following)

    await repository.save_message(
        db,
        intake_id=intake.id,
        role="assistant",
        content=assistant_message,
    )
    await repository.commit_intake(db, intake)

    # The intake is already durably saved before optional secondary services run.
    # Failures in summary/email must never undo the patient's completed submission.
    if completed:
        if settings.llm_provider.lower() == "openai":
            try:
                from app.llm.factory import get_llm_provider

                provider = get_llm_provider()
                summary_record = {
                    key: value
                    for key, value in (intake.structured_data or {}).items()
                    if key
                    not in {
                        "privacy_notice_acknowledged",
                        "full_name",
                        "date_of_birth",
                        "mobile_number",
                        "email",
                    }
                }
                draft = await provider.summarise(
                    structured_record=summary_record
                )
                intake.clinical_summary = {
                    "status": "draft",
                    "review_required": True,
                    "generation": "openai_structured_output",
                    "summary": draft.get("summary", ""),
                    "review_points": draft.get("review_points", []),
                    "responses": intake.structured_data or {},
                }
            except Exception:
                # Keep the deterministic draft already stored above.
                pass

        await repository.commit_intake(db, intake)

        try:
            intake.email_status = await send_intake_notification(
                intake_id=intake.id,
                full_name=intake.full_name,
                date_of_birth=(
                    intake.date_of_birth.isoformat() if intake.date_of_birth else None
                ),
                mobile_number=intake.mobile_number,
                email=intake.email,
                structured_data=intake.structured_data or {},
                clinical_summary=intake.clinical_summary or {},
            )
        except Exception:
            intake.email_status = "failed"
        await repository.commit_intake(db, intake)

    return MessageResponse(
        intake_id=intake_id,
        status=intake.status,
        assistant_message=assistant_message,
        current_question=current_question,
        structured_data=intake.structured_data,
        completed=completed,
    )


@router.post("/{intake_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_intake(
    intake_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """End an abandoned kiosk intake before the next patient uses the device."""
    intake = await repository.get_intake(db, str(intake_id))
    if intake is None:
        raise HTTPException(status_code=404, detail="Intake not found.")

    if intake.status == "in_progress":
        intake.status = "cancelled"
        intake.stage = "cancelled"
        intake.current_question_id = None
        intake.completed_at = datetime.now(timezone.utc)
        await repository.save_message(
            db,
            intake_id=intake.id,
            role="assistant",
            content="This intake was ended before completion.",
        )
        await repository.commit_intake(db, intake)

    return {"intake_id": intake.id, "status": intake.status}
