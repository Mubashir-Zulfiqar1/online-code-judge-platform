# Final Demo Script (Phase 10)

Total target: 10–12 minutes. Everything below uses the seeded demo data;
no external dataset is involved. Demo accounts are created by the seed:
admin from `ADMIN_EMAIL`/`ADMIN_PASSWORD` in `.env`, teachers
`teacher1@example.com` / `teacher2@example.com`, students
`student1@example.com` … `student10@example.com` (demo password defined
as `DEMO_PASSWORD` in `backend/app/seed.py`, local demo only — change
before any real deployment). Demo exam access code: `DEMO2026`.

## Before the demo (15 minutes early)

1. Start Docker Desktop, wait until the engine shows running.
2. In VS Code terminal, in the project folder:
   `docker compose up --build` (leave this terminal running).
3. New terminal: `docker compose exec backend python -m app.seed`
   (safe to re-run; never duplicates).
4. Check: frontend http://localhost:3000 ·
   backend http://localhost:8000/health (must show ok) ·
   Mailpit http://localhost:8025.
5. Log in once as each role so no first-login surprise happens live.

## Seed reset (fresh demo data)

- Normal reset: just re-run the seed command above; it is idempotent.
- Full reset (wipe database): `docker compose down -v`, then
  `docker compose up --build`, then the seed command again.
  Warning: `-v` deletes the database volume and all submissions.

## Demo journey

### 1. Admin (2 minutes)
- Open the separate admin login, sign in as admin.
- Show user management (teachers/students), CSV bulk import, platform
  settings, judging queue stats, and the audit log.
- Say: "Access control is enforced on the server; hiding buttons is not
  the security. A student token calling admin endpoints gets 403, and
  that is covered by automated tests."

### 2. Teacher (3 minutes)
- Log in as `teacher1@example.com`.
- Show a seeded problem: statement, 2 public + 8 hidden test cases,
  reference solution. Point out hidden cases are visible only to staff.
- Create or edit a problem and publish it: explain the platform runs
  the reference solution against every test case before publishing, so
  a wrong expected output is caught early.
- Show the demo exam (`DEMO2026`), submissions list including the
  seeded hard-coded attempt flagged by the AI judge, then override a
  score and release results.

### 3. Student (3 minutes)
- Log in as `student1@example.com`, join the exam with `DEMO2026`.
- Open "Sum of Two Numbers" in the Monaco solve view: statement and
  public examples on one side, editor on the other.
- Run against public cases, then submit. Show verdict, passed count
  (for example 10/10), time, and that a failed hidden case shows only
  the verdict — never its input or expected output.
- Show autosaved draft restored on reload, and results/AI feedback
  appearing after the teacher released them.

### 4. Malicious code, safely contained (2 minutes)
Submit each of these as a student and show the platform surviving with
the correct verdict, then submit a normal solution to prove other
students are unaffected:

```python
while True:
    pass
```
Expected: Time Limit Exceeded; process group killed.

```python
import os
print(os.environ)
```
Expected: no application secrets in the output; child environment
contains only PATH, temporary HOME and locale.

```python
print("x" * 10_000_000)
```
Expected: Output Limit Exceeded; output is capped in files, worker
memory is not exhausted.

```python
print(5)
```
Expected: hard-coded flag from the AI judge, visible to the teacher,
even though it matches a public example.

### 5. Evidence close (1 minute)
- Backend tests: 36 passed, 1 skipped (Java, no JDK on dev VM),
  coverage 84% against a 70% CI gate.
- Simulation: 50 concurrent students, 50/50 verdicts correct, 0 errors;
  median submit-to-verdict 10.49 s on the dev VM with SQLite — say
  honestly that the <10 s target must be re-measured under Docker
  Compose with PostgreSQL, and show the command:
  `python simulation/simulate.py --base-url http://localhost:8000 --users 50`
- Point to `docs/reports/` for the Responsible AI & Security Report,
  test-case document and AI Usage Log, and to the CI pipeline
  definition in `.github/workflows/ci.yml`.

## Backup plan if something fails live

1. Frontend up but API down: check `docker compose ps`, then
   `docker compose logs backend worker`; restart with
   `docker compose restart backend worker`. Do not delete volumes.
2. Docker Desktop not starting: restart the laptop, open Docker Desktop
   first, wait for "Engine running", then compose up.
3. Port already in use (3000/8000/8025): close the other app using the
   port, or stop old containers with `docker compose down` (without
   `-v`) and start again.
4. No internet: the demo needs none. The AI judge falls back to the
   local heuristic assessor when no LLM endpoint is configured, so
   judging still works offline.
5. Worst case: walk through `docs/ARCHITECTURE.md`, the test-case
   document results table, and `simulation/report.json` while the stack
   restarts; never claim a result that is not on screen or in a report.

## Data note for questions

All demo data is seed data written for this project
(`backend/app/seed.py`): demo accounts, 10 problems with reference
solutions and hand-checked public/hidden cases, one exam, 3 sample
submissions. A code judge needs teacher-controlled problems and hidden
tests, not an external dataset, so no Kaggle/external data is used.
