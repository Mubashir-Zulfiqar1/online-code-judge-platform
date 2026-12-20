# Architecture and Viva Guide

## Data flow
Student submits code in Next.js solve view (Monaco) -> FastAPI saves submission as queued in PostgreSQL -> worker picks it up -> judge compiles/runs per test case with stdin, limits, compares stdout outside the run -> verdict + score -> AI judge assesses code (never hidden data) -> combined score saved -> teacher can override/release -> student sees result.

## Frontend
Next.js App Router, TypeScript, Tailwind components, responsive layout, landing/auth/dashboard/problems/solve/teacher/admin pages. API client sends JWT.

## Backend
FastAPI REST API, Pydantic validation, JWT auth, server-side role checks (admin/teacher/student), separate admin login, audit log, platform settings, CSV import.

## Database
PostgreSQL relational schema via SQLAlchemy: users, problems, test_cases (public/hidden), exams, submissions, drafts, audit_logs, settings. Hidden test input/output only returned to teacher/admin endpoints.

## Judge pipeline (algorithm)
Queue -> compile if needed -> run once per test case -> collect stdout/stderr/time -> compare (exact/trailing-whitespace/token/float tolerance) -> verdict mapping (Accepted, Wrong Answer, Compilation/Runtime Error, TLE, MLE, OLE, Internal Error) -> weighted scoring (partial or all-or-nothing) -> combine with AI score by teacher weights.

## AI judge
Reads statement, constraints, code, language, execution summary (verdict + passed count + public outcomes only). Returns structured JSON: assessment, score, reasoning, issues, complexity, readability, confidence. Hard-coded output detection flags submission even if tests pass. Optional LLM via env; heuristic fallback if unavailable, verdict still produced.

## Authentication flow
Register/login -> password hashed (PBKDF2) -> JWT issued -> frontend stores token -> API verifies role on every request. Admin has separate login endpoint/page.

## GitHub workflow
Existing repo identity preserved. Work in branches, meaningful commits per feature, pull requests, tests before commit. No secrets in repo; .env.example only.

## Phase summaries 1-5
1 Foundation/Docker/docs. 2 Backend API/auth/roles/hidden protection. 3 Judge+worker+AI. 4 Next.js frontend+Monaco. 5 Seed/tests/docs/integration.
