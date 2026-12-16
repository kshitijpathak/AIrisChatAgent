from app.llm.provider import LLMProvider


async def generate_next_prompt(
    provider: LLMProvider,
    *,
    context: list[dict[str, str]],
    clinician_approved_question: str,
) -> str:
    """Generate wording only; the selected question and its clinical meaning are fixed upstream."""
    return await provider.generate_patient_reply(
        context=context,
        next_question=clinician_approved_question,
    )
