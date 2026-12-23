from datetime import date, datetime, timezone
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
from app.database import repository
from app.database.session import get_db

router = APIRouter()


@router.post("", response_model=CreateIntakeResponse, status_code=status.HTTP_201_CREATED)
async def create_intake(db: AsyncSession = Depends(get_db)) -> CreateIntakeResponse:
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
    db: AsyncSession = Depends(get_db),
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

    user_message = "Prefer not to say" if payload.skip else (payload.message or "").strip()
    await repository.save_message(
        db,
        intake_id=intake.id,
        role="user",
        content=user_message,
    )

    structured_data = dict(intake.structured_data or {})
    structured_data[question["id"]] = {
        "value": answer,
        "status": answer_status,
        "source": "patient_response",
    }
    # Record conditionally hidden questions explicitly as not applicable once their
    # controlling answer is known. This keeps missing, skipped and inapplicable distinct.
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
        accepted = answer == "I have read it and agree to continue"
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
            "note": "Patient-reported information only. Practice review is required.",
            "responses": structured_data,
        }
        completed = True
        current_question = None
    else:
        assistant_message = following["prompt"]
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
    db: AsyncSession = Depends(get_db),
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
