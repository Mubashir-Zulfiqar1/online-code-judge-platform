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

Demo accounts (dev only, from seed): admin@judge.local, teacher1@judge.local, student1@judge.local — passwords set in .env / seed defaults for local demo only; change before any real deployment.

## Run without Docker (development)
Backend: `cd backend && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && uvicorn app.main:app --reload`
Frontend: `cd frontend && npm install && npm run dev`

## Tests
Backend: `cd backend && pytest -q`
Frontend: `cd frontend && npm run build`

## Docs
See `docs/ARCHITECTURE.md`, `../PHASES.md`, `../ANALYSIS.md`, `../PRD.md`.
Phases 1-8 implemented; phases 9-10 not started. Simulation: simulation/simulate.py, report docs/SIMULATION.md. CI: .github/workflows/ci.yml (lint, tests + 70% coverage gate, dependency/image scans, AI-judge smoke step, ZAP baseline, image publish from main only). Security notes: docs/SECURITY.md.
