# Testing Guide

## Running the suite

```bash
cd resolveai-backend
source venv/bin/activate   # create it first if you haven't: python -m venv venv && pip install -r requirements.txt
pytest
```

Tests run against a throwaway SQLite database (`tests/test_suite.db`),
created fresh and deleted automatically — no live Postgres required. Test
uploads (screenshots/resumes) go to `tests/test_uploads/`, also disposable.

## What's covered (28 tests)

**Unit tests — AI/business logic** (`tests/test_ai_engine.py`,
`test_assignment_engine.py`, `test_sla_engine.py`, `test_resume_parser.py`):
- Ticket classification on unambiguous examples per category
- Priority escalation from urgency keywords ("urgent", "all users", "down")
- Estimated resolution time is always positive
- Similarity search ranks a genuine near-duplicate above an unrelated ticket
- Duplicate detection fires above the similarity threshold
- Assignment engine: best skill match wins, queues when nobody's available/free,
  critical tickets prefer the highest-rated engineer over the least-busy one
- SLA deadline math matches configured hours per priority, and orders correctly
  (critical < high < medium < low)
- Escalation chain steps through Team Lead → Manager → Dept Head → Super Admin
  and stops there
- Resume parser extracts known skills/certifications/experience years correctly

**Integration tests — API** (`tests/test_api_auth.py`, `test_api_tickets.py`):
- Register → login → `/me` flow returns consistent data
- Wrong password is rejected; unauthenticated requests are rejected
- Duplicate email registration is rejected
- **Full real pipeline**: creating a ticket via the API triggers actual
  classification, priority, SLA calculation, and engineer assignment —
  asserted against the real response, not mocked
- RBAC: an employee cannot view or list another employee's ticket (403 + excluded from list)
- Full lifecycle: create → accept → resolve → close via the real endpoints

## What isn't covered yet (and why)

- **Frontend tests** — the React app is validated via `npm run build`
  (TypeScript compiles clean, production bundle builds) rather than a
  component/E2E test suite (e.g. Vitest + Testing Library, or Playwright).
  Adding those is a reasonable next step if you want CI coverage on the UI.
- **OCR/email in CI** — OCR tests would need `tesseract-ocr` installed in
  the CI image (see Dockerfile); email sending isn't tested since it falls
  back to console logging without SMTP configured, which the notification
  service already handles gracefully.
- **Load/performance testing** — not attempted; the AI classifier retrains
  in milliseconds on the small bundled corpus, but hasn't been profiled
  under concurrent load.

## Adding CI

A minimal GitHub Actions job would look like:

```yaml
name: backend-tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: sudo apt-get update && sudo apt-get install -y tesseract-ocr
      - run: pip install -r resolveai-backend/requirements.txt
      - run: python -m spacy download en_core_web_sm
      - run: cd resolveai-backend && pytest
```
