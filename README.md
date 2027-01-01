# Online Code Judge Platform v2

Professional upgrade of the existing Online Code Judge (Assignment 2 base, same project identity).
Group: Mubashir Zulfiqar (SAP 60966) and partner (confirm in repo README).

## Stack and why
- Frontend: Next.js + TypeScript + Tailwind CSS + Monaco editor — professional component UI, instructor required Next.js instead of plain HTML/CSS.
- Backend: FastAPI (Python) — reuses verified judge/AI logic without rewriting it; REST API with JWT and role-based access.
- Database: PostgreSQL (primary, via DATABASE_URL). SQLite is only a local test fallback when DATABASE_URL is unset.
- Queue/cache: Redis (queue-ready), worker service judges submissions.
- Email: Mailpit catcher in development.
- Docker Compose: frontend, backend, worker, postgres, redis, mailpit (6 containers).

## Run with Docker (Windows / VS Code)
1. Install Docker Desktop and VS Code.
2. Clone repo, open folder in VS Code.
3. Copy `.env.example` to `.env` and change secrets.
4. `docker compose up --build`
5. Seed: `docker compose exec backend python -m app.seed`
6. Frontend http://localhost:3000 · Backend http://localhost:8000/health · Mailpit http://localhost:8025

Demo accounts (dev only, from seed): admin from `ADMIN_EMAIL`/`ADMIN_PASSWORD` in `.env`; teachers `teacher1@example.com`, `teacher2@example.com`; students `student1@example.com` to `student10@example.com` (demo password defined as `DEMO_PASSWORD` in `backend/app/seed.py`, local demo only — change before any real deployment). Demo exam access code: `DEMO2026`. Seed is idempotent: re-running creates no duplicates. Full reset: `docker compose down -v`, then `docker compose up --build`, then seed again (warning: `-v` deletes all submissions).

## Run without Docker (development)
Backend: `cd backend && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && uvicorn app.main:app --reload`
Frontend: `cd frontend && npm install && npm run dev`

## Tests
Backend: `cd backend && pytest -q` (36 passed, 1 skipped — Java, no JDK on dev VM; coverage 84%, gate 70%)
Frontend: `cd frontend && npm run build`

## Docs
See `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/SIMULATION.md`.
Phases 1-10 implemented. Phase 9 reports: `docs/reports/RESPONSIBLE_AI_AND_SECURITY_REPORT.md`, `docs/reports/TEST_CASE_DOCUMENT.md`, `docs/reports/AI_USAGE_LOG.md` (DOCX copies alongside; AI Usage Log tool-name placeholders must be filled before submission). Phase 10 demo: `docs/demo/DEMO_SCRIPT.md`, `docs/demo/VIVA_QA.md`, `docs/demo/FINAL_CHECKLIST.md`.
Simulation: `python simulation/simulate.py --base-url http://localhost:8000 --users 50` against a seeded backend; report in `docs/SIMULATION.md` (50/50 verdicts correct; median 10.49 s on dev VM/SQLite, re-run under Docker/PostgreSQL for demo numbers).
CI: `.github/workflows/ci.yml` (lint, tests + 70% coverage gate, dependency/image scans, AI-judge smoke step, ZAP baseline, image publish from main only); first Actions run after push is the evidence for ZAP/Trivy/image jobs.
Data: seed demo data written for this project (`backend/app/seed.py`); no external dataset is used or required for a code judge.
