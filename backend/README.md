# ResolveAI Enterprise — Backend

AI-powered IT service desk backend: FastAPI + PostgreSQL + a real, lightweight
ML/NLP layer (scikit-learn + spaCy + Tesseract OCR) for ticket classification,
priority scoring, smart engineer assignment, SLA monitoring/escalation, resume
parsing, screenshot OCR, and a chatbot/knowledge-base search.

The companion React frontend lives in `../resolveai-frontend`.

## Documentation

- [`docs/installation-guide.md`](docs/installation-guide.md) — full setup & deployment
- [`docs/testing-guide.md`](docs/testing-guide.md) — test suite scope (28 tests) & how to run it
- [`docs/er-diagram.md`](docs/er-diagram.md), [`docs/dfd.md`](docs/dfd.md), [`docs/use-case-diagram.md`](docs/use-case-diagram.md), [`docs/sequence-diagram.md`](docs/sequence-diagram.md), [`docs/class-diagram.md`](docs/class-diagram.md) — architecture diagrams (Mermaid, render on GitHub or [mermaid.live](https://mermaid.live))
- [`docs/user-manual-employee.md`](docs/user-manual-employee.md), [`docs/user-manual-engineer.md`](docs/user-manual-engineer.md), [`docs/user-manual-manager.md`](docs/user-manual-manager.md), [`docs/user-manual-admin.md`](docs/user-manual-admin.md) — per-role guides
- [`docs/ResolveAI.postman_collection.json`](docs/ResolveAI.postman_collection.json) — importable API collection

## Quick start (Docker — recommended)

```bash
cp .env.example .env        # edit JWT_SECRET_KEY at minimum
docker compose up --build
```

This starts Postgres, waits for it to be healthy, seeds a small realistic
demo dataset (branches, departments, users of all 5 roles, AI-generated
engineer resumes, and 15 tickets run through the real AI pipeline), then
starts the API at **http://localhost:8000** with interactive docs at
**http://localhost:8000/docs**.

Demo logins (password for all: `Password@123`):
- Super Admin: `admin@resolveai-corp.com`
- Manager / Team Lead / Engineer / Employee: see console output from the
  seed step (`docker compose logs api | grep login`), or query
  `GET /api/users` as the admin.

## Running without Docker

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
# point DATABASE_URL at a local Postgres (or sqlite:///./dev.db for a quick spin)
python -m app.seed.seed_data
uvicorn app.main:app --reload
```

## Architecture

```
app/
  core/         # settings, DB engine/session, JWT + password hashing
  models/       # SQLAlchemy ORM models + enums (17 normalized tables)
  schemas/      # Pydantic request/response schemas
  api/          # FastAPI routers (one file per resource area)
  services/     # business logic: AI engine, assignment engine, SLA engine,
                #   resume parsing/generation, notifications, ID generators
  ml/           # the actual trained classifier + its bundled training data
  seed/         # demo data seeding script
```

### Why this design
- **Routers stay thin.** All AI/business logic lives in `services/`, callable
  independently of FastAPI — the seed script calls the exact same
  `_create_ticket_core` function the real `/api/tickets` endpoint uses, so
  seeded tickets go through the *real* AI + assignment pipeline, not fake data.
- **The AI is real, not simulated.** `app/ml/classifier.py` trains an actual
  TF-IDF + Logistic Regression model on startup (see `app/ml/training_data.py`
  for the bundled corpus). Similarity/duplicate detection uses TF-IDF cosine
  similarity. Resume parsing uses spaCy's PhraseMatcher against a skill/
  certification library. None of this needs GPU or large model downloads —
  only `en_core_web_sm` (~12MB) is fetched.
- **SLA monitoring runs continuously**, via an APScheduler job (every 2
  minutes) that sends warning notifications at 80% of the SLA window and
  auto-escalates breached tickets up the chain: Team Lead → Manager →
  Department Head → Super Admin.

## Database schema (17 tables)

`users, departments, branches, engineer_profiles, resumes, tickets,
ticket_history, assignments, performance, chat_messages, notifications,
knowledge_base, audit_logs, feedback, sla_rules, escalations, settings`

All 5 roles (`super_admin, manager, team_lead, engineer, employee`) live in
one `users` table, differentiated by `role`; `engineer_profiles` is a 1:1
extension holding assignment-relevant data (skills, workload, rating).

## Key API groups (full interactive docs at `/docs`)

- `POST /api/auth/register|login|refresh|forgot-password|reset-password|change-password|verify-email`
- `GET/PUT/DELETE /api/users`, `/api/users/{id}/block|unblock|reset-password`
- `POST /api/tickets` (multipart, with optional attachment) → runs the full
  AI pipeline and smart assignment automatically
- `POST /api/tickets/voice` → accepts a speech-to-text transcript (see note below)
- `POST /api/tickets/{id}/accept|reject|status|close|chat|feedback`
- `GET /api/tickets/{id}/analysis` → re-run AI analysis read-only (similar
  tickets, duplicate check)
- `POST /api/resumes/upload` (PDF) / `POST /api/resumes/generate/{user_id}`
  (AI-generates + parses a fictional resume)
- `POST /api/chatbot/query` → knowledge-base search via the same similarity engine
- `GET /api/dashboard/summary|category-breakdown|priority-breakdown|engineer-performance|monthly-trend`
- `GET /api/dashboard/export/excel|pdf`
- `GET /api/admin/audit-logs`, `POST /api/admin/backup|restore` (real
  `pg_dump`/`psql`, not stubbed)

## Honest notes on scope decisions

- **Voice tickets**: true offline speech-to-text needs a heavyweight model
  (conflicts with "no large downloads"). `/api/tickets/voice` accepts a
  `transcript` string — wire up the browser's free Web Speech API (or any
  STT service) on the frontend and POST the resulting text here; it runs
  through the identical AI + assignment pipeline as a typed ticket.
- **OCR on screenshots**: ticket attachments are stored and served, but
  actual OCR-driven auto-classification-from-image isn't wired in yet —
  flagged as a next step alongside the frontend, since it needs the same
  PyMuPDF/Tesseract path already used for resume PDFs, applied to images.
- **Similarity/duplicate detection is lexical, not semantic.** TF-IDF cosine
  similarity rewards shared words and phrases, not paraphrases with
  different wording — "wifi disconnects constantly" and "wifi keeps
  disconnecting" score lower than you might expect, since there's no
  stemming/lemmatization. A real near-duplicate report (reusing similar
  phrasing, as people actually do) scores well; a heavy paraphrase may not.
  Upgrading to sentence-transformer embeddings would fix this at the cost of
  a larger model download — flagged as a possible future upgrade.
- **Classifier training data**: bundled example texts, not scraped/real
  historical tickets (there were none to train on). `classifier.retrain_from_tickets()`
  shows how to refit it once real resolved-ticket volume exists.

## What's since been built (Phases 2–5)

- ✅ **React/TypeScript frontend** (`../resolveai-frontend`) — all 5 role
  dashboards, ticket raising with screenshot + voice input, live SLA
  countdown rings, analytics charts, user/org/system admin screens.
- ✅ **OCR-based screenshot classification** — see `app/services/ocr_service.py`;
  verified end-to-end: a vaguely-worded ticket with a screenshot attached
  gets correctly classified from the OCR'd error text (e.g. "Database
  connection failed" → category `database`), not just the typed words.
- ✅ **Test suite** — 28 pytest tests (unit + API integration), all passing;
  see `docs/testing-guide.md`.
- ✅ **Diagrams & manuals** — ER/DFD/sequence/use-case/class diagrams and
  per-role user manuals in `docs/`.

## Remaining honest gaps

- No CI pipeline wired up yet (a sample GitHub Actions config is in the
  testing guide, ready to drop in).
- No frontend component/E2E test suite (validated via clean TypeScript
  compile + production build instead — see testing guide for why).
- Voice tickets rely on the browser's Web Speech API (client-side, free,
  works in Chrome/Edge) rather than an offline server-side STT model, to
  avoid a large model download.
