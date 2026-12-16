# AGENTS.md — AIrisChatAgent

## Mission
Build AIris, a website-embedded patient intake and preliminary optometry screening assistant. It collects patient-reported information, organises it for an optometrist, and applies only clinician-approved escalation rules. It is not a diagnostic system.

## Non-negotiable clinical safety rules
- Never diagnose, prescribe, recommend medication, or claim that a symptom is harmless.
- Clinical triage thresholds, red flags, question wording, escalation destinations, and urgency labels MUST be approved by a qualified UK optometrist/clinical owner before use with real patients.
- Never invent or infer missing clinical facts. Represent unknown, declined, not applicable, and unanswered distinctly.
- A suspected emergency must interrupt the normal questionnaire and show the approved escalation instruction immediately. Do not wait for intake completion.
- The LLM must not make final urgency decisions. Deterministic, versioned rules do that. The LLM may extract patient statements into a schema, explain questions, and draft a faithful summary.
- Preserve patient wording alongside extracted fields where clinically useful. Mark uncertain extraction for human review.
- Do not use real patient data in development, tests, demos, issue reports, logs, or screenshots. Use synthetic data only until privacy/security approval is complete.
- Current screening configuration is a development placeholder. It is not a validated clinical protocol and must not be represented as one.

## Architecture
- Frontend: lightweight embeddable JavaScript/CSS widget for Squarespace; no secrets or provider API keys in browser code.
- Backend: Python + FastAPI.
- Workflow: deterministic Python state machine; avoid adding LangGraph until complexity justifies it.
- Validation: Pydantic schemas at API and model boundaries.
- Persistence: PostgreSQL via SQLAlchemy; migrations via Alembic.
- LLM: provider abstraction behind `app/llm/provider.py`; do not couple application logic to one vendor.
- Clinical rules: pure Python, deterministic, versioned, independently testable.
- Deployment: Docker-compatible; environment-specific configuration; no provider commitment baked into domain logic.

## Data and privacy
- Treat health information as highly sensitive/special-category data.
- Collect only what the practice has approved as necessary.
- Separate identity, session, messages, answers, symptoms, triage results, summaries, consent, and audit records.
- Use UUID identifiers, foreign keys, UTC timestamps, and explicit retention/deletion policies.
- Never log message bodies, names, dates of birth, contact details, access tokens, or secrets by default.
- Secrets come only from environment/secret manager. Commit only `.env.example`.
- Use TLS in deployment, secure headers, CORS allowlists, rate limits, request size limits, authentication for all administrative endpoints, and least-privilege database credentials.
- Document data flows, processors, retention, backups, deletion, residency, and access controls before processing real patient data.
- Do not claim UK GDPR compliance merely because a service is hosted in a UK region.

## Conversation workflow
- One question at a time; concise, calm, professional, accessible language.
- Track stage, asked question IDs, answers, missing fields, and completion status in persisted session state.
- Never ask the same question again if it has already been answered sufficiently.
- Accept "I don't know", "not sure", "prefer not to say", and "not applicable" without loops.
- Skip questions already answered in free text when extraction is sufficiently certain; otherwise ask a focused clarification.
- Routine and symptom-based paths must share a common answer store to prevent duplicate questions.
- The workflow must be resumable after refresh/network interruption.
- Separate conversational phrasing from canonical question IDs and clinical meaning.

## Engineering standards
- Use type hints, small modules, dependency injection, explicit error handling, and clear docstrings for non-obvious clinical/business rules.
- Keep clinical question configuration outside source code (JSON/YAML) and validate it on load.
- Add unit tests for every state transition, question skip, duplicate answer, null/declined value, red-flag override, provider failure, and persistence boundary.
- Add integration tests for API/session/database behaviour. Add end-to-end tests for the embedded widget.
- Run formatting, linting, type checks, and tests before proposing a change.
- Never weaken or delete a safety test just to make CI pass.
- Keep migrations reversible where practical. Never silently change stored clinical semantics.
- Document new environment variables in `.env.example` and README.
- Prefer backwards-compatible API changes; version breaking endpoints.

## Definition of done
- Tests cover normal and adversarial paths.
- Clinical changes are explicitly marked as requiring clinical approval.
- No secrets or real patient data are committed.
- Local setup instructions work from a clean checkout.
- Operational, privacy, retention, and deployment consequences are documented.
- README accurately distinguishes prototype/demo from production readiness.

## Initial implementation scope
Build a functional technical skeleton only: health endpoint, session/message API shape, placeholder conversation engine, SQLAlchemy models, provider interface, static widget shell, synthetic tests, Docker Compose, and CI. Do not invent/ship operational clinical triage thresholds.
