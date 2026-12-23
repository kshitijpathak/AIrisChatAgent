# AIrisChatAgent

AIris is an embeddable patient-intake assistant for an optometry practice. This repository contains the MVP technical workflow: a Squarespace-compatible JavaScript widget, deterministic question engine, FastAPI backend, PostgreSQL persistence, protected practice dashboard, optional OpenAI structured extraction/summaries, and optional SMTP notifications.

> **Not approved for real-patient use.** The questionnaire and privacy text are development drafts. A qualified optometrist and the practice's privacy/security owners must approve the clinical content, escalation protocol, lawful basis, privacy notice, processors, retention, and operational controls before live use. AIris does not diagnose, assign urgency, or recommend treatment.

## Current MVP architecture

- **Frontend:** vanilla JavaScript and CSS widget. No API secrets are sent to the browser.
- **Backend:** FastAPI and Pydantic.
- **Question flow:** deterministic, configuration-driven state machine in `config/screening_questions.json`.
- **Database:** PostgreSQL via SQLAlchemy and Alembic. The active application writes to `intakes` and `messages`. Legacy scaffold tables are retained by the migration to preserve old local development data.
- **Optional AI:** OpenAI Responses API with strict JSON Schema outputs. It can extract only an allowlist of explicit facts backed by exact patient-text evidence. It cannot choose questions, diagnose, or triage. If disabled or unavailable, the deterministic flow continues.
- **Notifications:** SMTP is optional. The default email contains only an intake reference, not patient data or the conversation transcript.
- **Dashboard:** one environment-configured staff token for this MVP. The dashboard's data APIs require the token.

## Local setup

Requirements: Python 3.11+, Docker Desktop with Docker Compose, and Git.

1. Pull the feature branch and copy the environment template:

   ```powershell
   git checkout feature/database-persistence
   git pull
   Copy-Item .env.example .env
   ```

2. Set a strong random `ADMIN_DASHBOARD_TOKEN` in `.env`. Generate one with:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. Build and start the services:

   ```powershell
   docker compose up --build
   ```

   The API container waits for PostgreSQL, then runs `alembic upgrade head` before starting Uvicorn. The migration preserves existing scaffold session/message rows and adds the MVP `intakes` table. It does not require dropping your local database.

4. Check the API:

   - Health: `http://localhost:8000/health`
   - Development API docs: `http://localhost:8000/docs` when `DEBUG=true`
   - Practice dashboard: `http://localhost:8000/api/v1/admin/dashboard`

5. In a second PowerShell window, serve the widget preview from the repository root:

   ```powershell
   python -m http.server 5500 --directory frontend
   ```

   Open `http://127.0.0.1:5500`. The preview widget calls `http://localhost:8000`. Make sure the matching origin is present in `CORS_ORIGINS`.

To stop containers, use `docker compose down`. Do not add `-v` unless you intentionally want to delete the local PostgreSQL volume and its test records.

## API endpoints

Patient widget:
- `POST /api/v1/intakes` creates a new intake and returns the first question.
- `POST /api/v1/intakes/{intake_id}/messages` validates one answer, stores it and returns the next applicable question.
- `POST /api/v1/intakes/{intake_id}/cancel` ends an incomplete kiosk intake.

Practice dashboard:
- `GET /api/v1/admin/dashboard` serves the dashboard shell.
- `GET /api/v1/admin/intakes` lists intakes. Requires `X-Admin-Token`.
- `GET /api/v1/admin/intakes/{intake_id}` returns structured responses and messages. Requires `X-Admin-Token`.

There is deliberately no public endpoint for reading an intake or its transcript. The widget holds the active UUID only in JavaScript memory. Closing the widget or leaving the page attempts to cancel the incomplete intake and clears the visible chat; a refresh never restores a previous patient's conversation.

## Environment configuration

All secrets belong in the backend environment (local `.env` for development or a deployment secret manager). Never commit `.env` and never put secrets in `frontend/chatbot.js` or Squarespace code.

### Database

- `DATABASE_URL`: SQLAlchemy async PostgreSQL URL.
- Docker Compose overrides the host to `db` inside the container. For running the backend directly on your computer, use `localhost`.

### OpenAI (optional)

Defaults are disabled. To enable the optional extraction and draft-summary features after the practice has approved the data-sharing arrangement:

```dotenv
LLM_PROVIDER=openai
LLM_MODEL=your-enabled-model
OPENAI_API_KEY=your-server-side-api-key
LLM_DATA_SHARING_APPROVED=true
```

Create the API key in the OpenAI Platform and store it only in `.env` or a secret manager. Use a model available to the API project and supported by Structured Outputs. The Responses API and strict JSON Schema output are used; the model does not control the question sequence or perform clinical triage. Setting `LLM_DATA_SHARING_APPROVED=false` (the default) prevents calls that send patient content to OpenAI. If the provider fails, the questionnaire continues deterministically.

Before enabling it for patient information, the practice must review OpenAI's applicable processing terms, data residency options, retention controls, and its own UK privacy/legal requirements. `store=false` is set on Responses requests, but do not interpret that as a substitute for the complete processor and data-governance review.

### SMTP (optional)

The app uses Python's standard-library SMTP client; no separate email SDK is needed.

Example for a provider that supports STARTTLS:

```dotenv
SMTP_HOST=smtp.your-provider.example
SMTP_PORT=587
SMTP_USERNAME=your-mailbox-username
SMTP_PASSWORD=your-mailbox-password-or-app-password
SMTP_FROM=AIris Notifications <no-reply@your-domain.example>
INTAKE_NOTIFICATION_EMAIL=practice-inbox@your-domain.example
SMTP_USE_SSL=false
```

For implicit TLS on port 465, set `SMTP_PORT=465` and `SMTP_USE_SSL=true`. Use the mailbox/app password supplied by the email provider, not your ordinary account password where the provider offers app passwords.

By default the email contains only the intake reference and tells staff to open the protected dashboard. Patient identifiers and answers are not included. Only after the practice explicitly approves sending patient information by email, set both:

```dotenv
EMAIL_INCLUDE_PATIENT_DATA=true
EMAIL_DATA_SHARING_APPROVED=true
```

Avoid emailing special-category health information unless the practice has approved that channel and its security controls. SMTP failure does not undo a completed intake; its `email_status` is recorded for staff.

### Dashboard and website

- `ADMIN_DASHBOARD_TOKEN`: long random shared staff token for this MVP. It is not a multi-user account system.
- `CORS_ORIGINS`: comma-separated exact website origins, for example `https://practice.example,https://www.practice.example`. Add local preview origins only in development.
- `DEBUG`: enables the FastAPI docs; turn it off in deployment.

## Question configuration

Edit `config/screening_questions.json` to change question wording, types, optionality, choice options and conditional branches. Restart the API after changing it because the configuration is cached at process startup.

Supported types: `text`, `date`, `tel`, `email`, `choice`, and `textarea`. Conditional questions use a prior answer field and exact expected value. The engine distinguishes `provided`, `skipped`, `declined`, `not_known`, and `not_applicable`.

The current question tree is a development draft, not a clinician-approved screening protocol. In particular, no emergency red-flag detection, urgency scoring, escalation destination, or triage rule is active. Do not use it for live clinical intake until those elements have been supplied and signed off by the practice's clinical owner.

## Testing

Start PostgreSQL and the API (the API container runs migrations automatically):

```powershell
docker compose up -d --build
docker compose exec api alembic current
```

Run the test suite from a local Python environment in a second PowerShell window:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
ruff check app tests
pytest
```

GitHub Actions runs the migrations, linting, questionnaire tests, extraction-evidence tests, and intake API tests against PostgreSQL on pushes to `main` and `feature/database-persistence`, and pull requests to `main`.

Use synthetic data only during development. Never use real patient data in automated tests, screenshots, issue reports, or logs.

## Deployment status and remaining production gates

This branch contains the MVP implementation, not a live hosted deployment. Before production:

- [ ] Clinician approves question wording, required fields, clinical pathways, and any red-flag/escalation protocol.
- [ ] Practice replaces the draft privacy notice, confirms lawful basis and Article 9 condition, and approves the consent/acknowledgment flow.
- [ ] UK GDPR/Data Protection Act review and DPIA completed where required.
- [ ] Processor/subprocessor contracts, OpenAI use, data residency, retention, and email channel approved.
- [ ] Real production secrets, TLS, exact CORS origins, rate limits, abuse controls, and stronger staff authentication configured.
- [ ] Data retention/deletion policy, backup/restore, encryption/key management, audit/access logging, and incident response completed.
- [ ] Security testing, accessibility review, browser/device testing, and clinical validation signed off.
- [ ] Monitoring, email delivery, dashboard permissions, and operational handover tested.

**Current status:** feature branch implementation for offline integration testing. Not clinically validated and not production-ready.
