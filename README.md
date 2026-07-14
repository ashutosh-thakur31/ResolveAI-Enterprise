# ResolveAI Enterprise — AI-Powered IT Service Desk

A full-stack, AI-powered IT service desk: employees raise tickets (text,
screenshot, or voice), an AI engine classifies and prioritizes them, a smart
assignment engine routes them to the best available engineer, SLA timers run
and auto-escalate breaches, and managers get live analytics with PDF/Excel
export.

```
ResolveAI-Enterprise/
├── backend/    FastAPI + PostgreSQL + AI/ML services (see backend/README.md)
├── frontend/   React + TypeScript + Tailwind (5 role-based dashboards)
└── docker-compose.yml   runs the whole stack in one command
```

## Quick start — whole stack in one command

```bash
docker compose up --build
```

- Frontend: **http://localhost:3000**
- Backend API + docs: **http://localhost:8000/docs**
- Demo login: `admin@resolveai-corp.com` / `Password@123`

The first boot seeds a small realistic demo dataset (branches, departments,
users across all 5 roles, AI-generated engineer resumes, and 15 tickets run
through the real AI + assignment pipeline) — check `docker compose logs api`
for the full list of seeded logins.

Set `JWT_SECRET_KEY` in your shell (or a `.env` file next to this
docker-compose.yml) before deploying anywhere real:

```bash
export JWT_SECRET_KEY=$(openssl rand -hex 32)
docker compose up --build
```

## What's real vs. simplified

Everything in this app runs against genuine logic — a trained scikit-learn
classifier, spaCy-based resume/skill extraction, Tesseract OCR on
screenshots, TF-IDF similarity for duplicate detection, a real weighted
assignment engine, and an APScheduler job that actually monitors SLA
deadlines and escalates them. Nothing here is a hardcoded/mocked demo path.

A few things were deliberately kept lightweight rather than "enterprise
maximal" — documented honestly in `backend/README.md` under *Honest notes
on scope decisions* (e.g. voice-to-text runs in the browser rather than a
heavy server-side model; similarity matching is lexical, not a large
embedding model).

## Documentation

See `backend/docs/` for:
- Installation & deployment guide
- Testing guide (28 passing tests)
- ER / DFD / sequence / use-case / class diagrams (Mermaid)
- Per-role user manuals (Employee, Engineer, Manager/Team Lead, Super Admin)
- Postman collection

## Development (without Docker)

See `backend/README.md` and the "Installation & Deployment Guide"
(`backend/docs/installation-guide.md`) for running the backend and frontend
separately with hot-reload, plus the full production hardening checklist.
