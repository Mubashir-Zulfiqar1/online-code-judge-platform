# Online Code Judge v2 — Backend

FastAPI + SQLAlchemy backend. PostgreSQL in production (via
`DATABASE_URL`, psycopg driver); SQLite is used **only** as a fallback
when `DATABASE_URL` is unset, for local development and tests.

## Layout

```
app/
  config.py    env settings (DATABASE_URL, SECRET_KEY, ADMIN_*, LLM_*, SEED_DEMO)
  db.py        engine/session factory, table creation
  models.py    User, Problem, TestCase, Exam(+problems/enrollments),
               Submission, SubmissionResult, AIAssessment, Draft,
               AuditLog, PlatformSetting
  security.py  PBKDF2 password hashing + HS256 JWT (stdlib only)
  judge.py     Python/C++/Java runner: timeout/memory/output limits,
               8 verdicts, exact/trailing/token/float comparison,
               partial or all-or-nothing weighted scoring
  ai_judge.py  hard-code heuristic + optional LLM (LLM_API_URL/KEY),
               strict JSON validation, heuristic fallback.
               Hidden test data is NEVER sent to the LLM.
  services.py  serializers (student views exclude hidden tests by
               construction) + submission judging pipeline
  main.py      FastAPI app and all endpoints
  seed.py      idempotent seed (admin from env; demo data only if SEED_DEMO=true)
  worker.py    polling worker that drains queued submissions
tests/         pytest + TestClient on a temp SQLite DB
Dockerfile     multi-stage, non-root, includes g++ + JDK
```

## Run locally

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
SEED_DEMO=true .venv/bin/uvicorn app.main:app --reload   # http://127.0.0.1:8000/docs
.venv/bin/python -m pytest tests -q
```

Without `DATABASE_URL` this uses `./dev.db` (SQLite). For PostgreSQL:

```bash
DATABASE_URL=postgresql+psycopg://judge:secret@localhost:5432/judge \
SECRET_KEY=<long-random> ADMIN_EMAIL=you@example.com ADMIN_PASSWORD=<strong> \
.venv/bin/python -m app.seed        # creates admin (+ demo if SEED_DEMO=true)
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
.venv/bin/python -m app.worker      # optional separate judge worker
```

Docker: `docker build -t judge-backend .` then run with the env vars
above; the worker is the same image with command `python -m app.worker`.

Demo accounts (only when `SEED_DEMO=true`): admin from env
(default `admin@example.com` / `change-me-admin`), `teacher1@` /
`teacher2@example.com`, `student1..10@example.com`, all demo passwords
`demo-password`; demo exam access code `DEMO2026`. Change/disable
these before any real deployment — never seed demo data in production.

## API summary

| Area | Endpoints |
|---|---|
| Health | `GET /health` (DB status, queue depth) |
| Auth | `POST /api/auth/register` (always student), `POST /api/auth/login`, `POST /api/auth/admin/login` (admin only), `GET /api/me` |
| Admin | `GET/POST/PATCH/DELETE /api/admin/users`, `POST /api/admin/users/import-csv` (CSV body: `email,name,password,role`), `GET /api/admin/settings`, `PUT /api/admin/settings/{key}`, `GET /api/admin/audit`, `GET /api/admin/queue/stats` |
| Problems | `GET /api/problems`, `GET /api/problems/{id}` (students: public tests only), teacher/admin `POST/PUT/DELETE`, `POST /{id}/publish` (only if the reference solution passes **all** tests), `POST /{id}/unpublish` |
| Exams | teacher/admin CRUD + `POST /{id}/publish`, `POST /{id}/release-results`; student `POST /api/exams/join` with access code |
| Student | `POST /api/problems/{id}/run` (public tests or custom input), `POST /api/problems/{id}/submit` (202, judged in background/worker), `GET /api/submissions`, `GET /api/submissions/{id}`, `PUT/GET /api/drafts/{problem_id}` (autosave) |
| Teacher | `GET /api/teacher/submissions`, `POST /{id}/rejudge`, `/{id}/override`, `/{id}/release`, `GET /api/teacher/analytics` |
| Leaderboard | `GET /api/leaderboard?problem_id=&exam_id=` |

Rules enforced server-side: hidden test input/output never appears in
any student response (including submission results — hidden
stdout/stderr are not even stored); exam scores stay hidden until the
teacher releases them; final score = `(1-ai_weight)*test + ai_weight*AI`.
