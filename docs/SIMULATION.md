# Simulation & Performance Report (Phase 8)

## Method
`simulation/simulate.py` (stdlib only) runs 50 concurrent students.
Each registers, lists problems, runs public tests, submits to
"Sum of Two Numbers", and polls until the verdict arrives. Every 5th
student submits a wrong solution, so verdict correctness is checked
(40 Accepted + 10 Wrong Answer expected).

Run it against a seeded backend:
```
python simulation/simulate.py --base-url http://localhost:8000 --users 50
```

## Result (31 Dec 2026, local VM, SQLite fallback, 2 uvicorn workers)
- Users: 50 concurrent — completed 50, errors 0
- Verdicts correct: 50/50
- Wall time: 24.5 s
- Submit-to-verdict: median 10.49 s, p95 18.58 s, max 19.38 s
- Target (median < 10 s): not met on this VM/SQLite setup

Raw data: `simulation/report.json`.

## Findings and fixes
1. First run exhausted the default SQLAlchemy pool (5 + 10 overflow)
   with connection timeouts at 50 users. Fixed: pool 25 + 25 overflow,
   60 s pool/SQLite timeouts (`backend/app/db.py`).
2. Judge test cases now run in parallel (4 workers, unique output
   files per case) instead of sequentially (`backend/app/judge.py`).
3. Remaining bottleneck is CPU: 50 students x (password hashing +
   public run + 10 judged cases) on a small shared VM with SQLite
   write locking. Production uses PostgreSQL and a separate worker
   container, so re-run this simulation under Docker Compose before
   quoting numbers for the demo; do not present the VM/SQLite median
   as the production figure.
