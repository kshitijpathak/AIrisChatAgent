# AIrisChatAgent

AIris is a website-embedded patient intake and preliminary optometry screening assistant. This repository is a modular development foundation for a Squarespace widget, Python API, deterministic conversation workflow, provider-agnostic LLM layer, and structured PostgreSQL storage.

> **Clinical and privacy notice:** This is a development scaffold, not a clinically validated medical device or production-ready healthcare service. Do not use it with real patients or real health information until clinical governance, privacy, security, supplier, and operational approvals are complete. Triage rules are intentionally placeholders.

## Architecture
- Website widget: vanilla JavaScript and CSS, embedded in Squarespace using a script tag.
- API: FastAPI.
- Workflow: deterministic Python state machine.
- LLM: provider interface; vendor-specific implementation is added after provider selection.
- Validation: Pydantic.
- Database: PostgreSQL + SQLAlchemy 2.
- Migrations: Alembic.
- Deployment: Docker / Docker Compose.
- Tests: pytest.

See [AGENTS.md](AGENTS.md) for mandatory engineering, clinical safety, privacy, and coding-agent instructions.

## Layout
See the repository tree. Backend modules separate API, conversation workflow, clinical rules, LLM abstraction, persistence and security. Frontend contains the embeddable widget.

## Local development
Requirements: Python 3.11+, Docker, and Docker Compose.

1. Copy `.env.example` to `.env`.
2. Run `docker compose up --build`.
3. API health check: `http://localhost:8000/health`.
4. Development API docs: `http://localhost:8000/docs`.
5. Serve `frontend/` using a local static server and configure the API base URL.

For a local Python setup:
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Squarespace embedding
Once the widget is hosted over HTTPS, add the following through Squarespace Code Injection or an Embed Block:
```html
<script src="https://YOUR_WIDGET_HOST/chatbot.js"
        data-api-base="https://YOUR_API_HOST" defer></script>
```
The browser communicates only with the backend. Never place an LLM key, database credential, or privileged API token in JavaScript. Configure backend CORS to allow only the practice's real website origin(s).

## API outline
- `GET /health` — liveness check.
- `POST /api/v1/sessions` — create an intake session.
- `POST /api/v1/sessions/{session_id}/messages` — submit a patient message.
- `GET /api/v1/sessions/{session_id}` — retrieve current session state.

The initial API is a prototype. It requires authentication, abuse controls, durable persistence and clinical/privacy review before public deployment.

## Clinical configuration
`config/screening_questions.json` is a draft example only. It contains no authoritative clinical triage thresholds. A qualified optometrist must approve question content, red-flag rules, urgency categories and escalation instructions before activation.

## Tests
```bash
cd backend
pytest
```
Use synthetic test cases only.

## Production readiness
- [ ] Clinical owner approves questionnaire and red-flag/escalation protocol.
- [ ] Clinical safety assessment and regulatory classification reviewed.
- [ ] UK GDPR / Data Protection Act review, lawful basis and Article 9 condition established.
- [ ] DPIA completed where required; privacy notice and consent approach approved.
- [ ] Processor agreements, LLM terms, data residency, retention and subprocessors reviewed.
- [ ] Authentication, authorization, rate limiting, WAF, secure headers and CORS configured.
- [ ] Encryption, key management, backups, restore tests, deletion and audit controls verified.
- [ ] Security testing, dependency scanning, threat modelling and incident response completed.
- [ ] Human review and emergency escalation operationally tested.
- [ ] Monitoring and logs contain no patient-identifiable or health information.
- [ ] Accessibility, browser/device testing and clinical validation signed off.

**Status:** Early development scaffold. Not approved for clinical use.
