# Installation & Deployment Guide

## Prerequisites
- Docker + Docker Compose (recommended path), **or**
- Python 3.11+, PostgreSQL 14+, Node.js 18+ (manual path)

## 1. Backend — Docker (recommended)

```bash
cd resolveai-backend
cp .env.example .env
# edit .env: set JWT_SECRET_KEY to a long random string
docker compose up --build
```

What happens:
1. Postgres starts and waits until healthy.
2. The `api` service waits for the DB, then runs `app/seed/seed_data.py`
   (idempotent — safe to restart; it skips seeding if users already exist).
3. Uvicorn starts on port 8000 with `--reload` for development.

Verify: `curl http://localhost:8000/health` → `{"status": "ok"}`.
Interactive API docs: `http://localhost:8000/docs`.

## 2. Backend — manual (no Docker)

```bash
cd resolveai-backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Install two OS packages the AI features depend on:
- `postgresql-client` (for `pg_dump`/`psql` used by the backup/restore endpoints)
- `tesseract-ocr` (for screenshot OCR classification)

On Ubuntu/Debian: `sudo apt install postgresql-client tesseract-ocr`

Point at a database (Postgres recommended; SQLite works for a quick local
spin but one analytics endpoint uses a Postgres-only function):

```bash
export DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/resolveai
export JWT_SECRET_KEY=some-long-random-string
python -m app.seed.seed_data
uvicorn app.main:app --reload
```

## 3. Frontend

```bash
cd resolveai-frontend
npm install
npm run dev
```

Opens on `http://localhost:5173`. The Vite dev server proxies `/api/*`
requests to `http://localhost:8000` (see `vite.config.ts` — override with
the `VITE_BACKEND_URL` env var if your backend runs elsewhere).

For production: `npm run build` produces static files in `dist/` — serve
them with any static host (Nginx, Vercel, Netlify, S3+CloudFront, etc.),
making sure `/api/*` is proxied or CORS'd to your deployed backend.

## 4. Running tests

```bash
cd resolveai-backend
source venv/bin/activate
pip install pytest httpx   # already in requirements.txt
pytest
```

Tests run against an isolated SQLite file (`tests/test_suite.db`, deleted
automatically before/after the run) — no live Postgres needed.

## 5. Production hardening checklist

- Set a real `JWT_SECRET_KEY` (never use the `.env.example` default).
- Restrict CORS `allow_origins` in `app/main.py` to your real frontend domain.
- Put the API behind a reverse proxy (Nginx/Caddy) with TLS.
- Configure real SMTP credentials in `.env` (otherwise emails just log to console).
- Increase `ACCESS_TOKEN_EXPIRE_MINUTES`/rate limits to fit your traffic patterns.
- Run `docker compose` with a named volume for Postgres data (already configured)
  and schedule periodic `POST /api/admin/backup` calls (e.g. via cron).
